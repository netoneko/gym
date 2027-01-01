#!/bin/sh
# box.sh OUT STATE COMMAND.., OUT is /w and STATE /state inside; STATE can be written only if SAVE is set: a LOCA task, its tools and everything that the model runs: no network, no home, nothing to write but OUT and /tmp. LOCA: where LOCA-bench and its environments are.
O=$1; T=$2; shift 2; [ -n "$SAVE" ] && B=--bind || B=--ro-bind; mkdir -p "$O/logs"; : > "$O/logs/excel-mcp.log"; H=$(cd "$(dirname "$0")" && pwd)
exec bwrap --unshare-all --die-with-parent --clearenv --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 --symlink usr/sbin /sbin \
  --ro-bind /etc/alternatives /etc/alternatives --ro-bind /etc/ld.so.cache /etc/ld.so.cache --ro-bind /etc/mime.types /etc/mime.types --proc /proc --dev /dev --tmpfs /tmp --dir /tmp/home \
  --ro-bind "$LOCA/up" "$LOCA/up" --ro-bind "$LOCA/venv" "$LOCA/venv" --ro-bind "$LOCA/npm" "$LOCA/npm" --ro-bind "$LOCA/v-pdf-tools-mcp" "$LOCA/v-pdf-tools-mcp" --ro-bind "$LOCA/v-cli-mcp-server" "$LOCA/v-cli-mcp-server" --ro-bind "$H" "$H" --bind "$O" /w $B "$T" /state --bind "$O/logs/excel-mcp.log" "$LOCA/venv/lib/python3.12/excel-mcp.log" \
  --setenv LOCA "$LOCA" --setenv HOME /tmp/home --setenv PATH "$H/shims:$LOCA/venv/bin:/usr/local/bin:/usr/bin:/bin" --setenv PYTHONDONTWRITEBYTECODE 1 --setenv PYTHONHASHSEED 0 --setenv TZ UTC --setenv LANG C.UTF-8 --setenv FASTMCP_CHECK_FOR_UPDATES off --setenv LOCA_QUIET 1 \
  --chdir "$LOCA/up" "$@"
