#!/bin/sh
# syntax-replay.sh [EARLIER-meow.py]: test_syntax.py in a throwaway sandbox without network.
D=$(cd "$(dirname "$0")" && pwd)
exec bwrap --ro-bind /usr /usr --ro-bind /etc /etc --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 --proc /proc --dev /dev \
    --tmpfs /tmp --dir /testbed --dir /home/t --setenv HOME /home/t --setenv LANG C.UTF-8 --ro-bind "$D" /meow ${1:+--ro-bind "$1" /old.py --setenv OLD /old.py} \
    --unshare-all --die-with-parent --chdir /testbed python3 -W ignore /meow/test_syntax.py
