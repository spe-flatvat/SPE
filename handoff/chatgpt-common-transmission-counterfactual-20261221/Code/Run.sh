#!/bin/bash
set -euo pipefail
root=$(realpath "$1")
ref=$(realpath "$2")
mode=$3
out=$4
export SPE_TRANSMISSION_REFERENCE="$ref" SPE_PERSONAL_TAX=BOTH SPE_TRANSMISSION_CF="$mode"
exec bash "$root/Run.sh" N3 COMMON "$out"
