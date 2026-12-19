#!/usr/bin/env python3
"""依頼書(request)ディレクトリと納品物ディレクトリの静的対応表。固定コミットの tree だけを読む。"""
import csv, subprocess, sys, re
GIT = "/usr/bin/git"
REPO = sys.argv[1]; OUT = sys.argv[2]
REQ = "f72b5eb30000aa61bf8fc645a034079d96ae8a6f"      # work/chatgpt-handoff（依頼書側）
CLA = "548623a1661add542f991f569b8e2e7f4aa84a49"      # work/claude-handoff（Claude納品側）
COL = "2fa183fc90e6a398730f4e8ac26f361e57ff3f10"      # work/colab-handoff
def names(c):
    p = subprocess.run([GIT, "ls-tree", "--name-only", c, "handoff/"], cwd=REPO, capture_output=True, text=True)
    return {x.split("/", 1)[1] for x in p.stdout.split("\n") if x}
R, C, B = names(REQ), names(CLA), names(COL)
rows = []
for d in sorted(R):
    if "request" not in d or "rp024" not in d:
        continue
    dd = d.replace("-request", "")
    cands = [dd, "claude-" + dd]
    where = [n + ":" + x for n, s in (("work/chatgpt-handoff", R), ("work/claude-handoff", C), ("work/colab-handoff", B)) for x in cands if x in s]
    m = re.search(r"b(\d+)(?:-(\d+))?", d)
    rows.append(dict(request_dir=d, expected_deliverable=dd, deliverable_found_in="|".join(where) or "(未確認)",
                     series=("B" + m.group(1) + ("-" + m.group(2) if m.group(2) else "")) if m else "B系列外/RP-024前段",
                     status="納品原本あり（固定参照可）" if where else "納品原本を未取得（未確認・完了とみなさない）"))
with open(OUT, "x", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
print(len(rows), sum(r["deliverable_found_in"] != "(未確認)" for r in rows))
for r in rows:
    if r["deliverable_found_in"] == "(未確認)": print("UNCONFIRMED", r["request_dir"])
