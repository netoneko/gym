#!/bin/sh
# matrix.sh ROOT OUT RESTART: the 18 reviews in turn; RESTART is a command that starts the server again. Finished runs are skipped.
here=$(cd "$(dirname "$0")" && pwd); up() { curl -s -m 10 "http://${GYM_HOST:-192.168.1.183}:8080/health" | grep -q '"ok"'; }
for seed in 1 2 3; do for context in 4096 12288; do
  case $seed in 1) order="own list forget" ;; 2) order="list forget own" ;; 3) order="forget own list" ;; esac
  for policy in $order; do
    for try in 1 2; do
      up || sh -c "$3" || exit 1
      sh "$here/run.sh" "$1" "$2" $policy $context $seed; up && ! grep -q "too many failed turns" "$2/$policy-$context-$seed/text.txt" && break
      mkdir -p "$2/broken"; mv "$2/$policy-$context-$seed" "$2/broken/$policy-$context-$seed-$try"; echo "broken: $policy $context $seed"
    done
  done
done; done
