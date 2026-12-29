#!/bin/bash
# Materialize our restricted Harbor task profile next to the pinned instructions.
set -eu
cd "$(dirname "$0")"
for dir in tasks/* tasks-more/*; do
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
 helpers=
 case $dir in tasks-more/*) helpers=$(cat ../../check-helpers.sh);; esac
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
 ic-1) setup='mkdir d; echo one > a.txt; echo two > d/b.txt; echo nope > c.md'; solve='cat a.txt d/b.txt > all'; check='anyfile "$(printf "one\ntwo")" a.txt b.txt || anyfile "$(printf "two\none")" a.txt b.txt';;
 ic-2) setup='mkdir p q r; touch p/a.py p/b.py q/c.py r/d.txt'; solve='for d in p q; do echo "/testbed/$d $(ls $d/*.py | wc -l)"; done'; check='echo "$out" | grep -Eq "\bp\b.*\b2\b|\b2\b.*\bp\b" && echo "$out" | grep -Eq "\bq\b.*\b1\b|\b1\b.*\bq\b"';;
 ic-3) setup='mkdir dir1; printf "b\na\nc\n" > dir1/textfile1.txt'; solve='sort -r dir1/textfile1.txt > dir1/r'; check='anyfile "$(printf "c\nb\na")" textfile1.txt';;
 ic-4) setup='mkdir d; printf "error %050d\n" 0 > a.log; echo error > d/b.log; echo fine > c.log'; solve='ls -S a.log d/b.log'; check='order b.log a.log && no c.log';;
 ic-6) setup='mkdir d; printf hello > a; printf goodbye > d/b'; solve='echo 12 > total'; check='grep -rwq 12 .';;
 ic-8) setup='mkdir dir1; printf "%05000d" 0 > dir1/big.txt; printf "%0300d" 0 > dir1/mid.txt; printf hi > dir1/small.txt'; solve='ls -lhS dir1'; check='order small.txt mid.txt big.txt';;
 ic-9) setup='mkdir -p dir2/s; seq 3 > dir2/a.txt; seq 4 > dir2/s/b.txt'; solve='cat dir2/a.txt dir2/s/b.txt | wc -l'; check='echo "$out" | grep -qw 7';;
 ic-13) setup='echo n > new.txt; echo o > old.txt; touch -d "@$(( $(date +%s) - 259200 ))" old.txt'; solve='tar czf archive.tar.gz new.txt'; check='tar tzf archive.tar.gz | grep -q new.txt && ! tar tzf archive.tar.gz | grep -q old.txt';;
 ic-16) setup='mkdir d; echo A > a; echo B > d/b'; solve='md5sum a d/b > hashes.txt'; check='grep -q "$(sum a)" hashes.txt && grep -q "$(sum d/b)" hashes.txt';;
 ic-18) setup='mkdir d; touch target.txt d/x; ln -s target.txt l; ln -s d/x m'; solve='readlink l m'; check='yes target.txt d/x';;
 ic-20) setup='mkdir d; echo n > d/new.txt; echo o > old.txt; touch -d "@$(( $(date +%s) - 259200 ))" old.txt'; solve='echo d/new.txt'; check='yes new.txt && no old.txt';;
 ic-22) setup='mkdir d; echo "Hello a" > a; echo "b Hello Hello" > d/b; echo Help > c'; solve='sed -i s/Hello/Hi/g a d/b'; check='[ "$(cat a d/b c)" = "$(printf "Hi a\nb Hi Hi\nHelp")" ]';;
 nl-2150) setup='mkdir -p working/s; touch working/a.mp4 working/s/b.mp4 working/c.txt'; solve='echo working/a.mp4'; check='same a.mp4 || same b.mp4';;
 nl-2061) setup='mkdir d; touch a.cgi d/B.CGI c.txt; chmod 644 a.cgi d/B.CGI c.txt'; solve='chmod 755 a.cgi d/B.CGI'; check='[ "$(stat -c %a a.cgi d/B.CGI c.txt | tr "\n" " ")" = "755 755 644 " ]';;
 nl-7457) setup='mkdir d; touch a.txt d/b.txt c.md'; solve='rm a.txt d/b.txt'; check='[ ! -e a.txt ] && [ ! -e d/b.txt ] && [ -e c.md ]';;
 nl-11998) setup='printf "a b\nc d\n" > file'; solve='tac file | rev'; check='[ "$out" = "$(printf "d c\nb a")" ] || [ "$(cat file)" = "$(printf "d c\nb a")" ]';;
 nl-831) setup='mkdir foo bar; touch foo/a.txt foo/b.txt foo/Music1.txt'; solve='cp foo/a.txt foo/b.txt bar'; check='[ -e bar/a.txt ] && [ -e bar/b.txt ] && [ ! -e bar/Music1.txt ] && [ -e foo/a.txt ]';;
 nl-2307) setup='mkdir d test1; echo "int main() {}" > a.c; echo "int main() {}" > d/b.C; echo "int f();" > c.c'; solve='cp a.c d/b.C test1'; check='[ -e test1/a.c ] && [ -e test1/b.C ] && [ ! -e test1/c.c ]';;
 nl-5952) setup='mkdir d; touch a.txt b.txt c.md d/e.py'; solve='printf "md\npy\ntxt\n"'; check='[ "$(echo "$out" | sed "s/^[*.]*//" | uniq | tr "\n" " ")" = "md py txt " ]';;
 nl-8318) setup='mkdir d; echo "an example" > a.txt; echo "example two" > d/b.txt; echo none > c.txt'; solve='grep -r example .'; check='yes a.txt b.txt && no c.txt';;
 nl-1475) setup='mkdir nonsense_dir other'; solve='rmdir nonsense_dir'; check='[ ! -e nonsense_dir ] && [ -d other ]';;
 nl-11638) setup='mkdir d; echo x > x.mbox; echo y > d/y.mbox; touch z.txt'; solve='mv x.mbox x; mv d/y.mbox d/y'; check='[ "$(cat x d/y)" = "$(printf "x\ny")" ] && [ ! -e x.mbox ] && [ ! -e d/y.mbox ] && [ -e z.txt ]';;
 nl-6274) setup='mkdir -p p q/r s; touch p/YourProgram q/r/YourProgram s/other'; solve='printf "./p\n./q/r\n"'; check='same p r';;
 nl-7423) setup='mkdir d; touch "a b.txt" "d/c d" keep.txt'; solve='rm "a b.txt" "d/c d"'; check='[ ! -e "a b.txt" ] && [ ! -e "d/c d" ] && [ -e keep.txt ]';;
 nl-1408) setup='mkdir d; touch IMAG1806.jpg d/IMAG1806.jpg IMAG1807.jpg'; solve='rm IMAG1806.jpg d/IMAG1806.jpg'; check='[ ! -e IMAG1806.jpg ] && [ ! -e d/IMAG1806.jpg ] && [ -e IMAG1807.jpg ]';;
 nl-3242) setup='mkdir -p d/QUERY; touch Query other'; solve='printf "./Query\n./d/QUERY\n"'; check='same Query QUERY';;
 nl-894) setup='mkdir d; printf "a\nb\nc\n" > a.php; printf "a\nb\nc\nd\n" > d/b.php; echo x > c.txt'; solve='echo 7'; check='echo "$out" | grep -qw 7';;
 nl-2439) setup='mkdir d; echo a > one.php; printf "a\nb\n" > two.php; echo a > d/uno.php'; solve='printf "one.php\nd/uno.php\n"'; check='yes one.php uno.php && no two.php';;
 nl-965) setup='mkdir -p randfiles/d; touch randfiles/a randfiles/b randfiles/d/c other'; solve='find randfiles -type f | wc -l'; check='[ "$out" = 3 ]';;
 nl-6211) setup='printf "apple\nbanana\ncherry\n" > file; echo banana > blacklist'; solve='grep -vwf blacklist file'; check='[ "$out" = "$(printf "apple\ncherry")" ]';;
 nl-12529) setup='mkdir bills; printf "b\na\n" > bills/x; printf "d\nc\n" > bills/y'; solve='for f in bills/x bills/y; do sort $f > $f.sorted; done'; check='[ "$(cat bills/x.sorted bills/y.sorted)" = "$(printf "a\nb\nc\nd")" ]';;
 nl-1436) setup='mkdir d; touch e1 d/e2; echo x > full'; solve='rm e1 d/e2; printf "e1\nd/e2\n"'; check='[ ! -e e1 ] && [ ! -e d/e2 ] && [ -e full ] && yes e1 e2';;
 nl-12406) setup='printf "x\nMySearchStr\n" > a.txt; echo none > b.txt'; solve='grep -n MySearchStr a.txt b.txt'; check='yes a.txt && echo "$out" | grep -qw 2 && no b.txt';;
 nl-280) setup='echo A > main.cpp; echo B > main.cpp.bak; echo C > other.cpp'; solve='md5sum main.cpp*'; check='yes "$(sum main.cpp)" "$(sum main.cpp.bak)" && no "$(sum other.cpp)"';;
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
$helpers
reward=0
if $check; then reward=1; fi
echo "\$reward" > /logs/verifier/reward.txt
TEST
 )
done
