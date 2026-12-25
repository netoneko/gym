# lfm3-tbench-meow-akuma

Started 2026-12-25T16:37Z on the workstation (harness, bwrap) against llama-server on Akuma (yoga7, 192.168.1.183:8080).

~~~
# yoga7, Akuma: llama.cpp github.com/netoneko/llama.cpp akuma @ 6ce7f2c, built natively
LD_LIBRARY_PATH=build/bin build/bin/llama-server -m LFM3-1.7B-Q4_K_M.gguf -t 8 -c 32768 -np 1 --jinja --host 0.0.0.0 --port 8080 --alias lfm3 --no-webui
# workstation
bash experiments/fixtures.sh
python3 run.py full-20261225T1637 experiments/tasks . http://192.168.1.183:8080 none,system 2
~~~

meow.py: github.com/netoneko/meow.py 1921ad5 + `evidence/lfm3/tbench-meow/meow-jsonl-endpoint-system.patch`
(JSONL request log, endpoint from env, optional `MEOW_SYSTEM`). `MEOW_MAX_REQUESTS=20`, task timeout 600 s.

[Protocol and results](../lfm3.md#the-gym-tasks-through-meow-on-akumas-own-llamacpp).

Exit 0. 64 rows in `evidence/lfm3/tbench-meow/full-20261225T1637/rows.jsonl`; smoke test (ic-0, skip-0, both
conditions, 1 pass) in `evidence/lfm3/tbench-meow/smoke/`.
