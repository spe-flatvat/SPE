"""F1 part 4: what the replacement of the 8 A/N3 series changes in the aggregate statistics of B11-4 (integration-impact view).
Usage: Check_F1_part4.py F_DIR T_B114 OUT   (no delivered code is imported)"""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from Common import *
F, T, OUT = sys.argv[1:4]
R3 = ("TAIWAN", "NANKAI", "COMPOUND"); rows = []; tot = {}
def n3_before(route, mode, risk):
    d = pd.read_csv(f"{T}/Annual/{route}__{mode}__{risk}.csv"); return d[d.policy == "N3"].sort_values("year").real_gdp_trn.values
def n3_after(route, mode, risk):
    if route != "A_NEGATIVE_M05": return n3_before(route, mode, risk)
    n = pd.read_csv(f"{F}/Native_Annual_{mode}.csv"); return n[n.risk_case == risk].sort_values("year").real_gdp_trn.values
for mode in MODE2:
    for tag, fn in (("before", n3_before), ("after", n3_after)):
        above = 0; loss = 0.0; signed = 0.0
        for route in PATHS:
            bg = fn(route, mode, "BACKGROUND")
            for r in R3:
                gap = fn(route, mode, r) - bg; above += int((gap > 1e-12).sum()); loss += float(-gap.clip(max=0).sum()); signed += float(gap.sum())
                rows.append(dict(mode=mode, state=tag, route=route, risk=r, years_above_own_peacetime=int((gap > 1e-12).sum()), loss_only=float(-gap.clip(max=0).sum()), signed_cum_gap=float(gap.sum())))
        tot[(mode, tag)] = (above, loss, signed)
pd.DataFrame(rows).to_csv(f"{OUT}/N3_Aggregates_Before_After_F1.csv", index=False)
# reproduction of the B11-4 report figures (before)
rec("D1", "B11-4 baseline statistic reproduced (before): N3 crisis years above own peacetime, uniform -> reallocation = 105 -> 119", "PASS" if tot[("B113_uniform", "before")][0] == 105 and tot[("B113_reallocation", "before")][0] == 119 else "FAIL", None, f"{tot[('B113_uniform','before')][0]} -> {tot[('B113_reallocation','before')][0]}")
rec("D2", "B11-4 baseline statistic reproduced (before): N3 loss-only cumulative 2872.69 -> 2666.13", "PASS" if abs(tot[("B113_uniform", "before")][1] - 2872.69) < 0.005 and abs(tot[("B113_reallocation", "before")][1] - 2666.13) < 0.005 else "FAIL", None, f"{tot[('B113_uniform','before')][1]:.4f} -> {tot[('B113_reallocation','before')][1]:.4f}")
for mode in MODE2:
    b, a = tot[(mode, "before")], tot[(mode, "after")]
    rec(f"D3-{mode}", f"after replacing the 6 A/N3 crisis series: N3 years above own peacetime (9 crisis series) {b[0]} -> {a[0]}; loss-only {b[1]:.2f} -> {a[1]:.2f}; signed {b[2]:.2f} -> {a[2]:.2f}", "INFO", None, f"year count unchanged: {a[0]==b[0]}; the phenomenon is not removed by the legacy-core fix")
# which derived fields of B11-4 depend on A/N3: row-level scope
ss = pd.read_csv(f"{T}/Series_Summary.csv"); hit = ss[(ss.condition == "A") & (ss.policy == "N3") & ss["mode"].isin(MODE2)]
rec("D4", "B11-4 Series_Summary rows that depend on the replaced N3 data (A route, N3, both methods)", "INFO", None, f"{len(hit)} of {int(ss['mode'].isin(MODE2).sum())} B11 rows; other B11 rows (SQ/F of A, all of C) have no N3 input")
# are the other 64 series' own-peacetime references independent of N3? (own BG is same policy, same series)
rec("D5", "own-peacetime gap of SQ and F rows uses the same policy peacetime only (definition, not tested here), so their summary rows are not expected to change", "INFO", None, "SQ/F rows were independently shown unchanged in the internal re-execution (IN02); summary-row parity itself is not recomputed")
# file-name scope: the delivered F1 folder touches only A/N3 files
names = [f for d, _, fs in os.walk(F) for f in fs if "__" in f]
bad = [n for n in names if "A_NEGATIVE_M05" not in n and not n.startswith("Native_")]
rec("D6", "all per-series files of the F1 delivery belong to route A_NEGATIVE_M05 (nothing for C or for SQ/F as an output)", "PASS" if not bad else "FAIL", None, f"files={len(names)} outside-scope={bad[:3]}")
pols = set()
for d, _, fs in os.walk(f"{F}/Investment"):
    for f in fs: pols |= set(pd.read_csv(os.path.join(d, f)).policy.unique())
rec("D7", "delivered per-series ledgers contain only policy N3", "PASS" if pols == {"N3"} else "FAIL", None, str(pols))
save(OUT, "Checks_F1_part4")
