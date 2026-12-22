#!/bin/bash
set -euo pipefail
root=$(realpath "$1")
prices=$(realpath "$2")
work=$(realpath "$3")
logs=$(realpath "$4")
launch() {
    local scope=$1 policy=$2 tax=$3 label=$4
    SPE_CAPITAL_SCOPE="$scope" bash "$work/Code/Run.sh" "$root" "$prices" "$policy" "$tax" "$label" ON ON R0 >"$logs/$label.log" 2>&1
}
for scope in ON1 ON2; do
    jobs=()
    for spec in 'SQ COMMON SQ' 'F COMMON F' 'N3 COMMON N3' 'N3 BOTH N3_BOTH'; do
        read -r policy tax tag <<< "$spec"
        launch "$scope" "$policy" "$tax" "CAP_${scope}_${tag}_ANCHOR" &
        jobs+=("$!")
    done
    status=0
    for job in "${jobs[@]}"; do wait "$job" || status=1; done
    if (( status )); then printf 'Failed scope %s\n' "$scope" >&2; fi
done
launch "" SQ COMMON CAP_OFF_REPEAT &
off=$!
launch ON1 SQ COMMON CAP_ON1_REPEAT &
on=$!
wait "$off"
wait "$on"
launch ON1 N3 BOTH CAP_ON1_N3_BOTH_REPEAT
