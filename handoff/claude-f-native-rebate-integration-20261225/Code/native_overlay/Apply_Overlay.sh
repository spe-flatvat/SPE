#!/bin/bash
# usage: Apply_Overlay.sh STAGE_DIR  (a COPY of a stage that already carries the cumulative overlays up to 0e3b4ec4 (CR, M23 tax path, M23 local grant))
set -euo pipefail
stage=$(realpath "$1"); here=$(cd "$(dirname "$0")" && pwd)
(cd "$stage" && sha256sum -c "$here/Original_SHA256.txt")
(cd "$stage" && patch -p1 < "$here/Overlay.patch")
cp "$here/NativeRebate.py" "$stage/NativeRebate.py"
(cd "$stage" && sha256sum -c "$here/Overlay_SHA256.txt")
