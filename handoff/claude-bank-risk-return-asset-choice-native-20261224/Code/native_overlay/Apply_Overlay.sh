#!/bin/bash
# usage: Apply_Overlay.sh STAGE_DIR   (STAGE_DIR = a COPY of the fixed M22 stages/bank_cb; the fixed original is never modified)
set -euo pipefail
stage=$(realpath "$1"); here=$(cd "$(dirname "$0")" && pwd)
(cd "$stage" && sha256sum -c "$here/Original_SHA256.txt")
(cd "$stage" && patch -p1 < "$here/Overlay.patch")
cp "$here/expbank.py" "$stage/expbank.py"
(cd "$stage" && sha256sum -c "$here/Overlay_SHA256.txt")
