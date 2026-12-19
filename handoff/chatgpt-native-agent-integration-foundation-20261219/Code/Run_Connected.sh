#!/bin/sh
# Run scoped native OFF, then observe its successful output at the solver boundary.
set -eu
D=$(cd "$(dirname "$0")" && pwd)
MODE=$1
REPO=$(realpath "$2")
M213=$(realpath "$3")
MAIN=$(realpath "$4")
BASE=$(realpath "$5")
AGENT=$(realpath "$6")
W=$(realpath "$7")
O=$(realpath "$8")
shift 8
test "$MODE" = OFF || test "$MODE" = OBSERVE
P=2d168a8bc17e6879d3fa1614e0159568514729c6
test "$(git -C "$MAIN" rev-parse HEAD)" = "$P"
git -C "$MAIN" diff --quiet HEAD -- engine/rp024
mkdir -p "$W/trees"
if [ ! -d "$W/cache" ]; then
    python3 -B "$MAIN/engine/rp024/storage/Code/Retrieve_Fixed.py" "$REPO" --materialize "$W/cache"
fi
for pin in 6ffd83bb2ce4944ea59690b63e93aca1f6826c40 235d6e78e4c57d5335a26d8abe0da9429b3462a8; do
    if [ ! -e "$W/trees/$pin.ready" ]; then
        mkdir "$W/trees/$pin"
        git -C "$REPO" archive "$pin" | tar -x -C "$W/trees/$pin"
        touch "$W/trees/$pin.ready"
    fi
done
PIN=f27714111eef85defac5b4d70aa8950ed2642849
PTH=handoff/rp024-b12-11-investment-self-induction-20261219
FIX="$W/cache/$PIN/$PTH"
git -C "$REPO" cat-file blob "$PIN:$PTH/Manifest.csv" > "$FIX/Manifest.csv"
for path in "$W/cache/"*; do
    if [ -d "$path" ]; then
        git -C "$REPO" cat-file -e "$(basename "$path")^{commit}"
        touch "$path.commit"
    fi
done
# Fixed-Git transfer is scoped to the pinned runner. No official Git ref is changed.
SHIM_REPO="$REPO" SHIM_LOG="$W/shim.log" PATH="$M213/Code/shim:$PATH" SELECT_RISKS=BACKGROUND \
python3 -B "$M213/Code/Run_Selected.py" OFF "$MAIN/engine/rp024" -- \
    --engine "$MAIN/engine/rp024/b11-4-engine" --cache "$W/cache" --trees "$W/trees" \
    --fixed "$FIX" --work "$W/native" --route C_NEGATIVE_M05
N="$W/native/native/B113_reallocation__C_NEGATIVE_M05"
python3 -B "$D/Connect.py" --mode "$MODE" --agent "$AGENT" --fixed "$BASE" \
    --annual "$N/Annual_BASE.csv" --fiscal "$N/Fiscal_BASE.csv" --out "$O" "$@"
