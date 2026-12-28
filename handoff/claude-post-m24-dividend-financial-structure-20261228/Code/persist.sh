#!/bin/bash
# commit one case and push to work/claude-handoff (caller holds the lock).  OUT and REPO come from the environment.
set -uo pipefail
t=$1; rel=${OUT#$REPO/}
for p in "$rel/Raw/$t" "$rel/Logs/cases" "$rel/Logs/failed_attempts" "$rel/Raw_failed_attempts"; do
  [ -e "$REPO/$p" ] && git -C "$REPO" add "$p" 2>&1; done
git -C "$REPO" commit -q -F - <<M
配当形成・金融制約の構造改善：ケース $t の生出力

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01PNB3X71ZjSRBbbqJ4TQxfS
M
for i in 1 2 3; do git -C "$REPO" push -q origin HEAD:work/claude-handoff && { echo "pushed $t"; exit 0; }
  git -C "$REPO" fetch -q origin work/claude-handoff && git -C "$REPO" rebase -q origin/work/claude-handoff; sleep 5; done
echo "PUSH_FAILED $t"
