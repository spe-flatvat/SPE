#!/bin/bash
set -euo pipefail
root=$(realpath "$1")
sources=$(realpath "$2")
export SPE_INVESTMENT_SNA="$sources/SNA_Investment.csv"
export SPE_PERSONAL_TAX="$4" SPE_INVESTMENT_PRICE="${6-SNA_TREND}" SPE_TRANSMISSION_CF=
exec bash "$root/Run.sh" "$3" COMMON "$5"
