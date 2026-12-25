# llama.cpp built natively on Akuma (yoga7)

Source: github.com/netoneko/llama.cpp akuma @ 6ce7f2c (upstream 7c3a2127f + cmake/x86_64-akuma.cmake), built on Akuma as 752d3f8 (same tree).

## build

```
set -x
date; t0=$(date +%s)
cmake -S . -B build -DCMAKE_TOOLCHAIN_FILE=cmake/x86_64-akuma.cmake -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON -DLLAMA_BUILD_TESTS=OFF -DLLAMA_CURL=OFF -DLLAMA_OPENSSL=OFF || exit 1
t1=$(date +%s)
cmake --build build --target llama llama-server llama-bench -j 12 || exit 2
t2=$(date +%s)
echo "configure $((t1-t0)) s, build $((t2-t1)) s"
ls -la build/bin | head -30
echo BUILD-DONE
configure 3 s, build 394 s
```

make stalled in pselect6 with zombie children (lost SIGCHLD wake); chld-kick.sh sent SIGCHLD to gmake every 2 s:

```
# Stopgap for Akuma's lost SIGCHLD wake (make sleeping in pselect6 beside zombie children): kick make every 2 s.
n=0
while ps | grep -v grep | grep -q 'build-akuma.sh'; do
  for p in $(ps | grep -v grep | grep 'gmake' | awk '{print $1}'); do kill -CHLD $p 2>/dev/null; done
  n=$((n+1)); sleep 2
done
echo "kicker done after $n rounds"
kicker done after 98 rounds
```

## llama-bench

```
M=/src/github.com/netoneko/gym-lfm3/runs/models/LFM3-1.7B-Q4_K_M.gguf
dmesg > bench/dmesg-before.txt
date
LD_LIBRARY_PATH=build/bin build/bin/llama-bench -m $M -t 8,12 -p 512,2048 -n 128 -r 3 -o md
echo rc=$?
date
dmesg > bench/dmesg-after.txt
echo BENCH-DONE
```

Fri Dec 25 14:29:58 UTC 2026
| model                          |       size |     params | backend    | threads |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | ------: | --------------: | -------------------: |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | CPU        |       8 |           pp512 |        301.06 ± 3.27 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | CPU        |       8 |          pp2048 |        295.40 ± 0.91 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | CPU        |       8 |           tg128 |         45.69 ± 0.13 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | CPU        |      12 |           pp512 |        291.37 ± 1.48 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | CPU        |      12 |          pp2048 |        280.06 ± 3.72 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | CPU        |      12 |           tg128 |         45.13 ± 2.04 |

build: 752d3f8 (2)
rc=0
Fri Dec 25 14:31:27 UTC 2026
BENCH-DONE

## llama-bench PSTATS (dmesg after)

```
[PSTATS] PID 7694 (llama-bench) 66.24s: 167820 syscalls (2533/s) in_kernel=174ms pmm=3149815free/4016575tot retired=0/0p pgfault=243448(243448pg) | futex=153271(55ms) readv=6702(34ms) writev=5(25ms) mmap=3608(22ms) munmap=1578(20ms) fstatat=251(6ms) read=1295(5ms) mprotect=210(2ms) openat=64(1ms) getdents64=90(0ms)
[PSTATS] PID 7696 (llama-bench) 65.53s: 26789 syscalls (408/s) in_kernel=112ms pmm=3149815free/4016575tot retired=0/0p pgfault=11963(11963pg) | futex=26788(112ms) rt_sigprocmask=1(0ms)
[PSTATS] PID 7697 (llama-bench) 65.53s: 14509 syscalls (221/s) in_kernel=94ms pmm=3149815free/4016575tot retired=0/0p pgfault=13190(13190pg) | futex=14508(94ms) rt_sigprocmask=1(0ms)
[PSTATS] PID 7698 (llama-bench) 65.53s: 19915 syscalls (303/s) in_kernel=109ms pmm=3149815free/4016575tot retired=0/0p pgfault=12879(12879pg) | futex=19914(109ms) rt_sigprocmask=1(0ms)
[PSTATS] PID 7699 (llama-bench) 65.53s: 19471 syscalls (297/s) in_kernel=97ms pmm=3149815free/4016575tot retired=0/0p pgfault=12902(12902pg) | futex=19470(97ms) rt_sigprocmask=1(0ms)
[PSTATS] PID 7700 (llama-bench) 65.53s: 16537 syscalls (252/s) in_kernel=100ms pmm=3149815free/4016575tot retired=0/0p pgfault=13282(13282pg) | futex=16536(100ms) rt_sigprocmask=1(0ms)
[PSTATS] PID 7701 (llama-bench) 65.53s: 23034 syscalls (351/s) in_kernel=111ms pmm=3149815free/4016575tot retired=0/0p pgfault=11564(11564pg) | futex=23033(111ms) rt_sigprocmask=1(0ms)
[PSTATS] PID 7702 (llama-bench) 65.53s: 21120 syscalls (322/s) in_kernel=111ms pmm=3149815free/4016575tot retired=0/0p pgfault=13057(13057pg) | futex=21119(111ms) rt_sigprocmask=1(0ms)
[PSTATS] PID 7817 (llama-bench) 22.41s: 511 syscalls (22/s) in_kernel=34ms pmm=3149815free/4016575tot retired=0/0p pgfault=4186(4186pg) | futex=510(34ms) rt_sigprocmask=1(0ms)
[PSTATS] PID 7818 (llama-bench) 22.41s: 460 syscalls (20/s) in_kernel=32ms pmm=3149815free/4016575tot retired=0/0p pgfault=3866(3866pg) | futex=459(32ms) rt_sigprocmask=1(0ms)
[PSTATS] PID 7819 (llama-bench) 22.41s: 391 syscalls (17/s) in_kernel=32ms pmm=3149815free/4016575tot retired=0/0p pgfault=5236(5236pg) | futex=390(32ms) rt_sigprocmask=1(0ms)
[FAULTSTAT] n=27751387 bkl_wait=3535ns service=962ns
[FAULTSTAT] max_wait=1974us max_service=28us hist <1us:21968435 <2:5000692 <4:465289 <8:199085 <16:87897 <32:7901 <64:10412 <128:7823 <256:3561 <512:249 <1ms:25 <2ms:11 <4ms:1 <8ms:5 <16ms:1 more:0
[FAULTSTAT] anonfault=0 filebatch=1 anon_unlocked=0 file_batch_pages=1623740 willneed_skipped_pages=1879248
[MUNMAPSTAT] n=6745059 releases=57116914 detach_us=4774480 walk_us=13464633 free_us=3561148
[FAULTSTAT] file_faults=340334 pages=4311529 shared=3879905 file_service=11393ns
```

## server for tbench

```
M=/src/github.com/netoneko/gym-lfm3/runs/models/LFM3-1.7B-Q4_K_M.gguf
LD_LIBRARY_PATH=build/bin exec build/bin/llama-server -m $M -t 8 -c 32768 -np 1 --jinja --host 0.0.0.0 --port 8080 --alias lfm3 --no-webui
```

