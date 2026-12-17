#!/bin/sh
# Environment shim: raw.githubusercontent.com is blocked here; serve the same commit:path bytes from a local full clone.
for a; do url=$a; done
case "$url" in
 https://raw.githubusercontent.com/spe-flatvat/SPE/*) cp=${url#https://raw.githubusercontent.com/spe-flatvat/SPE/}; c=${cp%%/*}; p=${cp#*/}
   exec /usr/bin/git -C /home/claude/b10/repo show "$c:$p";;
 *) exec /usr/bin/curl "$@";;
esac
