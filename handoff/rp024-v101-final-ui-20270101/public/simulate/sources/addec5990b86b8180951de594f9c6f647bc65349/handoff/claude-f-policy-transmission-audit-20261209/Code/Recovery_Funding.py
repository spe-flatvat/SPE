"""Policy-specific fiscal-funding limit on the common capital-recovery schedule (limited counterfactual).
Usage: python3 -I Recovery_Funding.py CAPITAL_FIXED_DIR RESULTS_DIR
CAPITAL_FIXED_DIR = handoff/chatgpt-capital-recovery-addon-20261207 (commit 5fa8272d, read only; Capital.schedule is reused for exact reproduction).
Existing model: the physical schedule is IDENTICAL for SQ/F/N3 (one `capital` series per risk case) and public reconstruction purchases are
booked without any check of the policy's own fiscal position. Here the only change is an additional per-year limit
   work_t <= funded_public_real_t / (cost_per_repair * public_share)
where funded_public_real_t is the part of the policy's OWN annual financing room not used by its no-crisis (BACKGROUND) need.
No policy-specific recovery speed is set exogenously: differences arise only from each policy's own fiscal path.
Rules (all read from the fixed capital CSVs; cap = max observed conditional_net_issuance = the common model cap):
  R1  room_t = mult*cap - need_bg_t                         (need_bg = issuance_bg + uncovered_bg; crisis tax loss ignored -> lenient)
  R2  room_t = mult*cap - need_bg_t - crisis_drag_t          (crisis_drag = -(d conditional balance) - public purchase, first order -> strict)
  mult = 1.0 (common cap) or 1.7 (F Annex 6 states annual issuance up to ~1.7x of the original plan; used as an upper sensitivity for all)."""
import csv
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

CAP_DIR, RES = Path(sys.argv[1]), Path(sys.argv[2])
spec = importlib.util.spec_from_file_location("Capital", CAP_DIR / "Capital.py")
CAPMOD = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CAPMOD)
CFG = json.loads((CAP_DIR / "Parameters.json").read_text())
fl = float
REPS = [("C", "NEGATIVE_M05"), ("C", "BASE_1PCT"), ("A", "NEGATIVE_M05")]
POL = ("SQ", "F", "N3")
D = {}
for risk in ("BACKGROUND", "COMPOUND"):
    for cond in "AC":
        for r in csv.DictReader(open(CAP_DIR / f"Capital_Annual_{risk}_{cond}.csv", encoding="utf-8")):
            D[(risk, cond, r["path"], r["policy"], int(r["year"]))] = r
CAP = max(fl(r["conditional_net_issuance"]) for r in D.values())


def schedule_funded(case, cfg, options, funded_public_real):
    """Copy of Capital.schedule with ONE added limit (funded public real trn per year; None = no limit). Same asserts."""
    p = dict(cfg, **cfg["sensitivities"].get(case, {}))
    base = p["productive_pool"]; stock = base
    pending = {"tw": 0., "na": 0.}; years = {"tw": 2027, "na": 2031}
    active = {k: any(options[k]) for k in years}
    rows = []
    for i, y in enumerate(range(2026, 2056)):
        opening = stock
        dep = p["depreciation"] * opening if y > 2026 else 0.
        repl = p["depreciation"] * base if y > 2026 else 0.
        opening_backlog = sum(pending.values())
        damage = {k: max(0., opening - dep) * p["damage"][k] if active[k] and y == years[k] else 0. for k in years}
        service = opening - sum(damage.values())
        for k, v in damage.items():
            pending[k] += v
        eligible = {k: v if y >= years[k] + p["mobilization_delay"] else 0. for k, v in pending.items()}
        phys = min(p["workforce_annual"], p["material_annual"])
        need_work = sum(eligible.values()) / p["efficiency"]
        fund_limit = float("inf") if funded_public_real is None else funded_public_real[i] / (p["cost_per_repair"] * p["public_share"])
        work = min(need_work, phys, fund_limit)
        repaired = work * p["efficiency"]
        alloc = {k: repaired * v / sum(eligible.values()) if repaired else 0. for k, v in eligible.items()}
        for k in years:
            pending[k] = max(0., pending[k] - alloc[k])
        spend = work * p["cost_per_repair"]; public = spend * p["public_share"]
        imports = spend * p["import_share"]
        displaced = min(repl, (spend - imports) * p["displacement_share"]); normal = repl - displaced
        stock = opening - dep + normal + repaired - sum(damage.values())
        rows.append(dict(year=y, capital_open_real_trn=opening, capital_service_real_trn=service, capital_close_real_trn=stock,
                         repairs_real_trn=repaired, backlog_open_real_trn=opening_backlog, backlog_real_trn=sum(pending.values()),
                         public_reconstruction_real_trn=public, private_reconstruction_real_trn=spend - public, work_units=work,
                         reconstruction_net_demand_real_trn=spend - imports - displaced, physical_limit=phys, need_work=need_work,
                         funding_limit_work=fund_limit if fund_limit != float("inf") else -1.0,
                         physical_binding=int(need_work > phys), funding_binding=int(fund_limit < min(need_work, phys) - 1e-12),
                         supply_share=(service / base) ** p["capacity_elasticity"] - 1))
        assert stock >= 0 and service >= 0
    return rows


OPT = {"tw": [1] * 30, "na": [1] * 30}
# 1 exact reproduction of the fixed COMPOUND schedule (no funding limit)
ref = CAPMOD.schedule("COMPOUND", CFG, OPT)
mine = schedule_funded("COMPOUND", CFG, OPT, None)
repro = max(abs(a[k] - b[k]) for a, b in zip(ref, mine) for k in ("capital_close_real_trn", "backlog_real_trn", "repairs_real_trn", "public_reconstruction_real_trn", "supply_share"))
fixed = [r for r in csv.DictReader(open(CAP_DIR / "Capital_Annual_COMPOUND_C.csv")) if r["path"] == "NEGATIVE_M05" and r["policy"] == "SQ" and r["condition"] == "C"]
fixed.sort(key=lambda r: int(r["year"]))
repro_fixed = max(abs(fl(fixed[i]["capital_close_real_trn"]) - mine[i]["capital_close_real_trn"]) for i in range(30))
# 2 surrogate GDP map (C NEGATIVE_M05 only: the only path with fixed capacity sensitivities)
CASES = ["COMPOUND", "CAP_LOW", "STALL", "DAMAGE_LOW", "DAMAGE_HIGH", "PUBLIC_HIGH", "COST_HIGH"]
SENS = {}
for c in CASES:
    fn = "Capital_Annual_COMPOUND_C.csv" if c == "COMPOUND" else f"Capital_Annual_{c}.csv"
    for r in csv.DictReader(open(CAP_DIR / fn, encoding="utf-8")):
        if r["path"] == "NEGATIVE_M05" and r["condition"] == "C":
            SENS[(c, r["policy"], int(r["year"]))] = r
CAL = {}
for c in CASES:
    CAL[c] = sum(1 - fl(SENS[(c, "SQ", yr)]["capital_service_real_trn"]) / 1160 for yr in range(2026, 2056))
CAL_MIN, CAL_MAX = min(CAL.values()), max(CAL.values())
SUR, fit_rows = {}, []
for pol in POL:
    X, y, tags = [], [], []
    for c in CASES:
        for yr in range(2026, 2056):
            r = SENS[(c, pol, yr)]; bg = fl(D[("BACKGROUND", "C", "NEGATIVE_M05", pol, yr)]["real_gdp_trn"])
            X.append([(fl(r["capital_service_real_trn"]) / 1160) ** 0.4 - 1, fl(r["reconstruction_net_demand_real_trn"]) / bg, fl(r["assumed_core_multiplier"]) - 1, 1.0])
            y.append(fl(r["real_gdp_trn_delta_vs_background"]) / bg); tags.append(c)
    X, y = np.array(X), np.array(y)
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    r2 = 1 - ((y - X @ beta) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    loco = {}
    for c in CASES:
        m = np.array([t != c for t in tags]); b2 = np.linalg.lstsq(X[m], y[m], rcond=None)[0]
        loco[c] = float(np.sqrt(((y[~m] - X[~m] @ b2) ** 2).mean()) * 100)
    SUR[pol] = beta
    fit_rows.append(dict(policy=pol, b_supply_share=beta[0], b_recon_demand=beta[1], b_noncapital=beta[2], intercept=beta[3], r2=r2,
                         loco_rmse_pct_gdp_max=max(loco.values()), loco_rmse_pct_gdp_mean=sum(loco.values()) / len(loco)))
# 3 funded counterfactuals
RULES = [("R0_EXISTING", None, 1.0), ("R1_CAP1.0", "R1", 1.0), ("R2_CAP1.0", "R2", 1.0), ("R1_CAP1.7", "R1", 1.7), ("R2_CAP1.7", "R2", 1.7)]
annual, summ, diag = [], [], []
for cond, path in REPS:
    for pol in POL:
        bg = [D[("BACKGROUND", cond, path, pol, y)] for y in range(2026, 2056)]
        cm = [D[("COMPOUND", cond, path, pol, y)] for y in range(2026, 2056)]
        need = [fl(r["conditional_net_issuance"]) + fl(r["conditional_uncovered_accrual_need"]) for r in bg]
        defl = [fl(r["nominal_gdp_trn"]) / fl(r["real_gdp_trn"]) for r in bg]
        purch = [fl(c["government_purchase_nominal_trn"]) - fl(b["government_purchase_nominal_trn"]) for b, c in zip(bg, cm)]
        dbal = [fl(c["conditional_balance"]) - fl(b["conditional_balance"]) for b, c in zip(bg, cm)]
        drag = [max(0.0, -db - pu) for db, pu in zip(dbal, purch)]
        for i, y in enumerate(range(2026, 2056)):
            diag.append(dict(condition=cond, path=path, policy=pol, year=y, need_background=need[i], cap=CAP, room_R1_cap1=max(0.0, CAP - need[i]),
                             room_R2_cap1=max(0.0, CAP - need[i] - drag[i]), room_R1_cap17=max(0.0, 1.7 * CAP - need[i]),
                             public_purchase_nominal=purch[i], crisis_nonpurchase_drag=drag[i], deficit_uncovered_bg=fl(bg[i]["conditional_uncovered_accrual_need"]),
                             delta_uncovered_compound=fl(cm[i]["conditional_uncovered_accrual_need"]) - fl(bg[i]["conditional_uncovered_accrual_need"])))
        base_rows = None
        for name, kind, mult in RULES:
            if kind is None:
                funds = None
            else:
                room = [max(0.0, mult * CAP - need[i] - (drag[i] if kind == "R2" else 0.0)) for i in range(30)]
                funds = [room[i] / defl[i] for i in range(30)]
            rows = schedule_funded("COMPOUND", CFG, OPT, funds)
            if kind is None:
                base_rows = rows
            surplus = None
            for i, r in enumerate(rows):
                annual.append(dict(condition=cond, path=path, policy=pol, rule=name, **r, funded_public_real_limit=(funds[i] if funds else -1.0),
                                   public_purchase_nominal_equiv=r["public_reconstruction_real_trn"] * defl[i]))
            clear = next((r["year"] for r in rows if r["year"] >= 2032 and r["backlog_real_trn"] < 1e-6), 0)
            sdef = sum(1 - r["capital_service_real_trn"] / 1160 for r in rows)
            row = dict(condition=cond, path=path, policy=pol, rule=name, backlog_clear_year=clear, backlog_2040=rows[14]["backlog_real_trn"],
                       backlog_2055=rows[-1]["backlog_real_trn"], capital_close_2055=rows[-1]["capital_close_real_trn"],
                       cum_repairs=sum(r["repairs_real_trn"] for r in rows), cum_service_deficit_pool_years=sdef,
                       cum_public_purchase_nominal=sum(r["public_reconstruction_real_trn"] * defl[i] for i, r in enumerate(rows)),
                       funding_binding_years=sum(r["funding_binding"] for r in rows), physical_binding_years=sum(r["physical_binding"] for r in rows),
                       first_funding_binding_year=next((r["year"] for r in rows if r["funding_binding"]), 0))
            if (cond, path) == ("C", "NEGATIVE_M05"):
                beta = SUR[pol]
                def pred(rs):
                    return [(beta @ np.array([(r["capital_service_real_trn"] / 1160) ** 0.4 - 1, r["reconstruction_net_demand_real_trn"] / fl(bg[i]["real_gdp_trn"]),
                                              fl(cm[i]["assumed_core_multiplier"]) - 1, 1.0])) * fl(bg[i]["real_gdp_trn"]) for i, r in enumerate(rs)]
                p_new, p_old = pred(rows), pred(base_rows)
                actual = [fl(c["real_gdp_trn_delta_vs_background"]) for c in cm]
                est = [actual[i] + (p_new[i] - p_old[i]) for i in range(30)]
                row.update(within_surrogate_calibration_range=int(CAL_MIN - 1e-9 <= sdef <= CAL_MAX + 1e-9), calibration_range_deficit=f"{CAL_MIN:.3f}-{CAL_MAX:.3f}",
                           cum_real_gdp_delta_vs_background_existing=sum(actual), cum_real_gdp_delta_vs_background_est=sum(est),
                           est_minus_existing_cum=sum(est) - sum(actual), est_minus_existing_2035=est[9] - actual[9], est_minus_existing_2045=est[19] - actual[19],
                           est_minus_existing_2055=est[29] - actual[29], surrogate_note="surrogate (see Surrogate_Fit.csv); existing series + (surrogate(new)-surrogate(existing))")
            summ.append(row)
for fn, data in (("Recovery_Funding_Diagnostic.csv", diag), ("Recovery_Funding_Counterfactual_Annual.csv", annual), ("Recovery_Funding_Counterfactual_Summary.csv", summ),
                 ("Surrogate_Fit.csv", fit_rows)):
    cols = []
    for r in data:
        for k in r:
            if k not in cols:
                cols.append(k)
    with open(RES / fn, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n", restval="")
        w.writeheader()
        for r in data:
            w.writerow({k: (f"{v:.9f}" if isinstance(v, float) else v) for k, v in r.items()})
json.dump(dict(cap=CAP, repro_vs_Capital_schedule_max_abs=repro, repro_vs_fixed_Capital_Annual_max_abs=repro_fixed), open(RES / "Recovery_Funding_Reproduction.json", "w"), indent=1)
print("cap", CAP, "repro", repro, repro_fixed, len(annual), len(summ))
for r in summ:
    if r["condition"] == "C" and r["path"] == "NEGATIVE_M05":
        print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items() if k not in ("surrogate_note", "condition", "path")})
