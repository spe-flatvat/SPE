#!/bin/bash
# usage: Apply_Overlay.sh STAGE_DIR  (a COPY of stages/bank_cb of the M22 stage or of the cumulative stage of e6e0b359; tax_policy.py is untouched by that cumulative overlay)
set -euo pipefail
stage=$(realpath "$1"); here=$(cd "$(dirname "$0")" && pwd)
(cd "$stage" && sha256sum -c "$here/Original_SHA256.txt")
(cd "$stage" && patch -p1 < "$here/Overlay.patch")
(cd "$stage" && sha256sum -c "$here/Overlay_SHA256.txt")
