# vserve.sh MODEL.gguf ALIAS: for the Vibe comparison, on the yoga's GPU under Akuma: 16384, one slot, no shift
export LD_LIBRARY_PATH=/opt/llama-hip/variants/q2p:/opt/llama-hip:/opt/hip/lib
X="-ctxcp 2"; [ "$2" = bonsai ] || { export LD_LIBRARY_PATH=/opt/llama-hip:/opt/hip/lib; X="-ub 256 -ctxcp 0"; }   # Ministral with its fast-path copies fits 6 GiB only with the smaller buffer
echo smu=p:1b:960 > /dev/power
exec /opt/llama-hip/llama-server -m /src/github.com/netoneko/gym-lfm3/runs/models/$1 -ngl 99 -t 6 --load-mode none -c 16384 -np 1 -cram 0 $X -fa on --jinja --no-context-shift --host 0.0.0.0 --port 8080 --alias local --no-webui
