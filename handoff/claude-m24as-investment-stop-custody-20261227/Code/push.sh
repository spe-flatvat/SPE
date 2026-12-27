#!/bin/bash
# Copy every verified run (all files match Raw_Run_Hashes.csv) not yet committed into the sparse clone, commit and push.
set -euo pipefail
W=/dev/shm/as; R=$W/repo; N=handoff/claude-m24as-investment-stop-custody-20261227
new=$(python3 -I -B - <<'PY'
import json
from pathlib import Path
W = Path('/dev/shm/as'); dest = W/'repo/handoff/claude-m24as-investment-stop-custody-20261227/Raw'
for p in sorted((W/'verify').glob('*.json')):
    v = json.loads(p.read_text())
    if v['match'] == v['reference'] == v['regenerated'] and not v['differ'] and not v['extra'] and not (dest/v['tag']).exists():
        print(v['tag'])
PY
)
[ -z "$new" ] && { echo "nothing new"; exit 0; }
n=0; for t in $new; do mkdir -p $R/$N/Raw/$t; cp $W/raw/$t/*.csv $R/$N/Raw/$t/; n=$((n+1)); done
cd $R
/usr/bin/git add $N/Raw
/usr/bin/git commit -q -m "SPE M24as：再生成した生出力を格納（${n}ケース、固定版の生出力ハッシュと一致）

原本の回収ではなく固定版からの再生成。

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01PNB3X71ZjSRBbbqJ4TQxfS"
timeout 500 /usr/bin/git push -q origin work/claude-handoff 2>&1 | grep -v 'moved\|github.com/spe' || true
echo "pushed $n cases $(/usr/bin/git rev-parse HEAD) repo=$(du -sh .git | cut -f1)"
