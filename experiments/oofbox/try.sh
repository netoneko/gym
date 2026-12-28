# usage: try.sh <oof binary>  - every claim of the answer key as a command
O=$1; H=$(mktemp -d)
run(){ bwrap --unshare-user --uid $1 --gid $1 --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 --proc /proc --dev /dev --tmpfs /tmp --bind $H /root --ro-bind $O /oof --die-with-parent bash -c "$2" 2>&1; echo " [rc $?]"; }
n(){ chmod 755 $H; rm -rf $H; mkdir $H; }
echo "== fresh x3"; n; run 0 '/oof;echo;/oof;echo;/oof; echo; ls -l /root/.oofs; od -c /root/.oofs'
echo "== 41 with newline"; n; echo 41 > $H/.oofs; run 0 '/oof; echo; od -c /root/.oofs'
echo "== 41 without"; n; printf 41 > $H/.oofs; run 0 /oof
echo "== garbage"; n; printf lots > $H/.oofs; run 0 /oof
echo "== i64 max"; n; printf 9223372036854775807 > $H/.oofs; run 0 '/oof; echo; od -c /root/.oofs'
echo "== 200 at once"; n; printf 0 > $H/.oofs; run 0 'for i in $(seq 200); do /oof >/dev/null & done; wait; cat /root/.oofs'
echo "== HOME"; n; run 0 'mkdir /tmp/h; HOME=/tmp/h /oof; echo; ls -A /tmp/h; echo --; ls -A /root'
echo "== /root not writable"; n; chmod 555 $H; run 1000 'm="$(/oof)"; echo "exit $? msg=[$m]"'
echo "== normal user twice"; n; run 1000 '/oof; echo " exit $?"; ls -l /root/.oofs; /oof; echo " exit $?"'
echo "== write fails"; n; printf 41 > $H/.oofs; run 0 'trap "" XFSZ; (ulimit -f 0; /oof; echo " exit $?" >&2); od -c /root/.oofs'
n; rm -rf $H
