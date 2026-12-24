#!/bin/bash
# usage: Apply_Overlay.sh STAGE_DIR  (a COPY of the stage that already carries e6e0b359 cumulative overlay + the previous M23 tax_policy overlay (54ac96cf))
set -euo pipefail
stage=$(realpath "$1"); here=$(cd "$(dirname "$0")" && pwd)
(cd "$stage" && sha256sum -c "$here/Original_SHA256.txt")
(cd "$stage" && patch -p1 < "$here/Overlay.patch")
(cd "$stage" && sha256sum -c "$here/Overlay_SHA256.txt")
