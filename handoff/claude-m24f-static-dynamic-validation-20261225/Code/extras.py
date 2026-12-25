"""Remainder-correction and broadening-funding tables.  extras.py RUNS  (from the delivery root, after checks.py)."""
import sys
import pandas as pd
R = sys.argv[1]
def aud(c): return pd.read_csv(f"{R}/X_{c}/Tax_Audit_Annual.csv").set_index("year")
rows = []
for mode, pre in (("HOLD", "H"), ("TRUE", "T")):
    for p, s in (("SQ", "Q"), ("F", "F"), ("N3", "N")):
        a, b = aud(f"F24{pre}{s}"), aud(f"F24B{s}")
        for y in a.index:
            rows.append(dict(mode=mode, policy=p, year=y, gross=a.gross[y], held_common_remainder=a.held[y], removed_exempt_tax=a.removed[y], moved_into_remainder=a.moved[y], base_adjust=a.base_adjust[y], accrued=a.accrued[y], accrued_before_separation=b.accrued[y], difference_from_before_separation=a.accrued[y] - b.accrued[y], difference_from_2026_tax=a.accrued[y] - aud("F24BQ").attrs.get("t2026", float("nan"))))
d = pd.DataFrame(rows)
t26 = pd.read_csv(f"{R}/X_F24BQ/Tax_Sources.csv"); t26 = float(t26[(t26.year == 2026) & (t26.source == "consumption_tax")].accrued.sum())
d["difference_from_2026_tax"] = d.accrued - t26
d.to_csv("Data/Remainder_Correction_M24f.csv", index=False, float_format="%.10g")
# contribution of the moved (re-labelled) amount to each policy gap under HOLD: moved_p - moved_SQ = coefficient x (B_p - B_SQ)
g = d[d["mode"] == "HOLD"].pivot(index="year", columns="policy", values="moved_into_remainder")
pd.DataFrame({"F_minus_SQ": g.F - g.SQ, "N3_minus_SQ": g.N3 - g.SQ}).to_csv("Data/Remainder_Gap_Contribution_M24f.csv", float_format="%.10g")
hc = pd.read_csv(f"{R}/X_F24HC/Common_Base_Annual.csv").groupby("year")[["output_tax", "input_credit", "net_payable"]].sum()
rb = pd.read_csv(f"{R}/X_F24RB/F_Rebate_Annual.csv").set_index("year")
k = pd.read_csv(f"{R}/X_F24RB/Kernel_ON_Annual.csv").set_index("year")
q = hc.join(rb[["pool", "rebate_entitled", "available_cash", "rebate_paid", "deferred_for_cash", "repayment_leg"]], how="left")
q["additional_debt_repayment_connected"] = 0
q.to_csv("Data/Broadening_Funding_M24f.csv", float_format="%.10g")
print(d.groupby(["mode", "policy"])[["moved_into_remainder", "removed_exempt_tax", "difference_from_before_separation"]].sum().round(2)); print(pd.DataFrame({"F": g.F - g.SQ, "N3": g.N3 - g.SQ}).sum().round(2)); print(q.sum().round(2))
