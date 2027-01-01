# serve-ryzen.sh LLAMA-SERVER MODEL.gguf: for the Vibe comparison, on the workstation's GPU: 16384, one slot, no shift
exec "$1" -m "$2" -ngl 99 -t 6 -c 16384 -np 1 -cram 0 -ctxcp 2 -fa on --jinja --no-context-shift --host 127.0.0.1 --port 8090 --alias local --no-webui
