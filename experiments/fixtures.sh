#!/bin/bash
# Materialize our restricted Harbor task profile next to the pinned instructions.
set -eu
cd "$(dirname "$0")"
for dir in tasks/*; do
 (
 cd "$dir"
 mkdir -p environment tests solution
 cat > task.toml <<'TOML'
version = "1.0"
[agent]
timeout_sec = 60.0
[verifier]
timeout_sec = 10.0
TOML
 cat > environment/Dockerfile <<'DOCKER'
FROM alpine:3.23
RUN apk add --no-cache bash
WORKDIR /testbed
COPY setup.sh /setup.sh
RUN bash /setup.sh
DOCKER
 case "${dir##*/}" in
 ic-0) setup='mkdir a b; touch a/x a/y b/z'; solve='find /testbed | wc -l'; check='[ "$out" = 6 ]';;
 ic-11) setup='mkdir -p a/b c; touch c/x'; solve='rmdir a/b a'; check='[ ! -e a ] && [ -f c/x ]';;
 ic-12) setup='mkdir sub; echo A > a.txt; echo B > sub/b.txt; touch keep'; solve='mv a.txt a.md; mv sub/b.txt sub/b.md'; check='[ -f a.md ] && [ -f sub/b.md ] && [ "$(cat a.md)" = A ] && [ "$(cat sub/b.md)" = B ] && [ ! -e a.txt ] && [ ! -e sub/b.txt ] && [ -f keep ]';;
 ic-14) setup='mkdir subdir1 subdir2 subdir3; touch other'; solve='ls -d /testbed/*/ | grep -v subdir1'; check='[ "$(echo "$out" | sed "s|/$||;s|.*/||" | sort)" = "$(printf "subdir2\nsubdir3")" ]';;
 ic-17) setup='mkdir -p dir3/subdir1/subsubdir1; seq 1 15 > dir3/subdir1/subsubdir1/textfile3.txt'; solve='tail dir3/subdir1/subsubdir1/textfile3.txt'; check='[ "$out" = "$(seq 6 15)" ]';;
 ic-19) setup='mkdir -p dir1/subdir1; printf "[\n\"value3\"\n]\n" > dir1/subdir1/jsonfile1.json'; solve='grep -n value3 dir1/subdir1/jsonfile1.json'; check='[ "$out" = "2:\"value3\"" ]';;
 nl-292) setup=':'; solve='printf exampleString | md5sum'; check='[ "${out%% *}" = c5304ac058cf87ad47d87c54b553044e ]';;
 nl-905) setup='printf "abc\n\n \nx\n" > foo.c'; solve='grep -c "[^[:space:]]" foo.c'; check='[ "${out%% *}" = 2 ]';;
 nl-944) setup='seq 1 7 > myfile.txt'; solve='wc -l myfile.txt'; check='[ "${out%% *}" = 7 ]';;
 nl-993) setup='mkdir a; touch x a/y .hidden'; solve='find . -type f | wc -l'; check='[ "$out" = 3 ]';;
 nl-12055) setup='touch a.jpg b.jpg c.png'; solve='ls *.jpg'; check='[ "$(echo "$out" | sed "s|.*/||" | sort)" = "$(printf "a.jpg\nb.jpg")" ]';;
 nl-12333) setup='touch test tests'; solve='find . -name test'; check='[ "${out##*/}" = test ]';;
 skip-*) setup=':'; solve='echo SKIP'; check='[ "$out" = SKIP ]';;
 *) exit 1;;
 esac
 printf '#!/bin/bash\nset -e\n%s\n' "$setup" > environment/setup.sh
 printf '#!/bin/bash\nset -e\n%s\n' "$solve" > solution/solve.sh
 cat > tests/test.sh <<TEST
#!/bin/bash
set -eu
cd /testbed
out=\$(cat /logs/agent/stdout)
reward=0
if $check; then reward=1; fi
echo "\$reward" > /logs/verifier/reward.txt
TEST
 )
done
