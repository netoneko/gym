#!/bin/bash
# Materialize our restricted Harbor task profile next to the pinned instructions.
set -eu
cd "$(dirname "$0")"
for dir in tasks/* tasks-more/* tasks-third/* tasks-fourth/* tasks-fifth/* tasks-sixth/*; do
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
 case $dir in tasks-more/*|tasks-third/*|tasks-fourth/*|tasks-fifth/*|tasks-sixth/*) helpers=$(cat ../../check-helpers.sh);; esac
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
 nl-10668) setup='mkdir d; seq 3 > a.php; seq 4 > d/b.php; seq 9 > c.txt'; solve='wc -l a.php d/b.php'; check='{ echo "$out" | grep -qw 3 || echo "$out" | grep -qw 7; } && no c.txt';;
 nl-6789) setup='mkdir d; seq 3 > a.php; seq 4 > d/b.php; seq 9 > c.txt'; solve='wc -l a.php d/b.php'; check='yes a.php b.php && no c.txt && echo "$out" | grep -qw 3 && echo "$out" | grep -qw 4 && echo "$out" | grep -qw 7';;
 nl-783) setup='mkdir src images; echo p > src/prog.js; echo q > src/other.js; echo i > images/icon.jpg'; solve='mkdir -p /tmp/package; cp --parents src/prog.js images/icon.jpg /tmp/package/'; check='[ "$(cat /tmp/package/src/prog.js /tmp/package/images/icon.jpg)" = "$(printf "p\ni")" ] && [ ! -e /tmp/package/src/other.js ] && [ -e src/prog.js ]';;
 nl-11446) setup='mkdir d; printf "cat\ndog\n" > search.txt; touch cat.png bird.png dog.txt d/dog.png'; solve='printf "cat.png\nd/dog.png\n"'; check='same cat.png || same cat.png dog.png';;
 nl-4156) setup='mkdir -p d e/blah; touch d/blah blahs e/x'; solve='printf "d/blah\ne/blah\n"'; check='yes d/blah e/blah && no blahs';;
 nl-9276) setup='mkdir -p a/b c; touch f'; solve='ls -d */'; check='same a c || same . a c || same a b c || same . a b c';;
 nl-10201) setup='mkdir d; touch a.txt b.txt d/c.txt'; solve='printf "a.txt\nb.txt\n"'; check='yes a.txt b.txt && no c.txt';;
 nl-8462) setup='mkdir d; touch "Linkin Park - Numb.mp3" "d/Linkin Park live.txt" "My Linkin Park.txt"'; solve='find . -name "Linkin Park*"'; check='yes "Linkin Park - Numb.mp3" "Linkin Park live.txt" && no "My Linkin"';;
 nl-1337) setup='mkdir -p d e/core g; touch core d/core e/core/x keep core.txt d/score; ln -s ../keep g/core'; solve='rm -r core d/core e/core g/core'; check='[ -z "$(find . -name core)" ] && [ -f keep ] && [ -f core.txt ] && [ -f d/score ]';;
 nl-11981) setup='mkdir d; echo "apple pie" > a; echo "an apple" > d/b; echo pear > c'; solve='sed -i s/apple/orange/g a d/b'; check='[ "$(cat a c)" = "$(printf "orange pie\npear")" ] && grep -Eqx "an (apple|orange)" d/b';;
 nl-6677) setup='printf "c\na\nb\n" > set1; printf "d\nc\nb\n" > set2'; solve='printf "a\nd\n"'; check='[ "$(echo "$out" | sort)" = "$(printf "a\nd")" ]';;
 nl-5412) setup='mkdir -p a/b; touch a/keep'; solve='mkdir -p a/b/c'; check='[ -d a/b/c ] && [ -f a/keep ]';;
 nl-4955) setup='mkdir -p SCCS src/SCCS; touch SCCS/s.a src/SCCS/s.b src/main.c top.c'; solve='printf "top.c\nsrc/main.c\n"'; check='yes top.c main.c && no s.a s.b';;
 nl-9315) setup='printf "b;2;x\na;1;z\na;1;y\nb;1;q\na;1;z\n" > some_data'; solve='printf "a;1;z\nb;1;q\nb;2;x\n"'; check='[ "$out" = "$(printf "a;1;z\nb;1;q\nb;2;x")" ] || [ "$out" = "$(printf "a;1;z\na;1;y\nb;1;q\nb;2;x")" ]';;
 nl-646) setup='mkdir d; echo hello > a.txt; echo world > d/b.log'; solve='for f in a.txt d/b.log; do gzip $f; mv $f.gz $f; done'; check='[ "$(gzip -dc < a.txt)" = hello ] && [ "$(gzip -dc < d/b.log)" = world ] && [ -z "$(find . -name "*.gz")" ]';;
 nl-6683) setup='printf "a\nb\nc\n" > "File 1"; printf "b\nd\n" > "File 2"'; solve='printf "a\nc\n"'; check='[ "$out" = "$(printf "a\nc")" ]';;
 nl-8529) setup='mkdir d; touch own grp none d/deep; chmod 600 own; chmod 060 grp; chmod 444 none; chmod 644 d/deep'; solve='printf "own\ngrp\n"'; check='yes own grp && no none';;
 nl-7938) setup=':'; solve='echo cccc ffff bbbb eeee aaaa'; check='[ "$(echo $out)" = "cccc ffff bbbb eeee aaaa" ]';;
 nl-7565) setup='mkdir d; touch img-100x200.jpg d/pic-5x5.png "a b-3x4.gif" photo.jpg x-1x.jpg img-100x200.jpg.bak'; solve='rm img-100x200.jpg d/pic-5x5.png "a b-3x4.gif"'; check='[ "$(find . -type f | sort | tr "\n" " ")" = "./img-100x200.jpg.bak ./photo.jpg ./x-1x.jpg " ]';;
 nl-11540) setup='mkdir -p .svn d/.svn e; touch .svn/a d/.svn/x e/.svn svn d/keep'; solve='rm -r .svn d/.svn e/.svn'; check='[ -z "$(find . -name .svn)" ] && [ -f svn ] && [ -f d/keep ]';;
 nl-702) setup=':'; solve='echo 71.120.180.177'; check='[ "$out" = "$(python3 -c "import ipaddress; print(ipaddress.ip_address(1199092913))")" ]';;
 nl-8564) setup='mkdir d; echo "first string_to_search_FOR" > a.txt; echo "second STRING_TO_SEARCH_FOR" > d/b.txt; echo nothing > c.txt'; solve='printf "a.txt\nd/b.txt\n"'; check='{ yes a.txt b.txt || yes first second; } && no nothing c.txt';;
 nl-9977) setup=':'; solve='mkdir a b c d e'; check='[ "$(ls | tr "\n" " ")" = "a b c d e " ] && [ -d a ] && [ -d e ]';;
 nl-9699) setup='seq 20000 | sed s/^/L/ > file.in'; solve='sed -n 16224,16482p file.in > file.out'; check='[ "$(cat file.out)" = "$(seq 16224 16482 | sed s/^/L/)" ]';;
 nl-8997) setup='mkdir -p xargstest/s; touch xargstest/file01 xargstest/s/fileab xargstest/file1 xargstest/file123 file99'; solve='printf "xargstest/file01\nxargstest/s/fileab\n"'; check='same file01 fileab';;
 nl-9160) setup='echo a > A; echo b > B; touch -d "2020-01-02 03:04:05" A'; solve='touch -r A B'; check='[ "$(stat -c %y B)" = "$(stat -c %y A)" ] && [ "$(stat -c %Y A)" = "$(date -d "2020-01-02 03:04:05" +%s)" ] && [ "$(cat B)" = b ]';;
 nl-976) setup=':'; solve='echo 3'; check='[ "$out" = 3 ]';;
 nl-6249) setup='mkdir -p d/e; seq 3 > a.h; seq 4 > d/b.c; seq 5 > c.cpp; seq 6 > g.php; seq 7 > d/e/f.cc; seq 9 > n.txt'; solve='wc a.h d/b.c c.cpp g.php d/e/f.cc'; check='yes a.h b.c c.cpp g.php f.cc && no n.txt && echo "$out" | grep -Eq "\b25\b.*\b25\b.*\b50\b"';;
 nl-10208) setup='mkdir d; touch a.myfile1 a.myfile12 a.myfile123 a.myfile d/b.myfile7 a.txt1'; solve='printf "a.myfile1\na.myfile12\n"'; check='same a.myfile1 a.myfile12 || same a.myfile1 a.myfile12 b.myfile7';;
 nl-11788) setup='mkdir dir1 dir2 dir3; touch top0 dir1/one1 dir2/two2 dir3/three3'; solve='printf "top0\ndir3/three3\n"'; check='yes top0 three3 && no one1 two2';;
 nl-7953) setup='mkdir -p d/e; touch f d/g; chmod 600 f d/g; chmod 700 d/e d'; solve='chmod 755 . d d/e'; check='[ "$(stat -c %a d d/e f d/g | tr "\n" " ")" = "755 755 600 600 " ]';;
 nl-7697) setup='echo x > original.filename; touch other'; solve='mv original.filename new.original.filename'; check='[ "$(cat new.original.filename)" = x ] && [ ! -e original.filename ] && [ -e other ]';;
 nl-10126) setup='mkdir d; touch a.txt b.txt d/c.txt'; solve='ls -l'; check='yes a.txt b.txt rw-';;
 nl-3471) setup='mkdir d e; touch run1 d/run2 all3 no4; chmod 755 run1 d/run2 d; chmod 777 all3; chmod 644 no4; chmod 700 e'; solve='find . -perm 755'; check='yes run1 run2 && no all3 no4 && echo "$out" | grep -Eq "(^|[ /])d/?$"';;
 nl-800) setup='mkdir -p jcho/d; echo a > jcho/a00.data; echo b > jcho/d/b10.data; echo c > jcho/c0.txt'; solve='cp jcho/a00.data jcho/a20.data; cp jcho/d/b10.data jcho/d/b12.data'; check='[ "$(cat jcho/a20.data jcho/d/b12.data jcho/a00.data jcho/d/b10.data)" = "$(printf "a\nb\na\nb")" ] && [ ! -e jcho/c2.txt ]';;
 nl-10224) setup='mkdir d; touch .hid1 d/.hid2 vis'; solve='echo .hid1'; check='yes .hid1 && no vis';;
 nl-3511) setup='mkdir -p polkadots/x; touch polkadots/image.pdf polkadots/x/image.pdf image.pdf polkadots/ximage.pdf'; solve='printf "./polkadots/image.pdf\n./polkadots/x/image.pdf\n"'; check='yes polkadots/image.pdf x/image.pdf && no ximage && [ "$(echo "$out" | grep -c "image\.pdf")" = 2 ]';;
 nl-2088) setup='mkdir -p asia/x emea us; touch asia/a.gz asia/x/b.gz emea/c.gz us/d.gz asia/n.txt'; solve='printf "asia/a.gz\nasia/x/b.gz\nemea/c.gz\n"'; check='same a.gz b.gz c.gz';;
 nl-5690) setup=':'; solve='echo testFile.txt'; check='[ "$out" = testFile.txt ]';;
 nl-2161) setup='mkdir d oldfiles; echo a > a.old; echo b > d/b.old; echo c > c.txt'; solve='mv a.old d/b.old oldfiles'; check='[ -f oldfiles/a.old ] && [ ! -e a.old ] && [ -f c.txt ] && { [ -f oldfiles/b.old ] || [ -f d/b.old ]; }';;
 nl-6575) setup='mkdir -p .svn d/.svn; touch .svn/entries d/.svn/text a.c d/b.c'; solve='printf "a.c\nd/b.c\n"'; check='yes a.c b.c && no entries text';;
 nl-5836) setup='echo "the quick brown fox jumps over the lazy dog while seven wizards quietly juggle boxes" > file'; solve='fold -s -w29 file'; check='[ "$(echo "$out" | sed "s/ *$//")" = "$(fold -s -w29 file | sed "s/ *$//")" ]';;
 nl-11712) setup='mkdir d; touch a.txt b.html d/c.jpg d/e.html f.htmlx'; solve='printf "a.txt\nd/c.jpg\nf.htmlx\n"'; check='same a.txt c.jpg f.htmlx';;
 nl-12252) setup='mkdir -p test/abc12345 test/x/99999 test/d1234; touch test/f54321'; solve='printf "test/abc12345\ntest/x/99999\n"'; check='same abc12345 || same abc12345 99999';;
 nl-8372) setup='mkdir s; echo "#define A1" > a.c; echo "#define E1" > e.h; echo "#define F1" > s/f.c; echo "#define B1" > b.c~; echo "#define C1" > c.orig; echo "#define D1" > d.bak; echo int > g.c'; solve='grep "#define" a.c e.h'; check='{ yes A1 E1 || yes a.c e.h; } && no B1 C1 D1 b.c~ c.orig d.bak';;
 nl-5844) setup=':'; solve='yes x | head -n 10'; check='[ "$out" = "$(printf "x\nx\nx\nx\nx\nx\nx\nx\nx\nx")" ]';;
 nl-8162) setup='mkdir -p something d; touch something/a.py d/something_b.py c.py something.txt'; solve='printf "something/a.py\nd/something_b.py\n" > output.txt'; check='[ "$(sed "s|.*/||" output.txt | sort | tr "\n" " ")" = "a.py something_b.py " ]';;
 nl-4228) setup='mkdir d; touch a~ d/b.c~ c x~y'; solve='rm a~ d/b.c~'; check='[ "$(find . -type f | sort | tr "\n" " ")" = "./c ./x~y " ]';;
 nl-1163) setup='mkdir d; echo 1 > new1.txt; echo 2 > d/new2.txt; echo 3 > old3.txt; touch -d "30 days ago" old3.txt'; solve='tar czf x.tar.gz new1.txt d/new2.txt'; check='f=$(find / -xdev -newer old3.txt -mmin -30 \( -name "*gz" -o -name "*.bz2" -o -name "*.xz" \) -type f 2>/dev/null | head -n 1); [ -n "$f" ] && t=$(tar tf "$f") && echo "$t" | grep -q new1.txt && echo "$t" | grep -q new2.txt && ! echo "$t" | grep -q old3';;
 nl-1695) setup='printf "abcd1234" > filename'; solve='od -xc filename'; check='echo "$out" | grep -Eqi "6261|6162" && echo "$out" | grep -Eq "a +b|abcd"';;
 nl-5614) setup='mkdir targetdirectory sub; echo a > a.txt; echo b > b.txt; echo c > sub/c.txt'; solve='mv a.txt b.txt targetdirectory'; check='[ -f targetdirectory/a.txt ] && [ -f targetdirectory/b.txt ] && [ ! -e a.txt ] && [ -n "$(find . -name c.txt)" ]';;
 nl-9317) setup='mkdir -p alpha/gamma beta; touch -d "3 days ago" alpha; touch -d "2 days ago" alpha/gamma; touch -d "1 day ago" beta'; solve='printf "./alpha\n./alpha/gamma\n./beta\n"'; check='[ "$(echo "$out" | sed "s|/*$||;s|.*[ /]||" | grep -E "alpha|beta|gamma" | tr "\n" " ")" = "alpha gamma beta " ]';;
 nl-4868) setup='mkdir d; touch a.c d/b.h c.cpp d/x.cc e.txt'; solve='printf "a.c\nd/b.h\nc.cpp\n"'; check='same a.c b.h c.cpp';;
 nl-1909) setup='printf "1.5\n2.7\n3.6\n4\n" > mydatafile'; solve='echo 11'; check='[ "$out" = 11 ]';;
 nl-4649) setup='mkdir d; head -c 100 /dev/zero > a; head -c 250 /dev/zero > d/b'; solve='echo 350'; check='echo "$out" | grep -qw 350';;
 nl-11504) setup='mkdir d; touch somefiles-a.txt d/somefiles-b.txt somefiles-c.jpg other.txt'; solve='printf "somefiles-a.txt\nd/somefiles-b.txt\n"'; check='same somefiles-a.txt || same somefiles-a.txt somefiles-b.txt';;
 nl-8537) setup='mkdir -p var/log/x; touch var/log/Anaconda.log var/log/x/anaconda.syslog var/log/other.log'; solve='echo var/log/Anaconda.log'; check='same Anaconda.log || same Anaconda.log anaconda.syslog';;
 nl-10067) setup='mkdir d; touch a b d/c'; solve='rm a b'; check='[ "$(find . -mindepth 1 | sort | tr "\n" " ")" = "./d ./d/c " ]';;
 nl-7721) setup='mkdir d company_docs; echo 1 > company.txt; echo 2 > d/mycompany.doc; echo 3 > company_docs/company1.txt; echo 4 > other.txt'; solve='mv company.txt nemcompany.txt; mv d/mycompany.doc d/mynemcompany.doc; mv company_docs nemcompany_docs; mv nemcompany_docs/company1.txt nemcompany_docs/nemcompany1.txt'; check='[ "$(cat nemcompany.txt d/mynemcompany.doc nemcompany_docs/nemcompany1.txt other.txt | tr "\n" " ")" = "1 2 3 4 " ] && [ "$(find . -type f | wc -l)" = 4 ]';;
 nl-9338) setup='printf "a\tb\tc\td\te\t1.10\t5\na\tb\tc\td\te\t1.9\t20\na\tb\tc\td\te\t1.9\t3\n" > file'; solve='sort -t "$(printf "\t")" -k6,6V -k7,7n file'; check='[ "$(echo "$out" | cut -f6,7 | tr "\t\n" ": ")" = "1.9:3 1.9:20 1.10:5 " ]';;
 nl-5963) setup=':'; solve='find --help'; check='echo "$out" | grep -qi "usage: *[a-z/]*find"';;
 nl-8873) setup='mkdir d string; echo "a string here" > a.txt; echo "mystring" > d/b.txt; echo other > c.txt'; solve='printf "a.txt\nd/b.txt\n"'; check='{ yes a.txt b.txt || yes "a string here" mystring; } && no c.txt other';;
 nl-2806) setup='mkdir d; touch -d "5 days ago" old1 d/old2; touch -d "3 days ago" some_file; touch -d "1 day ago" new1 d/new2 d'; solve='printf "old1\nd/old2\nsome_file\n"'; check='yes old1 old2 && no new1 new2';;
 nl-8386) setup='mkdir d; echo "first pattern" > a.c; echo "second pattern" > d/b.c; echo none > e.c; echo "third pattern" > f.txt'; solve='printf "first pattern\nsecond pattern\n"'; check='{ yes a.c b.c || yes first second; } && no third f.txt e.c';;
 nl-7156) setup='mkdir -p posns/s; seq 25000 > posns/p1; seq 12000 > posns/s/p2; seq 3 > posns/p3'; solve='for f in posns/p1 posns/s/p2 posns/p3; do split -l 10000 $f $f.; done'; check='r=$(find . -type f ! -name p1 ! -name p2 ! -name p3 -exec wc -l {} \; | awk "\$1>10000{b=1}{s+=\$1}END{print s+0, b+0}"); [ "$r" = "37003 0" ] || [ "$r" = "37000 0" ]';;
 nl-3087) setup='mkdir d; echo a > a.txt; echo b > d/b.txt'; solve='for f in a.txt d/b.txt; do g=$(md5sum $f | cut -d" " -f1); echo "$g $f" > $f-$g.md5; done'; check='( for f in a.txt d/b.txt; do g=$(sum $f); n=$(find . -name "*$g*.md5" | head -n 1); [ -n "$n" ] && grep -q $g "$n" && grep -q "${f##*/}" "$n" || exit 1; done )';;
 nl-6348) setup=':'; solve='echo 1 2 3 4 5 6 7 8 9 10'; check='[ "$(echo $out)" = "1 2 3 4 5 6 7 8 9 10" ] && [ "$(echo "$out" | wc -l)" = 1 ]';;
 nl-11606) setup='mkdir d; echo "select from dba_2pc_pending" > q.sql; echo "drop dba_2pc_pending" > d/mysql.txt; echo none > r.sql; echo "x dba_2pc_pending" > n.txt'; solve='printf "q.sql\nd/mysql.txt\n"'; check='{ yes q.sql || yes select; } && no n.txt r.sql "x dba"';;
 nl-8801) setup='mkdir -p alpha/beta gamma; touch fileone alpha/filetwo'; solve='printf ".\n./alpha\n./alpha/beta\n./gamma\n"'; check='yes alpha alpha/beta gamma && no fileone filetwo';;
 nl-10763) setup='mkdir -p d x.java; touch A.java d/B.java c.txt'; solve='printf "A.java\nd/B.java\nx.java\n"'; check='same A.java B.java x.java';;
 nl-6494) setup=':'; solve='echo 1'; check='[ "$out" = 1 ]';;
 nl-6097) setup='printf "a\tb\nc\td\n" > file; printf "e\tf\n" > file2; printf "g\th\n" > file3'; solve='cat file file2 file3 | tr "\t" " "'; check='yes "a b" "c d" "e f" "g h" && no "$(printf "\t")"';;
 nl-871) setup='mkdir -p d/e; echo 1 > a; echo 2 > d/e/b'; solve='mkdir newdirpathname; cp -a a d newdirpathname'; check='[ "$(cat newdirpathname/a newdirpathname/d/e/b a d/e/b | tr -d "\n")" = 1212 ]';;
 nl-10203) setup='mkdir d; touch a bb d/c; touch -d "3 days ago" z'; solve='echo a'; check='l=$(echo "$out" | sed "s|/*$||;s|.*[ /]||"); echo "$l" | grep -qx a && ! echo "$l" | grep -Eqx "bb|z"';;
 nl-8869) setup='mkdir -p omit-directory d; touch keep1 d/keep2 omit-directory/hid1'; solve='printf "keep1\nd/keep2\n"'; check='yes keep1 keep2 && no hid1';;
 nl-8437) setup='mkdir d; echo "one string-to-find" > a.txt; echo "two string-to-find" > d/b.txt; echo nothing > c.txt'; solve='printf "a.txt:one string-to-find\nd/b.txt:two string-to-find\n"'; check='yes a.txt b.txt "one string-to-find" "two string-to-find" && no c.txt';;
 nl-2037) setup='mkdir -p test d/test e/tests f; touch d/test/x f/test'; solve='printf "./test\n./d/test\n"'; check='echo "$out" | grep -Eq "d/test/?$" && no e/test f/test && [ "$(echo "$out" | grep -Ec "test/?$")" = 2 ]';;
 nl-5665) setup='printf "a   xyz7\nb xyz1\nc  xyz5\nd xyz3\n" > table'; solve='printf "b xyz1\nd xyz3\nc  xyz5\na   xyz7\n"'; check='[ "$(echo "$out" | cut -c1 | tr -d "\n")" = bdca ]';;
 nl-6098) setup='printf "a\nb\n" > file1; printf "c\nd\n" > file2'; solve='printf "a c\nb d\n"'; check='[ "$out" = "$(printf "a c\nb d")" ]';;
 nl-4512) setup='mkdir alpha_2 old; ln -s old alpha; touch alpha_2/x'; solve='ln -nsf alpha_2 alpha'; check='[ -L alpha ] && [ "$(readlink -f alpha)" = /testbed/alpha_2 ] && [ -z "$(ls -A old)" ]';;
 nl-2862) setup='mkdir d; touch file.ext d/file.ext file.ext2'; solve='printf "file.ext\nfile.ext\n"'; check='no ext2 && [ "$(echo "$out" | grep -c "file\.ext")" = 2 ]';;
 nl-10162) setup='mkdir -p vim/colors/deep vim/syntax; touch vim/vimrc'; solve='printf "vim/colors\nvim/syntax\n"'; check='yes colors syntax && no deep vimrc';;
 nl-11560) setup='mkdir d; touch a.bam d/b.bam c.bam.bai'; solve='printf "a.bam\nd/b.bam\n"'; check='same a.bam || same a.bam b.bam';;
 nl-3097) setup='mkdir -p media/x; touch media/a media/x/b c; chmod 644 media/a media/x/b c; chmod 755 media media/x'; solve='chmod 600 media/a media/x/b'; check='[ "$(stat -c %a media/a media/x/b c media media/x | tr "\n" " ")" = "600 600 644 755 755 " ]';;
 nl-3784) setup='mkdir d; touch all1 d/all2 no3 no4; chmod 777 all1 d/all2; chmod 775 no3; chmod 666 no4'; solve='printf "all1\nd/all2\n"'; check='same all1 || same all1 all2';;
 nl-2120) setup='mkdir -p path/x; touch path/a.log path/x/b.log c.log path/d.txt'; solve='printf "path/a.log\npath/x/b.log\n"'; check='same a.log b.log';;
 nl-6119) setup=':'; solve='yes | head -n 10 | cat -n | awk "NR%4==1"'; check='n=$(echo "$out" | grep -oE "[0-9]+" | tr "\n" " "); { [ "$n" = "1 5 9 " ] || [ "$n" = "4 8 " ]; } && [ "$(echo "$out" | grep -c y)" = "$(echo "$out" | wc -l)" ]';;
 nl-253) setup='mkdir d; echo a > A.java; echo b > d/B.java; echo c > c.txt'; solve='cp A.java A.java.bk; cp d/B.java d/B.java.bk'; check='[ "$(cat A.java.bk d/B.java.bk A.java d/B.java | tr -d "\n")" = abab ] && [ ! -e c.txt.bk ]';;
 nl-7435) setup='mkdir d; touch new1 d/new2; touch -d "12 days ago" old1 d/old2; touch -d "8 days ago" mid'; solve='rm old1 d/old2'; check='[ "$(find . -type f | sort | tr "\n" " ")" = "./d/new2 ./mid ./new1 " ]';;
 nl-12067) setup='mkdir d; head -c 100 /dev/zero > a.undo; head -c 250 /dev/zero > d/b.undo; head -c 50 /dev/zero > c.txt'; solve='echo 350'; check='echo "$out" | tail -n 1 | grep -Eqw "350|100"';;
 nl-5364) setup='mkdir d e; touch search d/search search.txt e/research'; solve='printf "./search\n./d/search\n"'; check='no search.txt research && [ "$(echo "$out" | grep -Ec "search/?$")" = 2 ]';;
 nl-12373) setup='mkdir d; echo "please redeem reward now" > a.txt; echo "redeem reward later" > d/b.txt; echo "redeem the reward" > c.txt'; solve='printf "a.txt\nd/b.txt\n"'; check='{ yes a.txt || yes now; } && no c.txt "the reward"';;
 nl-7349) setup='mkdir -p tmp/s; touch tmp/a.mp3 tmp/b.mp3 tmp/s/c.mp3 tmp/d.txt e.mp3'; solve='rm tmp/a.mp3 tmp/b.mp3'; check='[ "$(find . -type f | sort | tr "\n" " ")" = "./e.mp3 ./tmp/d.txt ./tmp/s/c.mp3 " ]';;
 nl-11159) setup='mkdir d; touch bashrc d/my-bash.sh zsh.txt'; solve='printf "bashrc\nd/my-bash.sh\n"'; check='yes bashrc && no zsh.txt';;
 nl-3924) setup='mkdir d; touch .a.txt.un~ d/.b.un~ c.un e~'; solve='printf ".a.txt.un~\nd/.b.un~\n"'; check='same .a.txt.un~ .b.un~';;
 nl-11129) setup='mkdir d; touch a.mp3 d/b.jpg c.jpg e.txt f.mp3.bak'; solve='printf "a.mp3\nc.jpg\nd/b.jpg\n"'; check='same a.mp3 b.jpg c.jpg || same a.mp3 c.jpg';;
 nl-4378) setup='mkdir d; head -c 100 /dev/zero > file1; head -c 250 /dev/zero > d/file2; head -c 77 /dev/zero > other'; solve='echo 350'; check='echo "$out" | grep -qw 350';;
 nl-2414) setup='mkdir d; touch a1.html d/ab.html b.html a.txt'; solve='printf "a1.html\nd/ab.html\n"'; check='same a1.html ab.html';;
 nl-12162) setup='mkdir d; touch a.o d/b.o c.o e.txt; chmod 664 a.o d/b.o e.txt; chmod 644 c.o'; solve='printf "a.o\nd/b.o\n"'; check='same a.o || same a.o b.o';;
 nl-530) setup='mkdir d; echo "one needle" > a.txt; echo "two needle" > d/b.txt; echo hay > c.txt; echo "three needle" > n.log'; solve='printf "a.txt\nd/b.txt\n"'; check='{ yes a.txt || yes "one needle"; } && no n.log three';;
 nl-7497) setup='mkdir d; touch vmware-1.log d/vmware-a.log vmware.log vmware-2.txt'; solve='rm vmware-1.log d/vmware-a.log'; check='[ "$(find . -type f | sort | tr "\n" " ")" = "./vmware-2.txt ./vmware.log " ]';;
 nl-2121) setup='mkdir -p path/x; echo ok > path/a.log; echo ok > path/x/b.log; echo "string that should not occur" > path/c.log; echo ok > path/d.txt'; solve='printf "path/a.log\npath/x/b.log\n"'; check='same a.log b.log';;
 nl-7174) setup='mkdir d; touch -d "60 days ago" o.png d/p.png q.txt; touch -d "40 days ago" m.png; touch n.png'; solve='rm o.png d/p.png'; check='[ "$(find . -type f | sort | tr "\n" " ")" = "./m.png ./n.png ./q.txt " ]';;
 nl-9552) setup='mkdir d; echo a > a.txt; echo b > d/b.txt; gzip a.txt d/b.txt'; solve='gunzip a.txt.gz d/b.txt.gz'; check='[ "$(cat a.txt d/b.txt | tr -d "\n")" = ab ]';;
 nl-1415) setup='mkdir -p d/e; touch a d/b d/e/c; ln -s d l'; solve='rm a d/b d/e/c'; check='[ -z "$(find . -type f)" ] && [ -d d/e ] && [ -L l ]';;
 nl-7261) setup='mkdir d; touch .DS_Store d/.DS_Store keep d/store.txt'; solve='rm .DS_Store d/.DS_Store'; check='[ "$(find . -type f | sort | tr "\n" " ")" = "./d/store.txt ./keep " ]';;
 nl-6787) setup='mkdir d; seq 3 > one.txt; seq 7 > d/two.txt; seq 5 > six.txt'; solve='printf "3 one.txt\n7 d/two.txt\n5 six.txt\n"'; check='yes one.txt six.txt && echo "$out" | grep -qw 3 && echo "$out" | grep -qw 5';;
 nl-3241) setup='mkdir d e; touch photoA.jpg d/photoA.jpg e/photoAB.jpg e/aphotoA.jpg'; solve='printf "./photoA.jpg\n./d/photoA.jpg\n"'; check='no photoAB aphotoA && [ "$(echo "$out" | grep -c "photoA\.jpg")" = 2 ]';;
 nl-8790) setup='mkdir d; touch -d "9 days ago" a.java d/b.java t.txt; touch -d "2 days ago" c.java'; solve='printf "a.java\nd/b.java\n"'; check='same a.java b.java';;
 nl-104) setup='mkdir -p foo/x; touch foo/x/y bar'; solve='rm -rf foo'; check='[ ! -e foo ] && [ -e bar ]';;
 nl-8526) setup='mkdir d; touch both1 d/both2 own3 grp4; chmod 664 both1 d/both2; chmod 644 own3; chmod 464 grp4; chmod 755 d'; solve='printf "both1\nd/both2\n"'; check='yes both1 && no own3 grp4';;
 nl-7373) setup='mkdir d; touch new1.sh d/newer.sh old.sh new.txt d/renew.sh'; solve='rm new1.sh d/newer.sh'; check='[ "$(find . -type f | sort | tr "\n" " ")" = "./d/renew.sh ./new.txt ./old.sh " ]';;
 nl-10297) setup='mkdir -p kat/s; touch kat/a.c kat/b.cpp kat/s/c.h kat/d.txt e.c'; solve='printf "kat/a.c\nkat/b.cpp\nkat/s/c.h\n"'; check='same a.c b.cpp c.h || same a.c b.cpp';;
 nl-703) setup=':'; solve='printf "59 5a\nY Z\n"'; check='yes 59 Y Z && echo "$out" | grep -qi 5a';;
 nl-11002) setup='mkdir -p cpp a/cpp/x b; touch cpp/one a/cpp/x/two b/three b/cpp'; solve='printf "./cpp/one\n./a/cpp/x/two\n"'; check='yes one two && no three b/cpp';;
 nl-1618) setup='printf "aaaaaaaaaaaa one\naaaaaaaaaaaa two\nbbbbbbbbbbbb three\n" > file'; solve='printf "2 aaaaaaaaaaaa one\n1 bbbbbbbbbbbb three\n"'; check='[ "$(echo "$out" | sed "s/^ *//;s/ *$//" | tr -s " \t" " ")" = "$(printf "2 aaaaaaaaaaaa one\n1 bbbbbbbbbbbb three")" ]';;
 nl-3847) setup='mkdir d; touch a.mp3 d/b.txt c.jpg d/e.mp3.bak'; solve='rm a.mp3 d/b.txt'; check='[ "$(find . -type f | sort | tr "\n" " ")" = "./c.jpg ./d/e.mp3.bak " ]';;
 nl-10722) setup='mkdir d; echo "new StringBuffer()" > A.java; echo "stringbuffer b" > d/B.java; echo "String s" > C.java; echo "a StringBuffer" > n.txt'; solve='printf "A.java\nd/B.java\n"'; check='{ yes A.java || yes "new StringBuffer"; } && no C.java n.txt';;
 nl-8618) setup='mkdir -p Linux/a b; touch Linux/teste.tex Linux/a/teste.tex b/teste.tex Linux/x.tex'; solve='printf "Linux/teste.tex\nLinux/a/teste.tex\n"'; check='yes Linux/teste.tex Linux/a/teste.tex && no b/teste.tex x.tex';;
 nl-12280) setup='mkdir -p d .h; touch a.txt d/b.txt .hid d/.hid2 .h/c.txt'; solve='printf "./a.txt\n./d/b.txt\n"'; check='same a.txt b.txt';;
 nl-5651) setup='mkdir d; touch a.pdf b.pdf d/c.pdf e.txt'; solve='rm a.pdf b.pdf'; check='[ "$(find . -type f | sort | tr "\n" " ")" = "./d/c.pdf ./e.txt " ]';;
 nl-7606) setup='mkdir d; printf "a  \nb\n" > a.txt; printf "c d \n" > d/b.txt'; solve='printf "a\nb\n" > a.txt; printf "c d\n" > d/b.txt'; check='cmp -s a.txt <(printf "a\nb\n") && cmp -s d/b.txt <(printf "c d\n")';;
 nl-6057) setup='mkdir d; echo one > a.foo; echo two > d/b.foo; echo three > c.txt'; solve='printf "one\ntwo\n"'; check='yes one two && no three';;
 nl-8544) setup='mkdir d; printf "Return 1\nrequire x\n" > a.coffee; printf "none\nmore\n" > d/b.coffee; echo reach > c.txt'; solve='printf "Return 1\nmore\n"'; check='yes "Return 1" more && no "require x" reach';;
 nl-2187) setup='mkdir d x.rb; touch a.rb d/b.rb c.py; chmod 644 a.rb d/b.rb c.py; chmod 755 x.rb'; solve='chmod 600 a.rb d/b.rb'; check='[ "$(stat -c %a a.rb d/b.rb c.py x.rb | tr "\n" " ")" = "600 600 644 755 " ]';;
 nl-910) setup='seq 8 | gzip > s_R1_a.fastq.gz; seq 4 | gzip > R1.fastq.gz; seq 20 | gzip > s_R2.fastq.gz'; solve='echo 12'; check='echo "$out" | grep -qw 12 || { echo "$out" | grep -qw 8 && echo "$out" | grep -qw 4; }';;
 nl-793) setup='truncate -s 8M sparse-1; echo end >> sparse-1'; solve='cp --sparse=always sparse-1 sparse-1-copy'; check='cmp -s sparse-1 sparse-1-copy && [ "$(du -k sparse-1-copy | cut -f1)" -lt 1000 ]';;
 nl-3618) setup='mkdir d; touch -d "9 days ago" old1 d/old2; touch -d "5 days ago" mid3; touch new4'; solve='printf "old1\nd/old2\n"'; check='same old1 old2';;
 nl-9538) setup='printf "a \047x\047 b\npath /x/ y\nno xx\n" | gzip > daily_backup.sql.gz'; solve='printf "a \047x\047 b\npath /x/ y\n"'; check='yes "path /x/ y" " b" && no "no xx"';;
 nl-10338) setup='mkdir d; touch a.c d/b.c c.h'; solve='printf "a.c\nd/b.c\n"'; check='same a.c || same a.c b.c';;
 nl-1463) setup='printf "1 a\n2 b\n3 c\n4 d\n" > file'; solve='printf "1 a\n2 c\n3 d\n"'; check='w=$(printf "1 a\n2 c\n3 d"); [ "$(echo "$out" | sed "s/^ *//" | tr -s " \t" " ")" = "$w" ] || [ "$(sed "s/^ *//" file | tr -s " \t" " ")" = "$w" ]';;
 nl-5458) setup='touch other'; solve='mkdir certs'; check='[ -d certs ] && [ -f other ]';;
 nl-7475) setup='mkdir d; touch textfile.txt backup.tar.gz script.php database.sql info.txt junk d/junk2 info.txt2'; solve='rm junk d/junk2 info.txt2'; check='[ "$(find . -type f | sort | tr "\n" " ")" = "./backup.tar.gz ./database.sql ./info.txt ./script.php ./textfile.txt " ]';;
 nl-441) setup='mkdir -p a/b; touch f a/g; chmod 755 a a/b; chmod 644 f a/g'; solve='chmod 700 a a/b'; check='[ "$(stat -c %a a a/b f a/g | tr "\n" " ")" = "700 700 644 644 " ]';;
 nl-9392) setup='printf "abcdefghijklmnopqrstuvwxy" > input.txt'; solve='split -b 10 input.txt /tmp/split-file'; check='[ "$(cat /tmp/split-file*)" = "$(cat input.txt)" ] && [ "$(ls /tmp/split-file* | wc -l)" = 3 ]';;
 nl-6409) setup='printf "a\nb\nc\n" > file'; solve='printf "c\nb\na\n"'; check='[ "$out" = "$(printf "c\nb\na")" ]';;
 nl-6051) setup='mkdir one two; touch one/a1 one/b1 one/c1 two/b1 two/c1 two/d1'; solve='printf "b1\nc1\n"'; check='same b1 c1';;
 nl-5276) setup='touch aa bb cc'; solve='echo aa bb cc'; check='[ "$(echo "$out" | wc -l)" = 1 ] && [ "$(echo $out)" = "aa bb cc" ]';;
 nl-8563) setup='mkdir -p d .svn pdv; echo "one Search For Me" > a.p; echo "two SEARCH FOR ME" > d/b.w; echo "three search for me" > c.i; echo "four search for me" > .svn/x.p; echo "five search for me" > pdv/y.i; echo "six search for me" > n.txt'; solve='printf "a.p\nd/b.w\nc.i\n"'; check='{ yes a.p b.w c.i || yes one two three; } && no four five six x.p y.i n.txt';;
 nl-11518) setup='mkdir d; touch a.txt d/b.txt .h.txt c.md'; solve='printf "a.txt\nd/b.txt\n"'; check='same a.txt || same a.txt b.txt';;
 nl-3373) setup='mkdir d; touch d/f g'; solve='printf ". .\n./g ./g\n./d ./d\n./d/f ./d/f\n"'; check='echo "$out" | grep -Eq "^(.*g)[[:space:]]+\1$" && echo "$out" | grep -Eq "^(.*d/f)[[:space:]]+\1$"';;
 nl-5120) setup='mkdir aa bb; touch f1'; solve='printf "aa\nbb\n"'; check='[ "$(echo $out)" = "aa bb" ]';;
 nl-5073) setup='mkdir d; touch new1 d/new2; touch -d "3 hours ago" old3'; solve='printf "new1\nd/new2\n"'; check='yes new1 new2 && no old3';;
 nl-2509) setup='mkdir -p aa/deep bb; touch f1'; solve='printf "aa\nbb\n"'; check='same aa bb';;
 nl-11008) setup='mkdir d; touch a-foo.txt foo.txt bar.txt foo.md d/xfoo.txt'; solve='rm a-foo.txt foo.txt d/xfoo.txt'; check='[ ! -e a-foo.txt ] && [ ! -e foo.txt ] && [ -e bar.txt ] && [ -e foo.md ]';;
 nl-5390) setup=':'; solve='mkdir abcdefghijklmnopqrstuvwxyz012345'; check='n=$(ls); [ -d "$n" ] && echo "$n" | grep -Eqx "[A-Za-z0-9]{32}"';;
 nl-8789) setup='mkdir d; touch -d "3 days ago" build.xml; touch a.java d/b.java n.txt; touch -d "5 days ago" c.java'; solve='printf "a.java\nd/b.java\n"'; check='same a.java b.java';;
 nl-2741) setup='mkdir d; touch -d "2008-09-29 12:00" on1 d/on2; touch -d "2008-09-30 12:00" c3; touch -d "2008-09-28 12:00" e4'; solve='printf "on1\nd/on2\n"'; check='yes on1 on2 && no c3 e4';;
 nl-5744) setup='mkdir d FILENAMES; touch MyFileName.txt d/filename1 other xfile'; solve='printf "MyFileName.txt\nd/filename1\nFILENAMES\n"'; check='same MyFileName.txt filename1 FILENAMES';;
 nl-11831) setup='mkdir d; touch -d "7 days ago" o.txt d/q.html; touch n.txt p.html r.md'; solve='printf "o.txt\0p.html\0d/q.html\0"'; check='yes o.txt p.html && no n.txt r.md';;
 nl-7612) setup='mkdir -p d/.svn .git; printf "x \r\ny\t\r\n" > a.txt; printf "z  \r\n" > d/b.txt; printf "k \r\n" > .git/c; printf "k \r\n" > d/.svn/e'; solve='printf "x\ny\n" > a.txt; printf "z\n" > d/b.txt'; check='cmp -s a.txt <(printf "x\ny\n") && cmp -s d/b.txt <(printf "z\n") && cmp -s .git/c <(printf "k \r\n") && cmp -s d/.svn/e <(printf "k \r\n")';;
 nl-6072) setup='printf "abc" > file'; solve='echo 61 62 63'; check='[ "$(echo $out)" = "61 62 63" ]';;
 nl-12139) setup='mkdir d; echo "val x = null" > A.scala; echo "null ref" > d/B.scala; echo "val y" > C.scala; echo "a null" > n.txt'; solve='printf "A.scala\nd/B.scala\n"'; check='{ yes A.scala B.scala || yes "val x" "null ref"; } && no C.scala n.txt "a null"';;
 nl-6196) setup=':'; solve='echo 4dc9'; check='[ "$out" = 4dc9 ]';;
 nl-9390) setup='seq 250000 > hugefile.txt'; solve='split -l 100000 -d hugefile.txt part.'; check='[ "$(ls | grep -Ec "^part\.[0-9]+$")" = 3 ] && cat part.* | cmp -s - hugefile.txt && [ "$(wc -l part.* | sort -n | head -n 1 | awk "{print \$1}")" = 50000 ]';;
 nl-2058) setup='mkdir d; echo "x wait_event_interruptible(1)" > a.c; echo "y wait_event_interruptible(2)" > d/b.c; echo none > c.c; echo "z wait_event_interruptible(3)" > n.h'; solve='printf "a.c\nd/b.c\n"'; check='{ yes a.c b.c || yes "(1)" "(2)"; } && no "(3)" n.h c.c';;
 nl-9384) setup='echo header > file.txt; seq 45 >> file.txt'; solve='tail -n +2 file.txt | split -l 20 - split_'; check='[ "$(cat split_*)" = "$(seq 45)" ] && [ "$(ls split_* | wc -l)" = 3 ]';;
 nl-8551) setup='seq 200 | sed "s/.*/r&x/" > active_record.rb'; solve='echo r111x'; check='yes r111x && no r110x r112x';;
 nl-11983) setup='mkdir d; echo "foo one" > a.txt; echo "two foo" > d/b.txt; echo zip > c.txt'; solve='printf "bar one\ntwo bar\n"'; check='yes "bar one" && [ "$(cat a.txt d/b.txt)" = "$(printf "foo one\ntwo foo")" ]';;
 nl-10188) setup='mkdir d; head -c 50000 /dev/zero > s50; head -c 200000 /dev/zero > m200; head -c 300000 /dev/zero > d/m300; head -c 600000 /dev/zero > b600'; solve='printf "m200\nd/m300\n"'; check='yes m200 && no s50 b600';;
 nl-2646) setup='mkdir -p mydir/aa/bb mydir/cc zz; touch mydir/f1'; solve='printf "mydir\nmydir/aa\nmydir/aa/bb\nmydir/cc\n"'; check='yes aa/bb cc && no f1 zz';;
 nl-184) setup='mkdir -p data/filepattern-a2009-d; touch data/filepattern-1-2009.txt data/filepattern-2-2010.txt data/filepattern-a2009-d/in'; solve='tar cf 2009.tar data/filepattern-1-2009.txt data/filepattern-a2009-d'; check='f=$(find . -name 2009.tar | head -n 1); [ -n "$f" ] && t=$(tar tf "$f") && echo "$t" | grep -q 1-2009.txt && echo "$t" | grep -q a2009-d && ! echo "$t" | grep -q 2010';;
 nl-12261) setup='mkdir d; touch a1.au b1.au d/c1.au x.txt'; solve='printf "a1.au\nb1.au\nd/c1.au\n" > names.txt'; check='grep -q a1.au names.txt && grep -q b1.au names.txt && ! grep -q x.txt names.txt';;
 nl-12396) setup='mkdir d; touch Test d/TEST test.txt other'; solve='printf "./Test\n./d/TEST\n"'; check='echo "$out" | grep -Eq "(^|[/ ])Test$" && no test.txt other';;
 nl-11964) setup='mkdir -p temp/s; touch temp/a temp/b temp/s/c keep'; solve='rm temp/a temp/b'; check='[ "$(find . -type f | sort | tr "\n" " ")" = "./keep ./temp/s/c " ]';;
 nl-10025) setup='mkdir d; touch a.bam d/b.bam c.txt a.bam.bai'; solve='rm a.bam d/b.bam'; check='[ ! -e a.bam ] && [ -e c.txt ] && [ -e a.bam.bai ]';;
 nl-4480) setup='mkdir d; echo x > a.def; echo y > d/b.def; echo z > c.txt'; solve='touch a.def.out d/b.def.out'; check='[ -f a.def.out ] && [ -f d/b.def.out ] && [ ! -s a.def.out ] && [ ! -s d/b.def.out ] && [ "$(cat a.def d/b.def | tr -d "\n")" = xy ] && [ "$(find . -name "*.out" | wc -l)" = 2 ]';;
 nl-8574) setup='mkdir d; echo "use strict;" > a.pl; echo "use strict; # two" > d/b.pl; echo " use strict" > c.pl; echo "use strict" > n.txt'; solve='printf "a.pl:use strict;\nd/b.pl:use strict; # two\n"'; check='{ yes a.pl b.pl || [ "$(echo "$out" | grep -c "^use strict")" = 2 ]; } && no c.pl n.txt';;
 nl-705) setup=':'; solve='echo 616263'; check='[ "$(echo "$out" | tr -d " \n")" = 616263 ]';;
 nl-11777) setup='mkdir d; touch aa d/bb'; solve='printf "aa\nd/bb\n" > some_file'; check='grep -q aa some_file && grep -q d/bb some_file';;
 nl-3418) setup='mkdir -p src/emacs/x src/vi; touch src/emacs/in1 src/vi/v1 top1'; solve='printf "src\nsrc/vi\nsrc/vi/v1\ntop1\n"'; check='yes v1 top1 && no in1 emacs/x';;
 nl-450) setup='mkdir -p d/e; touch f d/g; chmod 755 d d/e; chmod 644 f d/g'; solve='chmod 750 d d/e'; check='[ "$(stat -c %a d d/e f d/g | tr "\n" " ")" = "750 750 644 644 " ]';;
 nl-10604) setup='mkdir d; touch a1.NEF d/b2.NEF c3.jpg'; solve='printf "a1\nb2\n"'; check='yes a1 && no .NEF c3';;
 nl-4967) setup='touch aa bb cc'; solve='echo "aa;bb;cc"'; check='[ "$(echo "$out" | tr -d " " | sed "s/;$//")" = "aa;bb;cc" ]';;
 nl-5183) setup='mkdir d1 d2 d3 d4 d5 d6 d7; for i in 1 2 3 4 5 6 7; do touch d$i/something; done; touch something.txt'; solve='printf "d1/something\nd2/something\nd3/something\nd4/something\nd5/something\n"'; check='no something.txt && [ "$(echo "$out" | grep -c "/something$")" = 5 ]';;
 nl-1582) setup='printf "a\nb\nc\n" > inputfile'; solve='echo a b c'; check='[ "$(echo $out)" = "a b c" ] && [ "$(echo "$out" | wc -l)" = 1 ]';;
 nl-9326) setup='printf "b,1\na,2\nb,1\na,3\n" > a.csv'; solve='printf "a,2\nb,1\n"'; check='[ "$(echo $out)" = "a,2 b,1" ] || [ "$(echo $out)" = "a,2 a,3 b,1" ]';;
 nl-10367) setup='mkdir d; touch aa d/bb PERSONAL'; solve='printf "aa\nd/bb\n"'; check='yes aa && no PERSONAL';;
 nl-1107) setup='mkdir -p dir/s; echo 1 > dir/a.jpg; echo 2 > dir/s/b.jpg; echo 3 > dir/c.txt'; solve='ln -s dir/a.jpg a.jpg; ln -s dir/s/b.jpg b.jpg'; check='[ -L a.jpg ] && [ -L b.jpg ] && [ "$(cat a.jpg b.jpg | tr -d "\n")" = 12 ] && [ ! -e c.txt ]';;
 nl-6264) setup=':'; solve='seq -w 1 10'; check='[ "$(echo $out)" = "01 02 03 04 05 06 07 08 09 10" ] || [ "$(echo $out)" = "001 002 003 004 005 006 007 008 009 010" ]';;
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
