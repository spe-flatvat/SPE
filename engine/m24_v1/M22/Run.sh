#!/bin/bash
set -euo pipefail
package=$(cd "$(dirname "$0")" && pwd)
root=$(realpath "$1")
export SPE_COMMON_FINANCIAL_MARKET=ON
exec bash "$package/Household_Run.sh" "$root" ON "${2:-$package/Representative.txt}"
