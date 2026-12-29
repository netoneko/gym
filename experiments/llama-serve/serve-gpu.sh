# serve-gpu.sh QUANT|FILE.gguf: LFM3 on the Radeon 840M (port 8080, alias lfm3), or another model of runs/models. CTX sets
# the context of both slots together (Ministral 3 3B: 104 KiB a token, 16384 at most beside it in a 6 GiB pool). Two 16k slots, F16 KV cache (the GPU's flash
# attention wants both halves of the cache in one type). Needs `gpu psp ring; gpu psp load; gpu queue; gpu gart` after boot.
# Prompt lookup (docs/hto-notebook.md 3.5): ADAPT=2 guesses 0 to GUESS (3 at most) tokens by odds measured while it runs,
# from the conversation and from earlier requests; ADAPT=1 from the conversation only (use it when runs must not
# influence each other's speed); ADAPT=0 guesses GUESS tokens after every MATCH known ones.
# LOG=1 (with ADAPT=2) keeps what the model wrote in /var/lib/llama/MODEL.ngl, so that a restart does not forget it: +20 % and
# more on work like earlier work, +1 % on new tasks. Off by default: with it every run changes the speed of all later ones.
# CACHE_MB: memory for the prompts of earlier conversations. The server's own default, 8 GiB, does not fit beside the 6 GiB GPU
# pool in 16 GB: it ended the server (out of memory) on 27 December 2026.
# KVU=1: both slots draw on all of CTX instead of half each. The memory is reserved at start, so this is what lets a model with a large cache keep a 16k
# conversation; meow's background compaction needs only 2-3k in the second slot.
# GPU clock ceiling (SetSoftMaxGfxClk, MHz; GPU_MHZ=2900 is the top): decode waits for memory, so 2400 costs 6 % of
# its speed and 31 % of the package power (docs/lfm3-gpu-840m.md).
echo "smu=p:1b:$(printf %x ${GPU_MHZ:-2400})" > /dev/power
B=/opt/llama-hip
D=/src/github.com/netoneko/gym-lfm3/runs/models
M=$D/LFM3-1.7B-$1.gguf
[ -f "$D/$1" ] && M=$D/$1
if [ "${LOG:-0}" = 1 ]; then
    mkdir -p /var/lib/llama
    export LLAMA_NGRAM_LOG=/var/lib/llama/$(basename $M .gguf).ngl
fi
LLAMA_NGRAM_ADAPT=${ADAPT:-2} LD_LIBRARY_PATH=$B:/opt/hip/lib exec $B/llama-server -m $M -ngl 99 -t 6 \
    --spec-type ngram-simple --spec-ngram-simple-size-n ${MATCH:-1} --spec-ngram-simple-size-m ${GUESS:-3} \
    -c ${CTX:-32768} -np 2 $([ "${KVU:-0}" = 1 ] && echo --kv-unified) -cram ${CACHE_MB:-1024} -fa on -ctk f16 -ctv f16 --jinja --host 0.0.0.0 --port 8080 --alias lfm3 --no-webui
