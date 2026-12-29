# round.sh FROM TO [MODEL...]: the review round on the yoga's Akuma, runs FROM to TO, of all three models or those named.
# Ministral's two slots share 16k (KVU=1): twice 16k does not fit beside it in the 6 GiB GPU pool.
# A run is every model with both instructions, so a round that is cut short still compares.
# Each model is loaded anew every run; ADAPT=1 keeps one run from changing the speed of the next. Stops below 15 % battery.
# Log: /root/oofbox/out/round.log, server logs beside it.
G=/src/github.com/netoneko/gym-lfm3/experiments/llama-serve; O=/root/oofbox/out; mkdir -p $O
p() { sed -n "s/^$1=//p" /proc/power; }
say() { echo "$(date +%T) $*" >> $O/round.log; }
from=$1 to=$2; shift 2
for run in $(seq $from $to); do
    for n in ${*:-lfm3 ministral gemma}; do
        export CTX=32768 KVU=0
        case $n in
            lfm3) m=$n:Q4_K_M ;;
            ministral) m=$n:Ministral-3-3B-Instruct-2512-Q4_K_M.gguf CTX=16384 KVU=1 ;;
            gemma) m=$n:gemma-4-E2B-it-Q4_K_M-hip.gguf ;;
        esac
        [ "$(p ac)" = 0 ] && [ "$(p percent)" -lt 15 ] && { say "battery low, stopped before run $run ${m%%:*}"; exit 1; }
        ADAPT=1 sh $G/serve-gpu.sh ${m#*:} > $O/serve-${m%%:*}-$run.log 2>&1 & srv=$!
        for i in $(seq 60); do curl -s -m 2 http://127.0.0.1:8080/health | grep -q ok && break; kill -0 $srv || break; sleep 2; done
        curl -s -m 2 http://127.0.0.1:8080/health | grep -q ok || { say "${m%%:*} did not start"; kill $srv; wait $srv; continue; }
        for arm in read prove; do
            e=$(p pkg_energy_uj)
            r=$(sh /root/oofbox-agent/review.sh ${m%%:*} $arm $run any:256 2>&1 | tail -1)
            say "$r, package $(( ($(p pkg_energy_uj) - e) / 1000000 )) J, ac $(p ac), $(p percent) %"
        done
        kill $srv; wait $srv
    done
done
say done
