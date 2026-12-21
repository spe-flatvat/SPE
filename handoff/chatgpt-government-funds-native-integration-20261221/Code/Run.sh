#!/bin/bash
set -euo pipefail
root=$(realpath "$1")
investment_sources=$(realpath "$2")
export SPE_INVESTMENT_SNA="$investment_sources/SNA_Investment.csv"
export SPE_PERSONAL_TAX="$4" SPE_INVESTMENT_PRICE=SNA_TREND SPE_TRANSMISSION_CF=
export SPE_GOV_FUNDS="${6-ON}"
exec bash "$root/Run.sh" "$3" COMMON "$5"
