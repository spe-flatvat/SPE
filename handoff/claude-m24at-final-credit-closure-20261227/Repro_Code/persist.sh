#!/bin/bash
# Commit and push one finished case (raw CSVs, driver log). usage: persist.sh DELIVERY_DIR TAG
set -uo pipefail
cd "$1"; t=$2
git add "Raw/$t" "Logs/cases/$t.done" "Logs/cases/$t.log" 2>/dev/null || git add "Logs/cases/$t.done"
git commit -q -m "SPE M24at：ケース $t の生出力を保全

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01PNB3X71ZjSRBbbqJ4TQxfS" || exit 1
for i in 1 2 3; do timeout 600 git push -q origin HEAD:work/claude-handoff >/dev/null 2>&1 && { echo "persisted $t $(git rev-parse --short HEAD)"; exit 0; }; sleep 20; done
echo "PUSH_FAILED $t"
