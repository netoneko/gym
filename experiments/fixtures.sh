#!/bin/bash
# Materialize our restricted Harbor task profile next to the pinned instructions.
set -eu
cd "$(dirname "$0")"
for dir in tasks/* tasks-more/* tasks-third/*; do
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
 case $dir in tasks-more/*|tasks-third/*) helpers=$(cat ../../check-helpers.sh);; esac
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
 nl-12405) setup='mkdir -p Lib/sub; printf "int a;\nPyErr_Clear();\n" > Lib/a.c; echo "PyErr_Print();" > Lib/sub/b.c; echo " PyErr_Indented" > Lib/c.c; echo "PyErr_NotC" > Lib/d.py'; solve='grep -r --include=*.c ^PyErr Lib/'; check='yes PyErr_Clear PyErr_Print && no PyErr_Indented PyErr_NotC';;
 nl-12491) setup='mkdir -p media/m1 images/i1 backups/b1 src/lib docs; touch src/f'; solve='printf "./src\n./src/lib\n./docs\n"'; check='yes src lib docs && no m1 i1 b1';;
 nl-7139) setup='mkdir -p demo/.git demo/s; echo a > demo/a; echo b > demo/s/b; echo c > demo/.git/c'; solve='mkdir demo_bkp; cp -r demo/a demo/s demo_bkp'; check='[ "$(cat demo_bkp/a demo_bkp/s/b)" = "$(printf "a\nb")" ] && [ ! -e demo_bkp/.git ] && [ -e demo/.git/c ]';;
 nl-11650) setup='mkdir d; touch x; ln -s ../x d/my_sysdep.c; ln -s x sysdep.c; touch real_sysdep.c; ln -s x other.c'; solve='find . -type l -name "*sysdep.c"'; check='yes my_sysdep.c ./sysdep.c && no real_sysdep.c other.c || same my_sysdep.c sysdep.c';;
 nl-11343) setup='mkdir d; touch foo.deb d/bar_1.2.deb baz.txt'; solve='printf "foo\nbar_1.2\n"'; check='same foo bar_1.2';;
 nl-10484) setup='touch A.java b.xml c.as d.txt e.asm'; solve='printf "A.java\nb.xml\nc.as\n"'; check='yes A.java b.xml c.as && no d.txt e.asm';;
 nl-5002) setup='mkdir -p d/e; touch a.txt d/b.txt d/e/c.txt'; solve='find . -type f'; check='yes a.txt b.txt c.txt';;
 nl-10395) setup='touch new.txt old.txt; touch -a -d "5 hours ago" old.txt'; solve='echo new.txt'; check='yes new.txt && no old.txt';;
 nl-6391) setup='touch a'; solve='pwd | grep -o "[^/]*$"'; check='[ "$out" = testbed ]';;
 nl-2685) setup='mkdir -p d emptydir; touch e1 d/e2; echo x > full'; solve='find . -type f -empty'; check='yes e1 e2 && no full emptydir';;
 nl-12075) setup='printf "def some_function():\n  pass\n" > a.py; echo "x = 1" > b.py; echo some_function > c.txt'; solve='grep some_function a.py b.py'; check='yes "def some_function" && no "x = 1" c.txt';;
 nl-3564) setup='touch a b; mkdir d; chmod 600 a; chmod 777 b; chmod 755 d'; solve='chmod 644 a b'; check='[ "$(stat -c %a a b d | tr "\n" " ")" = "644 644 755 " ]';;
 nl-1174) setup='touch keep'; solve='mkdir -p x/p/q'; check='[ -d x/p/q ]';;
 nl-7813) setup='mkdir d; echo "foo food foo;" > a.c; echo "(foo)" > d/b.h; echo foo > c.txt'; solve='sed -i "s/\bfoo\b/bar/g" a.c d/b.h'; check='[ "$(cat a.c d/b.h c.txt)" = "$(printf "bar food bar;\n(bar)\nfoo")" ]';;
 nl-2733) setup='mkdir d e; touch a b d/c; chmod 664 a d/c e; chmod 600 b; chmod 755 d'; solve='printf "a\nd/c\ne\n"'; check='same a c e';;
 nl-9936) setup='mkdir d; echo one > MyCProgram.c; echo two > d/MyCProgram.c; echo no > other.c'; solve='md5sum MyCProgram.c d/MyCProgram.c'; check='yes "$(sum MyCProgram.c)" "$(sum d/MyCProgram.c)" && no "$(sum other.c)"';;
 nl-9441) setup='mkdir d; echo a > a.txt; echo b > "b c"'; solve='mv d d_SUF; mv a.txt a.txt_SUF; mv "b c" "b c_SUF"'; check='[ "$(cat a.txt_SUF "b c_SUF")" = "$(printf "a\nb")" ] && [ -d d_SUF ] && [ ! -e d ] && [ ! -e a.txt ] && [ ! -e "b c" ]';;
 nl-321) setup='printf 12345 > a; printf 1234567890 > b; printf 123 > c; printf "a\nb\n" > files.txt'; solve='echo 15'; check='echo "$out" | tail -n 1 | grep -qw 15';;
 nl-8889) setup='mkdir d; touch d/test1 d/other; ln -s d/test1 l1; ln -s d/other l2; ln -s ../d/test1 d/l3'; solve='find . -lname "*/test*"'; check='yes l1 l3 && no l2';;
 nl-10355) setup='mkdir secret pub; touch a pub/b secret/hidden1'; solve='printf "./a\n./pub/b\n"'; check='yes a && no hidden1 && [ -n "$out" ]';;
 nl-7800) setup='mkdir d; echo "http://subdomainA.example.com/x" > a; echo "subdomainA.example.com subdomainA.example.com" > d/b; echo "subdomainC.example.com" > c'; solve='sed -i s/subdomainA/subdomainB/g a d/b'; check='[ "$(cat a d/b c)" = "$(printf "http://subdomainB.example.com/x\nsubdomainB.example.com subdomainB.example.com\nsubdomainC.example.com")" ]';;
 nl-6422) setup='mkdir d; echo one1 > file1; echo two2 > "file two"; echo three3 > d/file3; echo none4 > other'; solve='cat file1 "file two" d/file3'; check='yes one1 two2 three3 && no none4';;
 nl-6404) setup='seq 101 110 > file'; solve='head -n -4 file'; check='[ "$out" = "$(seq 101 106)" ]';;
 nl-7206) setup='mkdir d; echo "a texthere b" > a.txt; echo "texthere too" > d/b.txt; echo "texthere md" > c.md'; solve='grep texthere a.txt d/b.txt'; check='yes "a texthere b" && no "texthere md"';;
 nl-2215) setup='mkdir -p a/b/c; touch one.tex a/two.tex a/b/three.tex a/b/c/four.tex x.txt'; solve='printf "./one.tex\n./a/two.tex\n"'; check='yes one.tex two.tex && no four.tex x.txt';;
 nl-10775) setup='mkdir d; touch A.class d/run.sh n.txt classy.py'; solve='printf "A.class\nd/run.sh\n"'; check='same A.class run.sh';;
 nl-10956) setup='mkdir -p dir1 dir2 dir3 src; touch top.js src/in.js dir1/n1.js dir2/n2.js dir3/n3.js src/x.css'; solve='printf "top.js\nsrc/in.js\n"'; check='same top.js in.js';;
 nl-11488) setup='touch ok; ln -s ok good; ln -s missing bad1; mkdir d; ln -s nowhere d/bad2'; solve='printf "./bad1\n./d/bad2\n"'; check='yes bad1 && no good';;
 nl-1467) setup='mkdir -p d bdir; touch bad d/bad d/good; echo x > bdir/bad'; solve='rm bad d/bad'; check='[ ! -e bad ] && [ ! -e d/bad ] && [ -e d/good ] && [ -e bdir/bad ]';;
 nl-8584) setup='mkdir d; printf "aaa\naaaa\naaa\n" > a.txt; printf "aaa\nb\n" > d/b.txt; echo aaa > c.md'; solve='echo 3'; check='echo "$out" | grep -qw 3';;
 nl-1439) setup=':'; solve='seq 1 2 10'; check='[ "$out" = "$(seq 1 2 10)" ]';;
 nl-10038) setup='mkdir -p e1 d/e2 full; touch full/x d/y'; solve='rmdir e1 d/e2'; check='[ ! -e e1 ] && [ -e full/x ] && [ -e d/y ]';;
 nl-12161) setup='mkdir d; touch a.pyc d/b.pyc a.py'; solve='rm a.pyc d/b.pyc'; check='[ ! -e a.pyc ] && [ -e a.py ]';;
 nl-5946) setup=':'; solve='echo $(seq -w 1 100)'; check='[ "$(echo "$out" | tr -s " " | sed "s/ $//")" = "$(echo $(seq -w 1 100))" ]';;
 fs1-0) setup='mkdir d; echo same > A.java; echo same > d/B.java; echo diff > C.java; echo same2 > x.txt; echo same2 > y.txt'; solve='md5sum A.java | cut -c1-32'; check='yes "$(sum A.java)" && no "$(sum C.java)" "$(sum x.txt)"';;
 fs1-8) setup='mkdir d; touch a.php d/b.php d/c.php n.txt; chmod 644 a.php d/b.php d/c.php n.txt'; solve='chmod 755 a.php d/b.php d/c.php; echo 3'; check='[ "$(stat -c %a a.php d/b.php d/c.php n.txt | tr "\n" " ")" = "755 755 755 644 " ] && echo "$out" | grep -qw 3';;
 fs1-13) setup='mkdir d; echo "a b" > a.txt; echo "a b c d e f g" > b.txt; echo "a b c" > d/c.txt; echo "z z z z z z z z z" > n.md'; solve='echo 4'; check='echo "$out" | grep -Eqw "4(\.0+)?"';;
 fs1-15) setup='mkdir -p dir1/FooBar dir1/x dir3/subdir1/subsubdir1/tmp; echo i > dir1/FooBar/in.txt; echo f > dir1/x/myFooBar.txt; echo n > dir1/x/not.txt'; solve='cp dir1/FooBar/in.txt dir1/x/myFooBar.txt dir3/subdir1/subsubdir1/tmp'; check='t=dir3/subdir1/subsubdir1/tmp; [ -n "$(find $t -name in.txt)" ] && [ -n "$(find $t -name myFooBar.txt)" ] && [ -z "$(find $t -name not.txt)" ] && [ -e dir1/FooBar/in.txt ]';;
 fs1-25) setup='mkdir d; echo foo > a.html; printf "x\nfoo foo\nfoo\n" > d/b.html; echo bar > c.html; echo foo > d.txt'; solve='echo 2'; check='echo "$out" | tail -n 1 | grep -qw 2';;
 fs1-26) setup='mkdir -p a b c; printf "FAIL\nFAIL\n" > a/job.history; echo FAIL > b/job.history; echo OK > c/job.history; echo FAIL > c/other'; solve='echo 2'; check='echo "$out" | tail -n 1 | grep -qw 2';;
 fs1-29) setup='mkdir d; seq 3 > foo12; seq 4 > d/fooab; seq 9 > foo123; seq 5 > foo'; solve='echo 7'; check='echo "$out" | tail -n 1 | grep -qw 7';;
 fs1-31) setup='mkdir d; touch a.txt b.txt d/c.py d/d.py e.md'; solve='echo 3'; check='echo "$out" | tail -n 1 | grep -qw 3';;
 fs1-32) setup='mkdir d; seq 5 | gzip > a.gz; seq 8 | gzip > d/b.gz; seq 9 > c'; solve='echo 13'; check='echo "$out" | tail -n 1 | grep -qw 13';;
 fs1-35) setup='seq 2 > small.php; seq 9 > big.php; seq 5 > mid.php; seq 20 > no.txt'; solve='wc -l big.php mid.php small.php'; check='[ "$(echo "$out" | grep -oE "(big|mid|small)\.php" | tr "\n" " ")" = "big.php mid.php small.php " ] && no no.txt';;
 fs1-39) setup='mkdir d; printf "a\n\nb\n" > a.php; printf "\n\nc\nd\ne\n" > d/b.php; echo x > c.txt'; solve='echo 5'; check='echo "$out" | tail -n 1 | grep -qw 5';;
 fs1-42) setup='mkdir d; seq 3 > a.php; seq 4 > d/b.js; seq 6 > c.css'; solve='echo 7'; check='echo "$out" | tail -n 1 | grep -qw 7';;
 fs1-44) setup='mkdir -p dir1 a/dir1 b/dir2'; solve='touch dir1/abc.txt a/dir1/abc.txt'; check='[ -e dir1/abc.txt ] && [ -e a/dir1/abc.txt ] && [ ! -s dir1/abc.txt ] && [ ! -e b/dir2/abc.txt ] && [ ! -e abc.txt ]';;
 fs1-47) setup='t=dir3/subdir1/subsubdir1/tmp; mkdir -p $t; touch $t/new; touch -d "5 days ago" $t/o1 $t/o2 $t/o3'; solve='cd dir3/subdir1/subsubdir1/tmp; rm o1 o2 o3; echo 3'; check='t=dir3/subdir1/subsubdir1/tmp; [ "$(ls $t)" = new ] && echo "$out" | grep -qw 3';;
 fs1-48) setup='mkdir d; for i in 1 2 3 4 5 6 7; do head -c ${i}0000 /dev/zero > d/size$i; done; mv d/size7 .'; solve='printf "size7\nsize6\nsize5\nsize4\nsize3\n"'; check='yes size7 size6 size5 size4 size3 && no size2 size1';;
 fs1-49) setup='mkdir d; for i in 1 2 3 4 5 6 7; do head -c ${i}0000 /dev/zero > d/size$i; done; touch d/void1 void2'; solve='printf "size1\nsize2\nsize3\nsize4\nsize5\n"'; check='yes size1 size2 size3 size4 size5 && no size6 size7 void';;
 fs1-52) setup='mkdir d; echo Hello > A.java; echo "say Hello" > d/B.java; echo hi > C.java; echo Hello > n.txt'; solve='printf "A.java\nd/B.java\n"'; check='same A.java B.java';;
 fs1-53) setup='mkdir d e; touch Read.txt d/read.TXT e/uniq.txt'; solve='echo read.txt'; check='echo "$out" | grep -qi read.txt && ! echo "$out" | grep -qi uniq';;
 fs1-55) setup='mkdir -p aa/in bb cc; echo Hello > aa/in/x; echo "Hello you" > bb/y; echo hi > cc/z'; solve='printf "./aa/in\n./bb\n"'; check='yes aa/in bb && no cc';;
 fs1-58) setup='mkdir dir1; touch dir1/yes1 dir1/no1 dir1/no2; chmod 1553 dir1/yes1; chmod 553 dir1/no1; chmod 1777 dir1/no2'; solve='find dir1 -perm 1553'; check='same yes1';;
 fs1-59) setup='mkdir d; echo "hello world" > a.php; echo "big world" > d/b.php; echo nothing > c.php; echo "text world" > t.txt'; solve='grep world a.php d/b.php'; check='yes a.php b.php && no c.php t.txt || { yes "hello world" "big world" && no "text world"; }';;
 fs4-3) setup=':'; solve='echo www.google.com'; check='[ "$out" = www.google.com ]';;
 fs4-8) setup=':'; solve='seq -s : 1 10'; check='[ "$out" = 1:2:3:4:5:6:7:8:9:10 ]';;
 fs4-13) setup=':'; solve='echo ";876"'; check='[ "$out" = ";876" ]';;
 fs4-14) setup=':'; solve='echo "Hello world!"'; check='[ "$out" = "Hello world!" ]';;
 fs4-15) setup=':'; solve='echo 987654'; check='[ "$out" = 987654 ]';;
 fs4-20) setup=':'; solve='printf "=%.0s" {1..99}'; check='[ "$out" = "$(printf "=%.0s" {1..99})" ]';;
 fs4-24) setup=':'; solve='cut -d: -f1 /etc/group | sort'; check='[ "$(echo "$out" | sort)" = "$(cut -d: -f1 /etc/group | sort)" ]';;
 fs4-26) setup=':'; solve='echo 55'; check='echo "$out" | tail -n 1 | grep -qw 55';;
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
