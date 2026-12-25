# llama-bench depth curve, Akuma 42cefd9e, fork akuma @ 05b3348

```
M=/src/github.com/netoneko/gym-lfm3/runs/models/LFM3-1.7B-Q4_K_M.gguf
dmesg > bench/dmesg-depth-before.txt
date
LD_LIBRARY_PATH=build/bin build/bin/llama-bench -m $M -t 8 -p 512 -n 64 -d 0,1024,2048,4096,8192 -r 2 -o md
echo rc=$?
date
dmesg > bench/dmesg-depth-after.txt
echo BENCH-DONE
```

Fri Dec 25 15:37:20 UTC 2026
| model                          |       size |     params | backend    | threads |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | ------: | --------------: | -------------------: |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | CPU        |       8 |           pp512 |        304.56 ± 2.52 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | CPU        |       8 |            tg64 |         46.72 ± 0.14 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | CPU        |       8 |   pp512 @ d1024 |        292.90 ± 0.88 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | CPU        |       8 |    tg64 @ d1024 |         41.76 ± 0.07 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | CPU        |       8 |   pp512 @ d2048 |        283.17 ± 0.34 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | CPU        |       8 |    tg64 @ d2048 |         40.70 ± 0.61 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | CPU        |       8 |   pp512 @ d4096 |        257.77 ± 1.49 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | CPU        |       8 |    tg64 @ d4096 |         37.99 ± 0.42 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | CPU        |       8 |   pp512 @ d8192 |        209.23 ± 0.46 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | CPU        |       8 |    tg64 @ d8192 |         31.03 ± 0.59 |

build: 05b3348 (4)
rc=0
Fri Dec 25 15:39:07 UTC 2026
BENCH-DONE

