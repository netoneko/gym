| model                          |       size |     params | backend    | ngl | threads |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | ------: | --------------: | -------------------: |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | HRX        |  99 |       4 |           pp512 |        133.83 ± 2.88 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | HRX        |  99 |       4 |          pp2048 |        126.94 ± 0.44 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | HRX        |  99 |       4 |           tg128 |         31.30 ± 0.43 |

build: unknown (0)
