# llama.cpp HRX vs Vulkan on the Radeon 840M (yoga7, Pop!_OS)

2026-12-26, yoga7 (Ryzen AI 7 445, Radeon 840M `gfx1153`), Linux 7.3.9-76070309-generic,
`system76-power profile performance`, AC. Model: the pinned LFM3-1.7B-Q4_K_M.gguf (SHA256 3793e1e6...),
read from Akuma's p5 partition mounted read-only.

- **Vulkan:** the official release `llama-b13710-bin-ubuntu-vulkan-x64.tar.gz` (RADV), as in
  [../llama-bench-b13710.md](../llama-bench-b13710.md).
- **HRX:** llama.cpp `akuma` branch 9d50d17f7 plus [hrx-gfx1153.patch](hrx-gfx1153.patch) (now 877d0cb3c
  on github.com/netoneko/llama.cpp `akuma`; also branch `hrx-gfx1153` on upstream master), built on the
  workstation with `-DGGML_HRX=ON` and every other GPU backend off, HRX v0.2.0 sources (SHA256-checked).
  No binary links or names libvulkan, libdrm_amdgpu, libhsa or libamdhip (checked with `ldd`, `nm -D`,
  `strings`); at run time it opens only `/dev/kfd`, `/dev/dri/renderD128`, `/dev/udmabuf` (and probes `/dev/dxg`).

[run.sh](run.sh) runs A/B/A (Vulkan, HRX, Vulkan; `-ngl 99 -t 4 -p 512,2048 -n 128 -r 3`), then a short HRX
bench under `strace`. Three runs, all kept:

- [run1/](run1): unpatched HRX skips the device ("architecture is not supported"); with the arch row only,
  the first kernel build fails ("there is no Loom target file for gfx1153"). Vulkan rows valid.
- [run2/](run2): arch row + `kernels.cmake`; same failure (the `kernels.h` lookup table still lacked it).
- [run3/](run3): the full three-line patch. HRX runs.

| llama-bench, 840M, all layers | pp512 | pp2048 | tg128 |
|---|---:|---:|---:|
| Vulkan b13710 (run3 A) | 695.47 ± 1.59 | 687.73 ± 5.15 | 65.92 ± 0.31 |
| HRX (run3 B) | 133.83 ± 2.88 | 126.94 ± 0.44 | 31.30 ± 0.43 |
| Vulkan b13710 (run3 A') | 697.12 ± 0.85 | 683.87 ± 0.58 | 66.84 ± 0.10 |

Vulkan in run1 and run2: 695.3/688.1/65.7, 696.5/684.3/65.3, 695.0/683.9/66.1, 696.5/684.0/66.4.

## Correctness

`llama-completion --temp 0 -n 48 -p "The three largest planets in the solar system are"`
([completion/](completion), stdout copied from the session):

- `-dev HRX0`: "... are Jupiter, Saturn, and Uranus. The order of their sizes is: Jupiter > Saturn > Uranus.
  The three largest planets in the solar system have a total mass of 1.3 x 10^27 kg. This is"
- `-dev none` (CPU): identical up to "have a total mass of", then "1.7 times the mass of Earth. This means that".

Greedy output agrees for ~30 tokens and then diverges; both are fluent. Expected from different summation
order, not evidence of a wrong kernel. (A one-shot `llama-completion` run includes Loom JIT compile time,
so its 6.4 tok/s eval is not a throughput number.)

## What HRX asks the kernel for (run3 strace, pp64 + tg16 + warmup)

[run3/ioctls-raw.txt](run3/ioctls-raw.txt) from [decode_strace.py](run3/decode_strace.py); names from
the MIT uapi headers `linux/kfd_ioctl.h` and `drm/amdgpu_drm.h`. First-use order:

| calls | device | ioctl | total |
|---:|---|---|---:|
| 1 | kfd | GET_VERSION (0x01) | |
| 1 | renderD128 | DRM VERSION | |
| 7 | renderD128 | AMDGPU_INFO | 2.1 ms |
| 2 | renderD128 | AMDGPU_CTX | |
| 1 each | renderD128 | GEM_CREATE, GEM_MMAP, GEM_VA, CS, WAIT_CS | 0.2 ms |
| 1 | kfd | ACQUIRE_VM (0x15) | |
| 1 | renderD128 | GEM_CLOSE | |
| 76 | kfd | ALLOC_MEMORY_OF_GPU (0x16) | 2.1 ms |
| 76 | kfd | MAP_MEMORY_TO_GPU (0x18) | 0.8 ms |
| 4 | kfd | CREATE_EVENT (0x08) | |
| 50 | kfd | EXPORT_DMABUF (0x24) | 0.4 ms |
| 5 | kfd | CREATE_QUEUE (0x02) | 1.6 ms |
| **6633** | kfd | **WAIT_EVENTS (0x0c)** | **1578 ms** |
| 75 / 75 | kfd | UNMAP_MEMORY_FROM_GPU (0x19) / FREE_MEMORY_OF_GPU (0x17) | 14.9 ms |
| 2 | kfd | SET_EVENT (0x0a) | |
| 5 | kfd | DESTROY_QUEUE (0x03) | 1.3 ms |
| 2 | kfd | DESTROY_EVENT (0x09) | |

17 distinct requests carry the whole run. The steady state is one: `WAIT_EVENTS`, 6633 times for 80 tokens
plus warmup, i.e. the CPU sleeps on a GPU completion event many times per token. That is the obvious
suspect for HRX's tg128 being half of Vulkan's. Not yet measured: the ALLOC flags (VRAM/GTT/USERPTR) — the
strace has pointers, not the structs.

## The Vulkan side (vulkan-strace/, same pp64 + tg16 run on b13710)

Vulkan (RADV) never opens `/dev/kfd`. Everything goes through the render node (`ioctls-raw.txt`; the
`amdgpu nr 0xNN` rows are DRM core sync-object calls, named from the MIT `drm/drm.h`):

| calls | ioctl | total |
|---:|---|---:|
| 6 / 3 | DRM VERSION / GET_CAP | |
| 67 | AMDGPU_INFO | 0.6 ms |
| 1 | AMDGPU_CTX | |
| 154 / 153 / 301 / 147 | GEM_CREATE / GEM_MMAP / GEM_VA / GEM_CLOSE | 20.4 ms |
| **1437** | **AMDGPU_CS** (command submission) | 10.4 ms |
| 14 / 11 | SYNCOBJ_CREATE (0xbf) / DESTROY (0xc0) | |
| **6212** | **SYNCOBJ_WAIT (0xc3)**, 6166 of them return ETIME (zero-timeout polls) | 284 ms |
| 1264 | SYNCOBJ_TIMELINE_WAIT (0xca) | 3.7 ms |
| 45 / 26 | SYNCOBJ_RESET (0xc4) / TRANSFER (0xcc) | |
| 1 + 1 | udmabuf create, a dma-buf sync | |

Both runtimes synchronise thousands of times per 80 tokens. RADV polls (a zero-timeout wait costs ~46 us)
and blocks rarely; HRX blocks in `WAIT_EVENTS` (6633 calls, 1578 ms). RADV also loads `libdrm_amdgpu` and
`libLLVM.so.20.1`.

## Why HRX was slow: every matmul ran on the CPU (splits/)

`GGML_SCHED_DEBUG=2 llama-completion -v` on Q4_K_M ([splits/q4_k_m-sched.err](splits/q4_k_m-sched.err)): a decode
graph has **247 splits, 118 of them CPU**, and all 176 `MUL_MAT` run on the CPU. ggml-hrx's matmul accepts only
Q4_0 weights (`ops/mul-mat.cpp`, `ggml_hrx_mul_mat_weight_type`); the model is 136 Q4_K + 18 Q6_K + 133 F32
tensors. `SSM_CONV` (13 per token) has no HRX kernel. So the Q4_K_M row above is CPU matmuls with GPU glue.
JIT compile is not the cause: a whole llama-bench process (load, JIT, tg16) is 1.2 s, and two runs agree
(32.40 / 32.41 tok/s).

## The same with a Q4_0 requant (q4_0/)

`llama-quantize --allow-requantize Q4_K_M -> Q4_0` on the yoga (993 MiB, 4.82 BPW, SHA256 60373844...;
not kept in git). A/B/A in one boot, [q4_0.sh](q4_0/q40.sh):

| llama-bench Q4_0, 840M | pp512 | pp2048 | tg128 |
|---|---:|---:|---:|
| Vulkan b13710 | 901.62 ± 0.84 | 884.47 ± 2.54 | 69.45 ± 0.73 |
| HRX | 485.30 ± 0.85 | 422.83 ± 0.92 | **9.48 ± 0.02** |
| Vulkan b13710 again | 902.53 ± 1.43 | 881.23 ± 0.47 | 68.88 ± 0.35 |

Splits drop to 85 (37 CPU: 13 `SSM_CONV`, 23 `MUL_MAT` on the non-Q4_0 tensors, 2 `GET_ROWS`), 153 matmuls run on
HRX. Prefill rises 3.6x, but **decode falls from 31 to 9.5 tok/s**: HRX's mat-vec is slower than the CPU's on this
chip (~105 ms per token for ~1 GB of weights, where 70 GB/s would be ~15 ms). Its tune table is for gfx1151
(40 CUs); the 840M has 4. Greedy output is identical to the CPU's on the same file
([completion-hrx.txt](q4_0/completion-hrx.txt), [completion-cpu.txt](q4_0/completion-cpu.txt)), so the kernels
are correct, only slow.
