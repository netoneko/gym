# Akuma against Linux on the Yoga 7

Plan for measuring the same inference work under Pop!_OS on the same
laptop, as the baseline Akuma has to beat. Written 2026-12-24 on Akuma
(kernel 8bdce2d6). Nothing here has run on Pop yet, so the Pop commands are
untested. Akuma numbers so far are in [akuma.md](akuma.md).

## Rules

- **Same bytes.** Run the exact files from Akuma's root partition: the
  Alpine llama.cpp 1.1.1 tree (/root/llama-root, its own musl loader and
  libraries), the llama-bench wrapper, the gym binary and q.gguf. Check
  every SHA256 against the Akuma record. Pop's own llama.cpp or a glibc
  build would measure a different program.
- **Same work.** Same model (SHA256 bd258782...), plugins, thread counts,
  prompts, repetitions and order. Interleave configurations over two
  passes, as on Akuma.
- **Clean machine.** AC power, battery above 80 %, lid open, same
  brightness. Run in the foreground from a plain terminal or an ssh session
  with nothing else busy. No Claude Code idling beside the run: on Akuma an
  idle session took a core and collapsed every 12-thread cell (akuma.md,
  Stock llama-bench). Let the machine sit for 60 s first.
- **Record everything.** Every invocation through experiments/record.sh,
  failures included. Copy notes and evidence back into this repo.

## Setup on Pop

```bash
sudo mkdir -p /mnt/akuma
sudo mount -o ro /dev/nvme0n1p5 /mnt/akuma          # Akuma root, ext2
sudo ln -sfn /mnt/akuma/root/llama-root /root/llama-root
sudo ln -sfn /root/llama-root/lib/ld-musl-x86_64.so.1 /lib/ld-musl-x86_64.so.1
cp -a /mnt/akuma/src/github.com/netoneko/gym ~/gym-pop   # with runs/, q.gguf, target/
cd ~/gym-pop
sha256sum q.gguf target/release/gym /root/llama-root/usr/lib/libggml-cpu-*.so \
  /root/llama-root/usr/lib/llama.cpp/libllama.so.1.1.1
source experiments/akuma-llama-bench.sh   # needs gcc; or reuse runs/llama-bench from the copy
gcc -O2 -static -pthread -o runs/clock experiments/clock.c
```

The wrapper and the gym binary hard-code /root/llama-root and the musl
loader, so the two links let them run unchanged. If the wrapper is
rebuilt on Pop, check its SHA256 too, since a different gcc makes
different bytes. It only calls into the library. Remove the two links
afterwards.

## Environment to capture (both systems)

Once per session, saved next to the run notes:

- `uname -a`, kernel command line, BIOS version (`sudo dmidecode -s
  bios-version`), microcode (`grep -m1 microcode /proc/cpuinfo`)
- AC state, battery %, `nproc`, CPU topology (`lscpu -e`: which logical CPUs
  are SMT siblings, and per-core maximum clocks, which show whether the part
  mixes full and compact cores)
- Pop power settings: `powerprofilesctl get` or `system76-power profile`,
  `cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor | sort | uniq -c`,
  `cat /sys/devices/system/cpu/amd_pstate/status`, EPP
  (`energy_performance_preference`), boost (`cpufreq/boost`)
- Transparent huge pages: `cat /sys/kernel/mm/transparent_hugepage/enabled`
- Akuma: `/proc/power` (fclk_max, smu_metrics, cppc lines), whether
  powersaved runs, and its policy

## What to measure

Run A through D on both systems. Run E on Pop only.

**A. Core clock.** `runs/clock 1` three times, then `runs/clock 6` and
`runs/clock 12`. This tells whether Linux boosts higher, and whether
Akuma's spread at 6 threads (one thread at half rate) is scheduling or
hardware. On Pop also run `sudo turbostat --quiet --interval 1` alongside
for per-core MHz and package watts.

**B. Stock llama-bench matrix.** Configs zen4, haswell and zen4-blas
(stock); threads 1, 4, 6, 8, 10, 11 and 12; pp512 and tg128, 5 repetitions;
two interleaved passes:

```bash
for pass in 1 2; do for cfg in zen4-blas zen4 haswell; do
  GYM_BIN=runs/llama-bench/$cfg/llama-bench GYM_CPU_BACKEND="$cfg; pop" \
    bash experiments/record.sh "pop-llama-bench-$cfg-p$pass" \
    -m q.gguf -t 1,4,6,8,10,11,12 -o jsonl > /dev/null
done; done
```

Extra cells: tg128 at 8 threads with `--poll 0` and `--poll 100`, and
zen4-blas with `OPENBLAS_NUM_THREADS=1`, to check the BLAS collapse.

**C. gym speed.** `gym speed q.gguf T` for T in 1, 2, 4, 6, 8, 10, 12, then
splits `gym speed q.gguf 8 12` and `gym speed q.gguf 4 12`. Each through
record.sh with a `pop-speed-...` label. This adds model open and context
creation times, which mmap and the page cache dominate.

**D. End-to-end experiment.** plain and examples, default 4/4 threads and
GYM_THREADS=8 GYM_BATCH_THREADS=12:

```bash
source experiments/akuma-env.sh
bash experiments/record.sh pop-plain experiment q.gguf experiments/tasks > runs/pop-plain.jsonl
GYM_THREADS=8 GYM_BATCH_THREADS=12 bash experiments/record.sh pop-plain-t8-b12 \
  experiment q.gguf experiments/tasks > runs/pop-plain-t8-b12.jsonl
```

Compare per-arm mean ms. Also diff commands, tokens, scores and gates
against evidence/akuma/single-pass-routing-new-plain*.jsonl. With the same
binaries and CPU they should match exactly. Any difference is worth
explaining before it is called noise. This step is inference only. Do not
grade on Pop: grading needs Akuma boxes, or the Linux bubblewrap backend
under its own rules (experiment.md). Never run predictions on the host.

**E. Linux power profiles.** Repeat the B cells at 1, 8 and 12 threads,
and D at 4/4, under each Pop profile (power saver, balanced, performance).
Linux leaves the fabric clock to firmware (1300 to 1800 MHz under load per
Akuma's power experiment), while Akuma's powersaved caps it at 1200. Match
on Akuma with two configurations: powersaved as shipped, and powersaved
stopped with fclk_max=2000. Record package power for each (turbostat on
Pop, /proc/power socket_mw on Akuma with powersaved running).

**F. llama-server**, optional. Start time to listening, then one fixed
`/completion` request ("The capital of France is", n_predict 128,
temperature 0) at 4 and 8 threads. Read prompt and predicted tokens/s from
the response's timings. Poll the log with `sleep`, not a zero-fd select.

## Akuma side

Rerun B to F on Akuma under the same rules, rather than reusing today's
numbers: those ran with Claude Code in the background, and only part of
the matrix exists. Use two fabric configurations as in E.

## Comparing

For each cell report Pop median, Akuma median and the ratio, plus the
spread over ten samples. Treat differences inside the spread as ties. The
likely gaps to explain first:

- **Decode:** fabric clock (powersaved's ladder) and DRAM bandwidth.
  Compare tg at fclk_max=2000 with Linux before blaming the scheduler.
- **Prefill and all-core cells:** core clocks (A), thread placement over
  SMT siblings and any slower cores, and spin-wait barriers in ggml's threadpool
  under each scheduler.
- **Model open:** page cache and mmap behaviour, cold and warm. Use
  `echo 3 | sudo tee /proc/sys/vm/drop_caches` for cold on Pop. On Akuma
  only the first run after boot is cold.

## Bringing results back

Results live in ~/gym-pop on Pop. Either mount p5 read-write once at the
end and copy docs/runs/pop-* and the selected evidence into the Akuma
checkout, or commit them in ~/gym-pop on a branch and fetch it from Akuma.
Then summarize in akuma.md with the same table layout.
