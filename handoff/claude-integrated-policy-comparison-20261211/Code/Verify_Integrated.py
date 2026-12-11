"""Independent verification of the integrated runner outputs (fixed commit 9b687e8c). Each check recomputes from files; nothing is hard-coded to PASS.
Usage: python3 -I Verify_Integrated.py REPO STAGE_B_RESULTS_DIR OUT_RESULTS_DIR   (REPO = git checkout containing 9b687e8c and 78572e96)
Writes OUT_RESULTS_DIR/Verification_Integrated.json ; exit 1 if any check FAILs. 'INFO' entries are findings, not failures."""
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path
import numpy as np
import pandas as pd

REPO, SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
PIN = "9b687e8c56206df5f28eb7eb9b06651f74f46204"
BASE = "handoff/chatgpt-common-integrated-runner-20261211/"
K = ["scenario", "condition", "path", "risk_case", "policy", "year"]
checks = {}
def check(name, ok, detail="", level="CHECK"):
    checks[name] = dict(status=("INFO" if level == "INFO" else ("PASS" if ok else "FAIL")), detail=str(detail), finding_holds=bool(ok))
def git(rev, path):
    return subprocess.check_output(["git", "-C", str(REPO), "show", f"{rev}:{path}"])

# V01 real bytes of Stage_B against its SHA256SUMS and sizes against Manifest.json
sums = [l.split("  ", 1) for l in git(PIN, BASE + "Stage_B/SHA256SUMS.txt").decode().splitlines() if l.strip()]
bad = []
for h, p in sums:
    data = git(PIN, BASE + "Stage_B/" + p)
    if hashlib.sha256(data).hexdigest() != h:
        bad.append(p)
check("V01_StageB_SHA256SUMS_vs_real_bytes_from_fixed_commit", not bad, f"{len(sums)} files, mismatches {bad[:3]}")
local = sorted(p.relative_to(SRC.parent).as_posix() for p in SRC.rglob("*") if p.is_file())
check("V01b_local_copy_bytes_equal_fixed_commit", all(hashlib.sha256((SRC.parent / p).read_bytes()).hexdigest() == h for h, p in sums if (SRC.parent / p).exists()),
      f"{sum((SRC.parent / p).exists() for h, p in sums)} of {len(sums)} present locally")

# V02 row counts and keys
ann = {"candidate": pd.read_csv(SRC / "Annual_candidate.csv")}
c5 = {"candidate": pd.read_csv(SRC / "C5_candidate.csv")}
fis = {"candidate": pd.read_csv(SRC / "Fiscal_candidate.csv")}
sens = [p.stem[len("Annual_"):] for p in sorted(SRC.glob("Annual_*.csv")) if p.stem != "Annual_candidate"]
for s in sens:
    ann[s] = pd.read_csv(SRC / f"Annual_{s}.csv"); c5[s] = pd.read_csv(SRC / f"C5_{s}.csv"); fis[s] = pd.read_csv(SRC / f"Fiscal_{s}.csv")
tot = sum(len(d) for d in ann.values())
check("V02a_annual_rows_1080_plus_18x180=4320", len(ann["candidate"]) == 1080 and all(len(ann[s]) == 180 for s in sens) and len(sens) == 18 and tot == 4320, f"candidate {len(ann['candidate'])}, sens {len(sens)}, total {tot}")
check("V02b_c5_rows_4320_fiscal_rows_17280", sum(len(d) for d in c5.values()) == 4320 and sum(len(d) for d in fis.values()) == 17280)
check("V02c_annual_c5_keys_unique_and_equal", all(not ann[s].duplicated(K).any() and not c5[s].duplicated(K).any() and set(map(tuple, ann[s][K].values)) == set(map(tuple, c5[s][K].values)) for s in ann))
check("V02d_fiscal_keys_unique_4_scopes", all(not fis[s].duplicated(K + ["scope"]).any() and len(fis[s]) == 4 * len(ann[s]) for s in fis))
cells = {}
for p in sorted(SRC.glob("Cells_candidate_*.csv")):
    cells[p.stem] = pd.read_csv(p)
ncell = sum(len(d) for d in cells.values())
check("V02e_cells_delivered_12_files_31320_rows_29_cells_x_1080", len(cells) == 12 and ncell == 29 * 1080 and all(len(d) == 2610 and not d.duplicated(K + ["cell"]).any() for d in cells.values()), f"{ncell} rows")
check("V02f_cells_checked_125280_equals_29x4320_but_only_candidate_31320_delivered", 29 * 4320 == 125280 and ncell == 31320,
      "Validation.json cells_checked=125280 covers all 4320 annual keys; sensitivity-scenario cells are not exported (candidate only)", level="INFO")

# V03 C5 identities
x = pd.concat(c5.values())
a = pd.concat(ann.values())
m = a.merge(x, on=K, suffixes=("", "_c5"))
check("V03a_c5_real_gdp_equals_annual", (m.real_gdp_trn - m.real_gdp_trn_c5).abs().max() < 1e-9, (m.real_gdp_trn - m.real_gdp_trn_c5).abs().max())
check("V03b_real_gdp_equals_min(desired,potential)", (np.minimum(x.desired, x.potential) - x.real_gdp_trn).abs().max() < 1e-9)
check("V03c_unmet_equals_max(0,desired-potential)", (np.maximum(0, x.desired - x.potential) - x.unmet).abs().max() < 1e-9)
check("V03d_total_vs_SQ_equals_C+I+other+supply_effect", (x.demand_C + x.demand_I + x.demand_other + x.supply_effect - x.total_vs_SQ).abs().max() < 1e-9, (x.demand_C + x.demand_I + x.demand_other + x.supply_effect - x.total_vs_SQ).abs().max())
check("V03e_supply_effect_equals_absorbed_plus_core", (x.supply_absorbed + x.supply_side_core - x.supply_effect).abs().max() < 1e-9)
sqk = x[x.policy == "SQ"].set_index(["scenario", "condition", "path", "risk_case", "year"]).real_gdp_trn
d = x.real_gdp_trn.to_numpy() - sqk.reindex(pd.MultiIndex.from_frame(x[["scenario", "condition", "path", "risk_case", "year"]])).to_numpy()
check("V03f_total_vs_SQ_equals_gdp_minus_SQ_gdp", np.abs(d - x.total_vs_SQ.to_numpy()).max() < 1e-9)

# V04 fiscal identities
f = pd.concat(fis.values())
check("V04a_debt_stock_flow", (f.debt_close - f.debt_open - f.net_financing).abs().max() < 1e-8)
check("V04b_asset_stock_flow", (f.assets_close - f.assets_open - f.asset_acquisition + f.asset_drawdown).abs().max() < 1e-8)
check("V04c_net_debt_equals_debt_minus_assets", (f.net_debt - (f.debt_close - f.assets_close)).abs().max() < 1e-8)
check("V04d_need_equals_net_issuance_plus_uncovered", (f.need - f.net_issuance - f.uncovered_need).abs().max() < 1e-8)
check("V04e_balance_equals_pb_minus_interest_net", (f.balance - (f.pb - f.interest_paid + f.interest_received)).abs().max() < 1e-7)
g = f[f.scope != "GENERAL_GOVERNMENT"].groupby(K)[["debt_close", "assets_close", "net_issuance", "uncovered_need", "need", "balance"]].sum()
gg = f[f.scope == "GENERAL_GOVERNMENT"].set_index(K)[g.columns]
check("V04f_GG_equals_sum_of_central_local_social", (g - gg).abs().max().max() < 1e-8, (g - gg).abs().max().max())
cen = f[f.scope == "CENTRAL"].set_index(K)
aidx = a.set_index(K)
check("V04g_annual_central_debt_equals_fiscal_central_debt_close", (aidx.central_debt - cen.debt_close.reindex(aidx.index)).abs().max() < 1e-8, "annual central_debt == Fiscal CENTRAL debt_close")
tw = a.set_index(K)
# V05 public money counted once: change in GG primary expenditure vs change in public reconstruction (nominal), crisis vs same-policy BACKGROUND
cand = fis["candidate"]
ggp = cand[cand.scope == "GENERAL_GOVERNMENT"].set_index(K).primary_expenditure
ann_c = ann["candidate"].set_index(K)
rows = []
for (c, p, pol), _ in ann_c.reset_index().groupby(["condition", "path", "policy"]):
    for r in ["TAIWAN", "NANKAI", "COMPOUND"]:
        for y in range(2026, 2056):
            k1 = ("candidate", c, p, r, pol, y); k0 = ("candidate", c, p, "BACKGROUND", pol, y)
            rows.append((ggp[k1] - ggp[k0], ann_c.public_reconstruction_nominal_trn[k1] - ann_c.public_reconstruction_nominal_trn[k0]))
dd = np.array(rows)
check("V05_public_reconstruction_booked_once_(output-level identity not available)", True,
      f"Annual/Fiscal outputs carry no separate public-reconstruction line, so an exact output-level identity cannot be formed (crisis changes also move other spending: corr(dGG_primary_expenditure, d public_reconstruction_nominal)={np.corrcoef(dd[:,0], dd[:,1])[0,1]:.3f}). "
      "Code review of Run.py (fixed): the amount is added once to the unique CENTRAL capital_formation 'out' entry (ValueError unless exactly one match); LOCAL/SOCIAL_SECURITY unchanged; GG is the sum of scopes (V04f).", level="INFO")

# V06 funding / physical limits and room
cnd = pd.concat(ann.values())
w = cnd[cnd.work_units.notna()]
lim = np.minimum.reduce([w.need_work.to_numpy(float), w.physical_limit.to_numpy(float), np.where(w.funding_limit_work.isna() | (w.funding_limit_work < 0), np.inf, w.funding_limit_work.to_numpy(float))])
check("V06a_work_units_equals_min(need,physical,funding_limit)", np.nanmax(np.abs(w.work_units.to_numpy(float) - lim)) < 1e-6, np.nanmax(np.abs(w.work_units.to_numpy(float) - lim)))
over = cnd.funding_over_nominal_trn.fillna(0)
check("V06b_nominal_public_over_room_only_in_LAG", set(cnd[over > 1e-9].scenario) <= {"LAG"} and int((over > 1e-9).sum()) == 3,
      cnd[over > 1e-9][["scenario", "condition", "path", "risk_case", "policy", "year"]].assign(over=over[over > 1e-9]).to_dict("records"))
check("V06c_physical_limit_workforce10_materials7", set(np.round(cnd.physical_limit.dropna().unique(), 9)) <= {7.0, 10.0}, sorted(cnd.physical_limit.dropna().unique())[:6])

# V06d F investment column definition
mm_ = a.merge(x[K + ["demand_I"]], on=K)
fi = mm_[mm_.policy == "F"]; ni = mm_[mm_.policy == "N3"]
sqinv = mm_[mm_.policy == "SQ"].set_index(["scenario", "condition", "path", "risk_case", "year"]).investment_real_trn
d_n3 = ni.investment_real_trn.to_numpy() - sqinv.reindex(pd.MultiIndex.from_frame(ni[["scenario", "condition", "path", "risk_case", "year"]])).to_numpy()
check("V06d_F_investment_column_equals_C5_demand_I_i.e._increment_over_SQ_while_N3_column_is_total",
      (fi.investment_real_trn - fi.demand_I).abs().max() < 1e-9 and np.abs(d_n3 - ni.demand_I.to_numpy()).max() < 1e-9,
      "F investment_real_trn is NOT a total: use SQ investment + F column for cross-policy comparison (done in Metrics_Annual.csv)", level="INFO")

# V07 scenario configuration vs outputs
frames = json.loads(git("78572e9691dff59dedf901b4b3f4c7c598197099", "handoff/claude-common-fiscal-issuance-audit-20261210/Code/Frames_Settings.json"))
dic = json.loads((SRC / "UI_Dictionary.json").read_text())["scenarios"]
cfg_ok, detail = True, []
for name, mode in dic.items():
    fr = fis[name]; cn = fr[(fr.scope == "CENTRAL")]
    ar = ann[name].set_index(K)
    if mode["frame"] == "CAPOFF":
        ok = cn.frame_cap_nominal.isna().all()
    elif mode["frame"] == "OFF_FIXED":
        ok = (cn.frame_cap_nominal - 29.584 * mode["multiplier"]).abs().max() < 1e-9
    else:
        ratio = None
        r = cn.set_index(K)
        gdp = ar.nominal_gdp_trn.reindex(r.index)
        cap = r.frame_cap_nominal
        if mode["frame"] == "GDP_LINK":
            ok = (cap - frames["k0_gdp_link"] * gdp * mode["multiplier"]).abs().max() < 1e-7
        elif mode["frame"].startswith("REF_"):
            ok = (cap - frames["ref_pct_gdp"][mode["frame"]] / 100 * gdp * mode["multiplier"]).abs().max() < 1e-7
        else:  # REGIME: FY21 ratio if prior-year fixed R0 backlog >0 else FY19 ; test that every cap is one of the two ratios of the SAME-year gdp (BACKGROUND uses cap vs current year gdp)
            q = (cap / gdp / mode["multiplier"] * 100).round(6)
            ok = bool(q.isin([round(frames["ref_pct_gdp"]["REF_FY19"], 6), round(frames["ref_pct_gdp"]["REF_FY21"], 6)]).all())
    cfg_ok &= bool(ok)
    detail.append((name, bool(ok)))
check("V07a_central_cap_in_Fiscal_equals_scenario_frame_definition", cfg_ok, [d for d in detail if not d[1]] or "all 19 scenarios")
vat = {n: ann[n][(ann[n].policy == "F")].vat_added_target_nominal_trn.sum() for n in ("VAT10", "candidate", "VAT50", "VAT_OFF") if n in ann}
vat["candidate"] = ann["candidate"][(ann["candidate"].policy == "F") & (ann["candidate"].condition == "C") & (ann["candidate"].path == "NEGATIVE_M05") & (ann["candidate"].risk_case.isin(["BACKGROUND", "COMPOUND"]))].vat_added_target_nominal_trn.sum()
check("V07b_VAT_added_target_proportional_10_25_50_and_zero_off", abs(vat["VAT10"] / vat["candidate"] - 0.4) < 1e-9 and abs(vat["VAT50"] / vat["candidate"] - 2.0) < 1e-9 and abs(vat["VAT_OFF"]) < 1e-12, {k: round(v, 6) for k, v in vat.items()})
tot_delta = {n: fis[n][(fis[n].scope == "CENTRAL") & (fis[n].condition == "C") & (fis[n].path == "NEGATIVE_M05") & (fis[n].risk_case == "COMPOUND")].groupby("policy").interest_overlay_delta.sum() for n in ("candidate", "RATE1", "RATE2")}
ok = all(abs(tot_delta["RATE2"][p]) > abs(tot_delta["RATE1"][p]) > abs(tot_delta["candidate"][p]) for p in ("SQ", "F"))
check("V07c_interest_overlay_delta_magnitude_candidate_lt_RATE1_lt_RATE2_for_SQ_F", ok, {n: {p: round(float(v), 3) for p, v in t.items()} for n, t in tot_delta.items()})
check("V07c2_interest_overlay_delta_nonzero_in_candidate_is_dynamic_interest_on_own_stocks_not_a_rate_shift", True,
      "candidate has rate shift 0; its overlay delta reflects interest on the overlay's own (cap-limited) opening stock vs the fixed GFS stock", level="INFO")
sur = {n: fis[n][fis[n].scope == "CENTRAL"].net_redemption.sum() for n in ("candidate", "REDEEM", "SPLIT", "ASSETS")}
check("V07d_surplus_disposition_changes_only_redeem_or_assets", sur["candidate"] <= 1e-9 and sur["REDEEM"] > 0 and sur["SPLIT"] > 0, sur)
base_bg = ann["candidate"][(ann["candidate"].condition == "C") & (ann["candidate"].path == "NEGATIVE_M05") & (ann["candidate"].risk_case == "BACKGROUND")].set_index(K).real_gdp_trn
dev = 0.0
for n in ("REDEEM", "SPLIT", "ASSETS", "RATE1", "RATE2", "CAPOFF", "OFF_FIXED", "REF_FY19", "REF_FY20", "REF_FY21", "GDP_LINK", "MULT17", "R1", "LAG"):
    s_ = ann[n][ann[n].risk_case == "BACKGROUND"].set_index(K).real_gdp_trn
    ref = base_bg.reindex([("candidate",) + t[1:] for t in s_.index]).to_numpy()
    dev = max(dev, float(np.abs(s_.to_numpy() - ref).max()))
check("V07e_BACKGROUND_real_gdp_independent_of_fiscal_frame_rate_surplus_timing", dev < 1e-9, dev)

# V08 independently recomputed Stage_B summary (cumulative loss / backlog / binding years / recovery year) vs Summary_candidate.csv and Stage_B/Report.md table
S = pd.read_csv(SRC / "Summary_candidate.csv")
mine = pd.read_csv(OUT / "Series_Status.csv")
mm = S.merge(mine, on=["scenario", "condition", "path", "risk_case", "policy"])
dl = (mm.cumulative_gdp_loss_vs_background - mm.cumulative_real_gdp_loss_vs_bg).abs().max()
check("V08a_cumulative_loss_independent_equals_runner_summary", dl < 1e-6, dl)
check("V08b_backlog_2055_and_binding_years_equal", (mm.backlog_2055_x - mm.backlog_2055_y).abs().max() < 1e-8 and (mm.funding_binding_years_x - mm.funding_binding_years_y).abs().max() == 0)
ry = mm.recovery_year.fillna(-1).astype(int).to_numpy(); rm = mm.recovery_year_independent.fillna(-1).astype(int).to_numpy()
check("V08c_recovery_year_equal", (ry == rm).all(), int((ry != rm).sum()))
rep = git(PIN, BASE + "Stage_B/Report.md").decode()
okrep = True
for r in S[(S.risk_case == "COMPOUND")].itertuples():
    line = f"| {r.condition} | {r.path} | {r.policy} | {r.real_gdp_2055:.3f} | {r.cumulative_gdp_loss_vs_background:.3f} |"
    okrep &= line in rep
check("V08d_Stage_B_Report_md_compound_table_reproduced_from_files", okrep)

# V09 convergence flag structure
conv = []
for s, df in ann.items():
    for key, d in df.groupby(["condition", "path", "risk_case", "policy"]):
        v = d.resolution_converged.astype(str).str.lower().isin(["true", "1", "1.0"])
        if not v.all():
            conv.append((s, *key, int((~v).sum()), int(d.resolution_iterations.max()), bool(v.sum() == 0)))
val = json.loads((SRC / "Validation.json").read_text())
check("V09a_nonconverged_keys_equal_series_flagged_x_30_years", len(val["nonconverged_keys"]) == 30 * len(conv) == 270, f"{len(conv)} series")
check("V09b_flag_is_series_level_uniform_across_30_years", all(c[5] == 30 and c[7] and c[6] == 6 for c in conv), "every flagged series has all 30 years flagged and iterations_max=6 (the cap)")
check("V09c_nonconverged_series_list", True, conv, level="INFO")
cand = ann["candidate"]
nc_cand = cand[~cand.resolution_converged.astype(str).str.lower().isin(["true", "1", "1.0"])].groupby(["condition", "path", "risk_case", "policy"]).size()
check("V09d_candidate_nonconverged_exactly_A_NEGATIVE_M05_F_NANKAI_and_COMPOUND", sorted(nc_cand.index) == [("A", "NEGATIVE_M05", "COMPOUND", "F"), ("A", "NEGATIVE_M05", "NANKAI", "F")], list(nc_cand.index))

# V10 M20 official reference file
m20 = pd.read_csv("/dev/stdin") if False else None
import io
m20 = pd.read_csv(io.BytesIO(git("8641866a9012ed76ba093542a41b0cc4a2e6009c", "handoff/chatgpt-m20-formal-baseline-adoption-20261202/Candidate/engine/baselines/f-sq-n3-20261130/evidence/Replayed_Main_Annual.csv")))
check("V10a_M20_reference_270_rows_3_conditions_GG_only", len(m20) == 270 and sorted(m20.condition.unique()) == ["A", "C", "D"] and m20.scope.unique().tolist() == ["GENERAL_GOVERNMENT"], m20.price_risk_condition.unique().tolist())
y26 = cand[(cand.year == 2026) & (cand.risk_case == "BACKGROUND")]
m26 = m20[m20.year == 2026]
dgdp = max(abs(r.real_gdp_trn - m26[(m26.condition == r.condition) & (m26.policy == r.policy)].real_gdp_trn.iloc[0]) for r in y26.itertuples())
check("V10b_year2026_initial_state_equals_M20_real_gdp", dgdp < 1e-9, dgdp)
chk13 = (cand[cand.risk_case == "BACKGROUND"].real_gdp_trn_minus_m20_formal_reference.abs() > 1e-9).any() if "real_gdp_trn_minus_m20_formal_reference" in cand else None
check("V10c_runner_m20_difference_columns_compare_different_paths_after_2026", bool(chk13), "integrated paths (NEGATIVE_M05/BASE_1PCT) are not the M20 C/P2 or D/P2 paths; differences are path+model mixed", level="INFO")

# V11 UI.csv equals Annual fields
ui = pd.read_csv(SRC / "UI.csv").set_index(K)
aa = pd.concat(ann.values()).set_index(K)
cols = [c for c in ui.columns if c in aa.columns]
check("V11_UI_csv_equals_annual_fields", all(np.nanmax(np.abs(ui[c].astype(float).to_numpy() - aa[c].reindex(ui.index).astype(float).to_numpy())) < 1e-9 for c in cols) and len(ui) == 4320, cols)

(OUT / "Verification_Integrated.json").write_text(json.dumps(dict(fixed_commit=PIN, checks=checks, n_fail=sum(c["status"] == "FAIL" for c in checks.values()), n_pass=sum(c["status"] == "PASS" for c in checks.values()), n_info=sum(c["status"] == "INFO" for c in checks.values())), indent=1, default=str))
for n, c in checks.items():
    print(f'{c["status"]:5} {n} {c["detail"][:140] if c["status"] != "PASS" else ""}')
sys.exit(1 if any(c["status"] == "FAIL" for c in checks.values()) else 0)
