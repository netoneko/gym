# LFM3 on Akuma's CPU: three weight files, three power settings (yoga7, 2026-12-26)

- **Kernel and build:** Akuma kernel e3597750 (entry 0), llama.cpp `/root/build-noomp` (the production server
  build, without OpenMP).
- **Machine state:** on AC, battery full.
- **Threads:** the same as `serve-q.sh`. Prefill runs on 11 free threads; decode on 6 threads pinned one per
  physical core (`-C 3f --cpu-strict 1`).
- **Repetitions:** `-r 3`.

Files:

- LFM3-1.7B-Q4_K_M (3793e1e6...).
- A Q4_0 requantized from it with `llama-quantize --allow-requantize` (60373844...).
- LiquidAI's QAD-Q4_0 (43a7d09a...).

| power setting | Q4_K_M pp512 / tg128 | Q4_0 requant | QAD-Q4_0 |
|---|---:|---:|---:|
| [1-trial](1-trial): powersaved `policy=trial` (entry 0's service), 1 min after boot | 316.2 / 31.6 | 287.6 / 33.7 | 286.2 / 33.8 |
| [2-no-governor](2-no-governor): service stopped, nothing set | 288.7 / 10.8 | 273.6 / 11.5 | 274.0 / 11.3 |
| [3-fclk-max](3-fclk-max): service stopped, `policy=max`'s reversible settings by hand | **316.7 / 50.4** | **286.4 / 54.7** | **283.7 / 54.4** |

The settings in `3-fclk-max` were `fclk_max=2000`, `deadline_bsp=0` and `idlesleep=0`. CPPC was left off,
because it can't be turned off again without a reboot.

The memory fabric sets the decode speed:

- With FCLK/MEMCLK at the firmware's top level (1977/1000 MHz during the run), decode is 50-55 tok/s.
- With the trial governor's clock steps, it's 32-34.
- With nothing set, it's 11.

Prefill barely moves, because it's compute-bound. On the CPU, Q4_0 decodes 8% faster than Q4_K_M and prefills
10% slower.

`2-no-governor` was meant to be `policy=max`. The powersaved on the yoga predated that policy and exited at once
(`powersaved-max.log`), so this row records the firmware's default clocks instead. The powersave service was
restarted after each run. Later that day a newer powersaved (rev 298f37c6), which has `policy=max` and
`policy=auto`, was installed on the yoga.
