#!/bin/bash
# Run from a fresh workspace next to the fixed Git repository.
set -euo pipefail
delivery=$(realpath "$1")
repo=$(realpath ../fiscal-source.git)
while IFS=, read -r role ref path; do
    if [[ "$role" == m21_main ]]; then
        git -C "$repo" worktree add --detach "$PWD/main" "$ref"
    else
        git -C "$repo" archive "$ref" "$path" | tar -x
    fi
done < <(tail -n +2 "$delivery/Data/Fixed_Deliveries.csv")
python3 -B "$delivery/Code/VerifySources.py" handoff/*
mkdir -p runtime/trees
python3 -B main/engine/rp024/storage/Code/Retrieve_Fixed.py "$repo" --materialize runtime/cache
for directory in runtime/cache/*/; do
    pin=$(basename "$directory")
    git -C "$repo" cat-file -e "$pin^{commit}"
    touch "runtime/cache/$pin.commit"
done
for pin in 6ffd83bb2ce4944ea59690b63e93aca1f6826c40 235d6e78e4c57d5335a26d8abe0da9429b3462a8; do
    mkdir "runtime/trees/$pin"
    git -C "$repo" archive "$pin" | tar -x -C "runtime/trees/$pin"
    touch "runtime/trees/$pin.ready"
done
pin=f27714111eef85defac5b4d70aa8950ed2642849
path=handoff/rp024-b12-11-investment-self-induction-20261219/Manifest.csv
git -C "$repo" cat-file blob "$pin:$path" > "runtime/cache/$pin/$path"
