export LC_ALL=C
sum() { md5sum "$1" | cut -d' ' -f1; }
# the names the output lists are exactly these: last word of each line, last part of its path
same() { [ "$(echo "$out" | sed 's|/*$||; s|.*[ /]||' | sort -u)" = "$(printf '%s\n' "$@" | sort -u)" ]; }
yes() { for w in "$@"; do echo "$out" | grep -qF -- "$w" || return 1; done; }
no() { for w in "$@"; do ! echo "$out" | grep -qF -- "$w" || return 1; done; }
# the output names these once each, in this order or in the reverse one
order() {
 re=$(printf '%s|' "$@" | sed 's/|$//; s/\./\\./g'); got=$(echo "$out" | grep -oE "$re")
 [ "$got" = "$(printf '%s\n' "$@")" ] || [ "$got" = "$(printf '%s\n' "$@" | tac)" ]
}
# a file other than the named ones has this text
anyfile() {
 want=$1; shift; skip=" $* "
 while IFS= read -r f; do case "$skip" in *" ${f##*/} "*) ;; *) [ "$(cat "$f")" != "$want" ] || return 0;; esac; done < <(find . -type f)
 return 1
}