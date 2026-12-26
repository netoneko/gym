# A/B/A on the Q4_0 requant: Vulkan b13710, HRX (akuma 877d0cb3c tree), Vulkan; then HRX graph splits.
H=/root/hrx/llama-hrx; V=/root/llama-vk/llama-b13710; M=/root/hrx/LFM3-1.7B-Q4_0-requant.gguf
O=/root/hrx/out-q40; mkdir -p $O
ARGS="-m $M -ngl 99 -t 4 -p 512,2048 -n 128 -r 3 -o md"
{ date; system76-power profile; sha256sum $M; } > $O/env.txt 2>&1
(cd $V && ./llama-bench $ARGS) > $O/1-vulkan.md 2> $O/1-vulkan.err
(cd $H && LD_LIBRARY_PATH=$H ./llama-bench $ARGS) > $O/2-hrx.md 2> $O/2-hrx.err
(cd $V && ./llama-bench $ARGS) > $O/3-vulkan.md 2> $O/3-vulkan.err
cd $H && LD_LIBRARY_PATH=$H GGML_SCHED_DEBUG=2 timeout 300 ./llama-completion -v -m $M -dev HRX0 -ngl 99 -t 4 --temp 0 -n 4 -no-cnv -fa off -p hi > /dev/null 2> $O/sched.err < /dev/null
cd $H && LD_LIBRARY_PATH=$H timeout 300 ./llama-completion -m $M -dev HRX0 -ngl 99 -t 4 --temp 0 -n 48 -no-cnv -p "The three largest planets in the solar system are" > $O/completion-hrx.txt 2> $O/completion-hrx.err < /dev/null
date >> $O/env.txt; echo done > $O/DONE
