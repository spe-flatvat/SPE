#!/bin/bash
# usage: Apply_Overlay.sh STAGE_DIR  (a COPY of a stage carrying the cumulative overlays up to d26200dc (F rebate integration))
set -euo pipefail
stage=$(realpath "$1"); here=$(cd "$(dirname "$0")" && pwd)
(cd "$stage" && sha256sum -c "$here/Original_SHA256.txt")
(cd "$stage" && patch -p1 < "$here/Overlay.patch")
(cd "$stage" && sha256sum -c "$here/Overlay_SHA256.txt")
