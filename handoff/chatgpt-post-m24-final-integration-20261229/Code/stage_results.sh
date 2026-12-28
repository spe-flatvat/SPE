#!/bin/bash
set -euo pipefail
runtime=$1
output=$2
mkdir -p "$output/Raw" "$output/Logs/cases"
for run in "$runtime"/runs/X_FINAL*; do
    [[ -f "$run/Iterations.csv" && -f "$run/Kernel_ON_Annual.csv" ]] || continue
    case_id=${run##*/X_}
    destination="$output/Raw/$case_id"
    mkdir -p "$destination"
    cp -n "$run"/*.csv "$destination/"
    for log in "$runtime/logs/driver_$case_id.log" "$runtime/logs/X_$case_id.log"; do
        if [[ -f "$log" ]]; then cp "$log" "$output/Logs/cases/"; fi
    done
done
