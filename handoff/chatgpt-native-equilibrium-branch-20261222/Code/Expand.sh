#!/bin/bash
set -euo pipefail
cases=$1
id=$2
base=$3
# Clone a tested condition into a full path and its exact repeat.
awk -F, -v id="$id" -v base="$base" 'BEGIN {OFS=","} $1==base {$1=id "_FULL";$8=2055; print; $1=id "_FULL_REPEAT"; print}' "$cases"
