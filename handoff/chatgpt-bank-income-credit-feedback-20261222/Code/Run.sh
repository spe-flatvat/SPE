#!/bin/bash
set -euo pipefail
root=$(realpath "$1")
export SPE_INVESTMENT_SNA="$(realpath "$2")/SNA_Investment.csv"
export SPE_PERSONAL_TAX="$4" SPE_INVESTMENT_PRICE=SNA_TREND SPE_TRANSMISSION_CF=
export SPE_GOV_FUNDS=ON SPE_OPENING_AUDIT=ON SPE_ANCHOR_FORMATION="$6"
export SPE_GOV_CAPITAL= SPE_UNDERWRITING_AUDIT=ON SPE_FIN_REPRODUCTION="${7-ON}"
export SPE_BANK_INCOME="${8-}"
exec bash "$root/Run.sh" "$3" COMMON "$5"
