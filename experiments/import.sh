#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
curl -fsSL https://raw.githubusercontent.com/TellinaTool/nl2bash/d6b9f5bdff45621d190134e31ab63b7bf7002190/data/bash/all.nl > "$tmp/nl"
curl -fsSL https://raw.githubusercontent.com/princeton-nlp/intercode/c3e46d827cfc9d4c704ec078f7abf9f41e3191d8/data/nl2bash/test_queries.json > "$tmp/ic"
for i in 1 4; do
 curl -fsSL https://raw.githubusercontent.com/princeton-nlp/intercode/c3e46d827cfc9d4c704ec078f7abf9f41e3191d8/data/nl2bash/nl2bash_fs_$i.json > "$tmp/fs$i"
done
echo "60f88e1aacc7ebba535093f9890c5c33203f4e5f32958e0e94fbe90ec4f01c82  $tmp/fs1" | sha256sum -c -
echo "ce41b89450f87765a02a51df259ca0c1762e8249185c022adb089147e2c16200  $tmp/fs4" | sha256sum -c -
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
# The third set (29 December 2026), scored apart too. NL2Bash: the same shuffle, positions 139 to 283, chosen by the same rule. InterCode:
# from its sets for /testbed (fs1) and without files (fs4), less those that repeat another or have no single checkable answer.
for n in 12405 12491 7139 11650 11343 10484 5002 10395 6391 2685 12075 3564 1174 7813 2733 9936 9441 321 8889 10355 7800 6422 6404 7206 2215 10775 10956 11488 1467 8584 1439 10038 12161 5946; do
 mkdir -p tasks-third/nl-$n
 sed -n "${n}p" "$tmp/nl" > tasks-third/nl-$n/instruction.md
done
for i in 0 8 13 15 25 26 29 31 32 35 39 42 44 47 48 49 52 53 55 58 59; do mkdir -p tasks-third/fs1-$i; jq -r ".[$i].query" "$tmp/fs1" > tasks-third/fs1-$i/instruction.md; done
for i in 3 8 13 14 15 20 24 26; do mkdir -p tasks-third/fs4-$i; jq -r ".[$i].query" "$tmp/fs4" > tasks-third/fs4-$i/instruction.md; done
# The fourth set (2 January 2027), for the four rules. The same shuffle, positions 285 to 504, in order, by the same rule.
for n in 10668 6789 783 11446 4156 9276 10201 8462 1337 11981 6677 5412 4955 9315 646 6683 8529 7938 7565 11540 702 8564 9977 9699 8997 9160 976 6249 10208 11788 7953 7697 10126 3471 800 10224 3511 2088 5690 2161 6575 5836 11712 12252 8372 5844 8162 4228 1163 1695 5614 9317 4868 1909 4649 11504 8537 10067 7721 9338; do
 mkdir -p tasks-fourth/nl-$n
 sed -n "${n}p" "$tmp/nl" > tasks-fourth/nl-$n/instruction.md
done
# The fifth set (2 January 2027), for the semantic interventions. The same shuffle, positions 505 to 659, the same rule.
for n in 5963 8873 2806 8386 7156 3087 6348 11606 8801 10763 6494 6097 871 10203 8869 8437 2037 5665 6098 4512 2862 10162 11560 3097 3784 2120 6119 253 7435 12067 5364 12373 7349 11159 3924 11129 4378 2414 12162 530 7497 2121 7174 9552 1415 7261 6787 3241 8790 104 8526 7373 10297 703 11002 1618 3847 10722 8618 12280; do
 mkdir -p tasks-fifth/nl-$n
 sed -n "${n}p" "$tmp/nl" > tasks-fifth/nl-$n/instruction.md
done
# The sixth set (2 January 2027), for the placement of rules. The same shuffle, positions 660 to 972, the same rule.
for n in 5651 7606 6057 8544 2187 910 793 3618 9538 10338 1463 5458 7475 441 9392 6409 6051 5276 8563 11518 3373 5120 5073 2509 11008 5390 8789 2741 5744 11831 7612 6072 12139 6196 9390 2058 9384 8551 11983 10188 2646 184 12261 12396 11964 10025 4480 8574 705 11777 3418 450 10604 4967 5183 1582 9326 10367 1107 6264; do
 mkdir -p tasks-sixth/nl-$n
 sed -n "${n}p" "$tmp/nl" > tasks-sixth/nl-$n/instruction.md
done
