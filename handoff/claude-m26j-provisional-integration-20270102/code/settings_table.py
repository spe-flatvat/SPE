#!/usr/bin/env python3
"""settings_table.py <stage dir> <R job line file> <jobs_p.txt> <out.csv>: every research switch read by the integrated
code, its value in R and P, and the Owner ruling that governs it.  The switch list is taken from the code itself."""
import csv
import re
import sys
from pathlib import Path

stage, rfile, pfile, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]


def env(path, tag):
    for line in open(path):
        t = line.split()
        if t and t[0] == tag:
            return dict(x.split('=', 1) for x in t[2:])
    raise KeyError(tag)


R, P = env(rfile, 'OFFR_DF_ZERO_N3'), env(pfile, 'P_DF_ZERO_N3')
names = set()
for f in stage.glob('*.py'):
    names |= set(re.findall(r'SPE_M2[456][A-Z]?_[A-Z_0-9]+', f.read_text()))
names |= {'SPE_STRUCT_PRICE'}
names = sorted(n for n in names if n != 'SPE_M24_F_RATES')
C = 'research_base'
RULES = {  # switch: (status, ruling, note)
    'SPE_M26A_TARGET_ALPHA': ('採用済み研究基準', 'M-26c', '目標資本の弾性値整合'),
    'SPE_M26B_LINK': ('条件付き研究基準', 'M-26b', 'SAIDX。OFF対照を維持。N3順位の感度を明示'),
    'SPE_M26C_TARGET': ('条件付き研究基準', 'M-26c', '目標資本係数0.35。感度維持'),
    'SPE_M26D_BACKLOG': ('条件付き研究基準', 'M-26d', '発注残の繰越0.8'),
    'SPE_M26E_FINLIQ': ('採用済み研究基準', 'M-26e', '統合金融部門の簡略化（m26-i041）'),
    'SPE_M26E_INYEAR': ('採用済み研究基準', 'M-26e', '企業の期中審査'),
    'SPE_M26E_ATTRIB': ('研究記録のみ・基準OFF', 'M-26e', '部門帰属'),
    'SPE_STRUCT_PRICE': ('Rは0.08、Pは0.26（独立検算が条件）', 'M-26h / M-26i', '0.04・0.08を対照に保持。i059・i061'),
    'SPE_M26G_TAXREAL': ('条件付き（独立検算前は既定OFF）', 'M-26g / M-26i', 'Pで比較のためON'),
    'SPE_M26G_DEFLHIST': ('条件付き（独立検算前は既定OFF）', 'M-26g / M-26i', 'Pで比較のためON'),
    'SPE_M26I_WEDGE_SUPPLY': ('条件付き（独立検算前は候補比較のみ）', 'M-26i', 'Pで比較のためON'),
    'SPE_M26I_REALUC': ('感度研究限定・基準OFF', 'M-26i', ''),
    'SPE_M26I_ALLOC': ('不採用・現行の需要配分を維持', 'M-26i', ''),
    'SPE_M26H_WAGEEXP': ('研究限定・既定OFF', 'M-26h', ''),
    'SPE_M26H_SLACK': ('不採用', 'M-26h', ''),
    'SPE_M26C_EXPECT': ('保留（研究成果保全）', 'M-26c', '期待需要の平滑化'),
}
for n in names:
    if n in RULES:
        continue
    if n.startswith(('SPE_M26D_WAGE', 'SPE_M26D_LABORSAVE', 'SPE_M26D_LSPROD', 'SPE_M26D_PHIMAX', 'SPE_M26D_RHO',
                     'SPE_M26D_DELTA_S', 'SPE_M26F_')):
        RULES[n] = ('研究限定・基準OFF', 'M-26d / M-26f', '賃金反応・省力化（整合修正は省力化研究内のみ）')
    elif 'PROBE' in n or n == 'SPE_M26A_YEAR':
        RULES[n] = ('診断用・候補にしない', '各工程', '外生ショック等の診断')
    elif n in R:
        RULES[n] = ('M-26の開発基準（M-25成果）', 'M-25完了', 'M-25の有効成果を保持')
    else:
        RULES[n] = ('研究・診断スイッチ（未設定）', '各工程の研究記録', '')
rows = []
for n in names:
    r, p = R.get(n, ''), P.get(n, '')
    rows.append(dict(switch=n, R=r or 'OFF/未設定', P=p or 'OFF/未設定', differs='yes' if r != p else '', status=RULES[n][0],
                     ruling=RULES[n][1], note=RULES[n][2]))
with open(out, 'w', newline='', encoding='utf-8') as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
other = {k for k in set(R) | set(P) if R.get(k) != P.get(k)}
assert other == {r['switch'] for r in rows if r['differs']}, other
print('switches', len(rows), 'set in R', sum(r['R'] != 'OFF/未設定' for r in rows), 'set in P',
      sum(r['P'] != 'OFF/未設定' for r in rows), 'differ', sorted(other))
