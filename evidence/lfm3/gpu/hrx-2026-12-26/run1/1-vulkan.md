| model                          |       size |     params | backend    | ngl | threads |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | ------: | --------------: | -------------------: |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |       4 |           pp512 |        695.32 ± 1.16 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |       4 |          pp2048 |        688.11 ± 4.02 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |       4 |           tg128 |         65.69 ± 0.93 |

build: 5090ef288 (13710)
