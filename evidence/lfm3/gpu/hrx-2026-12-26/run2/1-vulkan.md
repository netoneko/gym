| model                          |       size |     params | backend    | ngl | threads |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | ------: | --------------: | -------------------: |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |       4 |           pp512 |        695.00 ± 1.85 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |       4 |          pp2048 |        683.92 ± 0.58 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |       4 |           tg128 |         66.13 ± 0.51 |

build: 5090ef288 (13710)
