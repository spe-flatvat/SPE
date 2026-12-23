#!/bin/bash
set -euo pipefail
runner=$1
root=$2
d=$(cd "$(dirname "$0")" && pwd)
SPE_ROW_CAPACITY=ON bash "$runner" "$root" < "$d/Cases.txt"
