#!/usr/bin/env python3
"""control_references.py <git clone> <out.csv>: where the fixed originals of the control runs are (nothing is copied).
Borrowing / repayment controls, the i064 reproduction before and after the fix, and the 0.04 control."""
import csv
import io
import subprocess
import sys

csv.field_size_limit(10**9)
REPO, OUT = sys.argv[1], sys.argv[2]
M26I = '3469a97acf583c2ba9d966d6523f0da6bd3db4f6'
M26H = '2b9646e3802bc218656d787e7549b1f4afa026b9'
DI = 'handoff/claude-m26i-expansion-investment-20270102'
DH = 'handoff/claude-m26h-price-demand-calibration-20270102'
BORROW = ('AF_DF_M05_F AF_DF_M05_SQ MWG_DF_M05_SQ REPL_DF_M05_F REPL_DF_M05_SQ SYMALL_DF_M05_F U100_DF_M05_F '
          'U100_DF_M05_SQ U100_DF_ZERO_N3 U50_DF_M05_F U50_DF_M05_SQ U50_DF_ZERO_N3').split()
USE = dict({r: '借入・返済が発生する対照（候補ではない）' for r in BORROW}, WVT_DF_M05_SQ='i064：修正後の再現（P＋消費税+1pt）',
           CKVT_DF_M05_SQ='i064：元のFAIL原本', K04_DF_M05_SQ='対照：価格調整速度0.04', K04_DF_M05_F='対照：価格調整速度0.04',
           K04_DF_ZERO_N3='対照：価格調整速度0.04')
rows, seen = [], set()
for commit, base in ((M26I, DI), (M26H, DH)):
    text = subprocess.run(['git', '-C', REPO, 'show', '%s:%s/Raw_Index.csv' % (commit, base)], check=True,
                          capture_output=True).stdout.decode('utf-8-sig')
    index = list(csv.DictReader(io.StringIO(text)))
    for run in sorted({r['run'] for r in index} & set(USE) - seen):
        seen.add(run)
        for r in index:
            if r['run'] != run:
                continue
            path = r['ref_path'] or (r['stored_path'] if r['stored_path'].startswith('handoff/') else base + '/' + r['stored_path'])
            rows.append(dict(run=run, use=USE[run], file=r['file'], bytes=r['size'], sha256=r['sha256'],
                             commit=r['ref_commit'] or commit, path=path, index='%s:%s/Raw_Index.csv' % (commit, base)))
with open(OUT, 'w', newline='', encoding='utf-8') as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
print('runs', len(seen), 'files', len(rows), 'not found', sorted(set(USE) - seen))

# the original i064 failure left a log, not annual CSVs: list that log
import hashlib
path = DH + '/results/logs/failed/CKVT_DF_M05_SQ_Execution.log'
raw = subprocess.run(['git', '-C', REPO, 'show', '%s:%s' % (M26H, path)], check=True, capture_output=True).stdout
with open(OUT, 'a', newline='', encoding='utf-8') as h:
    csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n').writerow(dict(
        run='CKVT_DF_M05_SQ', use='i064：元のFAILログ（年次CSVなし）', file=path.split('/')[-1], bytes=len(raw),
        sha256=hashlib.sha256(raw).hexdigest(), commit=M26H, path=path, index='%s:%s' % (M26H, DH)))
print('added CKVT failure log', len(raw))
