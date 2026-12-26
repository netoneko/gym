| model                          |       size |     params | backend    | ngl | threads |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | ------: | --------------: | -------------------: |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |       4 |           pp512 |        695.47 ± 1.59 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |       4 |          pp2048 |        687.73 ± 5.15 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |       4 |           tg128 |         65.92 ± 0.31 |

build: 5090ef288 (13710)
