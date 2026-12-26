| model                          |       size |     params | backend    | ngl | threads |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | ------: | --------------: | -------------------: |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |       4 |           pp512 |        696.52 ± 1.07 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |       4 |          pp2048 |        684.02 ± 0.78 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |       4 |           tg128 |         66.44 ± 0.46 |

build: 5090ef288 (13710)
