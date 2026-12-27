#!/bin/bash
# commit one finished case and push to work/claude-handoff (caller holds the lock).  OUT and REPO come from the environment.
set -uo pipefail
t=$1; rel=${OUT#$REPO/}
git -C "$REPO" add "$rel/Raw/$t" "$rel/Logs/cases/$t.done" "$rel/Logs/cases/$t.log" "$rel/Config" "$rel/Code" 2>&1
git -C "$REPO" commit -q -F - <<M
post-M24調査：診断ケース $t の生出力

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01PNB3X71ZjSRBbbqJ4TQxfS
M
for i in 1 2 3; do git -C "$REPO" push -q origin HEAD:work/claude-handoff && { echo "pushed $t"; exit 0; }
  git -C "$REPO" fetch -q origin work/claude-handoff && git -C "$REPO" rebase -q origin/work/claude-handoff; sleep 5; done
echo "PUSH_FAILED $t"
