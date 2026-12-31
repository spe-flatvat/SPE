#!/usr/bin/env bash
set -euo pipefail
code=$(cd "$(dirname "$0")" && pwd)
stage=$(realpath "$1")
patch --batch --forward --fuzz=0 -d "$stage" -p1 < "$code/Integrated.patch"
patch --batch --forward --fuzz=0 -d "$stage" -p1 < "$code/InvestmentResponse.diff"
install -m 644 "$code/BaseAccount.py" "$stage/BaseAccount.py"
patch --batch --forward --fuzz=0 -d "$stage" -p1 < "$code/InitialAccount.patch"
