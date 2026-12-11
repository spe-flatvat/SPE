"""One-factor sensitivity comparison from the fixed Stage_B scenario files (no re-run).
Usage: python3 -I Sensitivity.py STAGE_B_RESULTS_DIR OUT_RESULTS_DIR
Each sensitivity scenario is compared with the candidate at the SAME key (C/NEGATIVE_M05, risk BACKGROUND|COMPOUND, policy, year).
The factor change is read from UI_Dictionary.json (scenarios) and checked to be a single-factor change."""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd

SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2])
K5 = ["condition", "path", "risk_case", "policy"]
D = json.loads((SRC / "UI_Dictionary.json").read_text())["scenarios"]
cand = pd.read_csv(SRC / "Annual_candidate.csv")
cand = cand[(cand.condition == "C") & (cand.path == "NEGATIVE_M05")]
rows, factor_rows = [], []
def summarize(d, bgd):
    d = d.sort_values("year")
    last = d.iloc[-1]
    loss = (bgd.sort_values("year").real_gdp_trn.to_numpy() - d.real_gdp_trn.to_numpy()).sum()
    conv = d.resolution_converged.astype(str).str.lower().isin(["true", "1", "1.0"]).all()
    return dict(real_gdp_2055=last.real_gdp_trn, cumulative_loss_vs_own_background=loss, backlog_2055=last.backlog_real_trn,
                funding_binding_years=int(d["funding_binding"].fillna(0).sum()) if "funding_binding" in d else 0, cumulative_repairs_real=d.repairs_real_trn.sum(),
                cumulative_public_nominal=d.public_reconstruction_nominal_trn.sum(), central_debt_2055=last.central_debt,
                uncovered_need_cum=d.central_uncovered_need.sum(), tax_revenue_2055=last.tax_revenue_trn, pb_2055=last.pb,
                investment_real_2055=last.investment_real_trn, capital_policy_stock_2055=last.capital_policy_stock_real_trn,
                unmet_demand_cum=d.unmet_demand_real_trn.sum(), converged_series=bool(conv), iterations_max=int(d.resolution_iterations.max()),
                nominal_over_room_years=int((d.funding_over_nominal_trn.fillna(0) > 1e-9).sum()))
base = D["candidate"]
frames = {"candidate": cand}
for name in D:
    if name != "candidate":
        frames[name] = pd.read_csv(SRC / f"Annual_{name}.csv")
for name, df in frames.items():
    diff = {k: (D[name][k], base[k]) for k in base if D[name][k] != base[k]}
    factor_rows.append(dict(scenario=name, changed_factors="; ".join(f"{k}: {v[1]} -> {v[0]}" for k, v in diff.items()) or "(none)", n_factors_changed=len(diff),
                            single_factor=len(diff) <= 1))
    for (c, p, r, pol), d in df.groupby(K5):
        bgd = df[(df.condition == c) & (df.path == p) & (df.risk_case == "BACKGROUND") & (df.policy == pol)]
        s = summarize(d, bgd)
        rows.append(dict(scenario=name, condition=c, path=p, risk_case=r, policy=pol, **s))
T = pd.DataFrame(rows)
ref = T[T.scenario == "candidate"].set_index(K5)
num = [c for c in T.columns if c not in ("scenario", *K5, "converged_series", "iterations_max")]
out = T.copy()
for c in num:
    out[c + "_delta_vs_candidate"] = out[c] - ref[c].reindex(pd.MultiIndex.from_frame(out[K5])).to_numpy()
out.to_csv(OUT / "Sensitivity_Table.csv", index=False, float_format="%.10g")
pd.DataFrame(factor_rows).to_csv(OUT / "Sensitivity_Factors.csv", index=False)
print(len(out), "rows;", sum(not r["single_factor"] for r in factor_rows), "scenarios with >1 factor change")
