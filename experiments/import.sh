#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
curl -fsSL https://raw.githubusercontent.com/TellinaTool/nl2bash/d6b9f5bdff45621d190134e31ab63b7bf7002190/data/bash/all.nl > "$tmp/nl"
curl -fsSL https://raw.githubusercontent.com/princeton-nlp/intercode/c3e46d827cfc9d4c704ec078f7abf9f41e3191d8/data/nl2bash/test_queries.json > "$tmp/ic"
echo "1db0c529c350b463919624550b8f5882a97c42ad5051c7d49fbc496bc4e8b770  $tmp/nl" | sha256sum -c -
echo "d24a7a1eb61c2621c48a42f942d08f6aa02066630ab49c2a07de2530a226e0aa  $tmp/ic" | sha256sum -c -
for n in 292 905 944 993 12055 12333; do
 mkdir -p tasks/nl-$n
 sed -n "${n}p" "$tmp/nl" > tasks/nl-$n/instruction.md
done
for i in 0 11 12 14 17 19; do
 mkdir -p tasks/ic-$i
 jq -r ".[$i].query" "$tmp/ic" > tasks/ic-$i/instruction.md
done
# The larger set, scored apart from the first 16. NL2Bash: the lines in the order of a shuffle seeded with 20261227, less those that are
# vague, repeat another or need more than files under /testbed. InterCode: what is left of its 24 that has one checkable answer.
for n in 2150 2061 7457 11998 831 2307 5952 8318 1475 11638 6274 7423 1408 3242 894 2439 965 6211 12529 1436 12406 280; do
 mkdir -p tasks-more/nl-$n
 sed -n "${n}p" "$tmp/nl" > tasks-more/nl-$n/instruction.md
done
for i in 1 2 3 4 6 8 9 13 16 18 20 22; do
 mkdir -p tasks-more/ic-$i
 jq -r ".[$i].query" "$tmp/ic" > tasks-more/ic-$i/instruction.md
done
