"""M24n checks of Logs/Expectations.md items 2-6; appends to Results/Checks.csv.  checks_m24n.py RUNS  (from the delivery root, after analyze.py)."""
import csv, sys
import pandas as pd
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import Y, rd, cases
R = sys.argv[1]; new, old, ALL = cases(); TOL = 1e-8
B = pd.read_csv("Data/Bank_Funds_Tracking_M24n.csv"); C = pd.read_csv("Data/Borrowing_Chain_M24n.csv")
on = [c for c, v in new.items() if "SPE_RESERVE_SCOPE=ONUS" in v["switches"]]
out = []
def chk(i, d, ok, v, n=""): out.append([i, d, "PASS" if ok else "FAIL", v, n])
e = 0.0   # raw run files (first version read the 10-digit tracking CSV; corrected after the fact, tolerance unchanged)
for c in on:
    k = rd(R, c, "Credit_Annual").set_index("year"); r = rd(R, c, "Bank_Reserve_Entries")
    boj = r[(r.phase == "RECLASSIFICATION") & (r.counterparty == "BOJ")].groupby("year").signed_proxy_flow.sum().reindex(k.index).fillna(0.0)
    e = max(e, float((k.reserves_close - k.reserves_open_proxy - boj + k.reserve_leak_memo).abs().max()))
chk("N2", "ON: reserve change = central-bank custody/set-off - leak", e <= TOL, f"{len(on)} runs, {e:.1e}")
bad = 0; kept = 0.0
for c in on:
    r = rd(R, c, "Bank_Reserve_Entries"); x = r[r.phase.isin(["CURRENT", "PRIOR"])]
    bad += int((x.signed_proxy_flow != 0).sum()) + int((x.evidence != "ON_US_DEPOSIT_SETTLEMENT_EXCLUDED").sum())
    L = rd(R, c, "ledger"); kept += float(L[(L.year >= 2027) & ((L.payer == "FIN") ^ (L.payee == "FIN"))].paid.sum())
chk("N3a", "ON: payments with own depositors carry 0 in the reserve column; ledger payments remain", bad == 0 and kept > 0, f"{bad} bad rows, ledger payments {kept:.0f}")
a = float((C.credit_executed - C.credit_approved).max()); q = float((C.credit_approved - C.credit_requested).max())
chk("N4a", "executed <= approved <= requested, all runs", a <= TOL and q <= TOL, f"max excess {a:.1e} / {q:.1e}")
for name, group in (("N4b", [c for c, v in ALL.items() if "LEGACY_ROOM" in v["switches"]]), ("N4c", [c for c, v in ALL.items() if "LEGACY_ROOM" not in v["switches"]])):
    g = C[C.case.isin(group)]
    d = float(g.unapproved_old_route_draw.abs().max()); rp = float(g.repayment_unexplained.abs().max())
    chk(name, f"ledger loan draw/repayment = credit ledger; {'unapproved room excluded' if name == 'N4b' else 'unapproved room kept (old route)'}", d <= TOL and rp <= TOL,
        f"{len(group)} runs, draw gap {d:.3g}, repayment gap {rp:.1e}", "" if d <= TOL else f"old route draws without approval: {g.groupby('case').unapproved_old_route_draw.sum().round(1).to_dict()}")
e = 0.0
for c in ALL:
    k = rd(R, c, "Credit_Annual")
    e = max(e, float((k.deposits_open + k.executed_total - k.principal_repaid + k.legacy_deposit_net - k.deposits_close).abs().max()))
chk("N5", "deposit roll: open + loans - repayments + other ledger change = close", e <= TOL, f"{len(ALL)} runs, {e:.1e}")
h = C[C.sector == "HH"].groupby("case").planned_borrowing_in_rule.sum()
chk("N6", "(record) household borrowing outside approval", True, f"total {float(h.abs().max()):.3g}")
with open("Results/Checks.csv", "a", newline="") as f: csv.writer(f, lineterminator="\n").writerows(out)
for r in out: print(r)
