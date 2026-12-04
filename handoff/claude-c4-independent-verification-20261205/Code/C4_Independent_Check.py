"""C4 limited independent verification: numeric comparison and path explanation (DRAFT, non-canonical).
Reads only fixed deliverables (Work 10e49fda deliver files, Colab 7c519ca6 gfs intermediates) and the independent
rebuild outputs of Independent_Rebuild.py. Imports no C4 Work code.
usage: python3 -I C4_Independent_Check.py WORK_DIR COLAB_RESULTS_DIR IND_DIR IND2_DIR SENS_OUT OUTDIR
"""
import csv, json, math, sys, hashlib
from pathlib import Path
from collections import defaultdict
W, CG, IND, IND2, SENS, OUT = (Path(a) for a in sys.argv[1:7]); OUT.mkdir(parents=True, exist_ok=True)
PATHS = ["BASE_1PCT", "DECLINE_1_06_03", "STAGNATION_0", "NEGATIVE_M05"]; SHORT = dict(NEGATIVE_M05="NEG", BASE_1PCT="BASE_1PCT", DECLINE_1_06_03="DECLINE_1_06_03", STAGNATION_0="STAGNATION_0")
MODES = ["OFF", "INCOME", "WAGE", "BOTH"]
checks = []
def chk(cid, desc, ok, val="", tol=""):
    checks.append(dict(id=cid, description=desc, result="PASS" if ok else "FAIL", value=val, tolerance=tol))
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def wcsv(name, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        fn = list(dict.fromkeys(k for r in rows for k in r)); w = csv.DictWriter(f, fieldnames=fn, restval="", lineterminator="\n"); w.writeheader(); w.writerows(rows)

# ---------- load Work annual
A = {}
for p in PATHS:
    for r in csv.DictReader(open(W / f"C4_Annual_{p}.csv")):
        A[r["condition"], p, r["policy"], r["mode"], int(r["year"])] = r
f = lambda r, k: float(r[k]) if r[k] not in ("", "N/A") else None
chk("C01", "Work annual rows: 4 paths x 360 rows", sum(1 for _ in A) == 1440, len(A))

# ---------- B: Work vs Colab (deliver files byte-equal) and SHA256SUMS
COL = CG / "deliver"; same = []
for fn in ["C4_Annual_BASE_1PCT.csv", "C4_Annual_DECLINE_1_06_03.csv", "C4_Annual_NEGATIVE_M05.csv", "C4_Annual_STAGNATION_0.csv", "C4_Base_Comparison.csv", "C4_C5_Decomposition.csv", "C4_C5_Traces_A.json", "C4_C5_Traces_C.json", "C4_Comparison.html", "C4_Interaction.csv", "C4_Verification.json"]:
    same.append(dict(file=fn, work_sha256=sha(W / fn), colab_sha256=sha(COL / fn), identical=sha(W / fn) == sha(COL / fn)))
wcsv("Work_vs_Colab_Bytes.csv", same); chk("C02", "Work vs Colab deliver files byte-identical (11)", all(x["identical"] for x in same), sum(x["identical"] for x in same))
sums = {l.split()[1]: l.split()[0] for l in open(W / "SHA256SUMS.txt") if l.strip()}
bad = [k for k, v in sums.items() if (W / k).exists() and sha(W / k) != v]
chk("C03", "Work SHA256SUMS.txt matches all listed files", not bad and len(sums) >= 17, len(sums))

# ---------- C: delta columns recomputed from levels
mx = 0.0
for (c, p, pol, m, y), r in A.items():
    if pol != "N3" or m == "OFF": continue
    o = A[c, p, pol, "OFF", y]
    for lev, dl in [("real_gdp_trn", "delta_real_gdp_trn"), ("nominal_gdp_trn", "delta_nominal_gdp_trn"), ("nominal_wage_proxy_man", "delta_nominal_wage_proxy_man"),
                    ("consumption_real_trn", "delta_consumption_real_trn"), ("investment_real_trn", "delta_investment_real_trn"), ("tax_revenue_trn", "delta_tax_revenue_trn"),
                    ("pb", "delta_pb"), ("balance", "delta_balance"), ("conditional_debt", "delta_conditional_debt"), ("net_interest", "delta_net_interest"),
                    ("household_resource_nominal_trn", "delta_household_resource_nominal_trn")]:
        mx = max(mx, abs(f(r, lev) - f(o, lev) - f(r, dl)))
chk("C04", "delta_* columns equal level(mode)-level(OFF) for N3 (all 1080 N3 non-OFF rows)", mx < 1e-9, mx, "1e-9")
mx = 0.0
for k, r in A.items():
    mx = max(mx, abs(sum(f(r, t) for t in ("income_tax", "corporate_tax", "consumption_tax", "other_tax")) - f(r, "tax_revenue_trn")))
chk("C05", "tax_revenue_trn = income+corporate+consumption+other tax (all rows)", mx < 1e-9, mx, "1e-9")
mx = max(abs(f(r, "pb") - f(r, "balance") - f(r, "net_interest")) for r in A.values() if r["balance"] != "")
chk("C06", "pb - balance = net interest (all rows, actual-boundary columns)", mx < 1e-6, mx, "1e-6")

# ---------- D: index definitions
def gpath(p): return {"BASE_1PCT": [.01] * 30, "STAGNATION_0": [0.] * 30, "NEGATIVE_M05": [-.005] * 30,
                      "DECLINE_1_06_03": [.01] * 9 + [.006] * 10 + [.003] * 11}[p]
rows = []
for p in PATHS:
    cum = 1.0; cb = 1.0; idxC = []
    for i in range(30):
        if i: cum *= 1 + gpath(p)[i]; cb *= 1.01
        idxC.append(cum / cb)
    for y in (2035, 2045, 2055):
        r = A["C", p, "N3", "OFF", y]; rows.append(dict(path=p, year=y, index_work=f(r, "real_index"), index_closed_form=idxC[y - 2026], abs_diff=abs(f(r, "real_index") - idxC[y - 2026])))
    chk(f"D01_{p}", f"condition C real_index equals prod(1+g)/1.01^n (all 30 yrs)", max(abs(f(A['C', p, 'N3', 'OFF', 2026 + i], 'real_index') - idxC[i]) for i in range(30)) < 1e-12, "", "1e-12")
wcsv("Index_Closed_Form.csv", rows)
# A condition index vs independent coreY ratio from own rebuild
for p in PATHS:
    d = json.load(open(IND / f"{'C' if False else 'A'}_{SHORT[p]}" / f"ind_A_{p}.json"))
    mx = max(abs(a - f(A["A", p, "N3", "OFF", 2026 + i], "real_index")) for i, a in enumerate(d["index"]))
    chk(f"D02_{p}", "condition A real_index equals independent SQ coreY ratio (own rebuild)", mx < 1e-9, mx, "1e-9")

# ---------- E: independent rebuild vs Work (all years, all modes, 8 cond-path)
cmp_rows = []; worst = defaultdict(float)
MAP = [("real_GDP_trn", "real_gdp_trn"), ("nominal_GDP_trn", "nominal_gdp_trn"), ("consumption_real_trn", "consumption_real_trn"),
       ("household_resource_DI_proxy_trn", "household_resource_nominal_trn"), ("policy_tax_delta_trn", "policy_tax"), ("labor_gross_base_trn", "labor_base")]
for c in "AC":
    for p in PATHS:
        d = json.load(open(IND / f"{c}_{SHORT[p]}" / f"ind_{c}_{p}.json"))
        for m in MODES:
            mxs = {}
            for a, b in MAP:
                mxs[b] = max(abs(d["res"][m][i][a] - f(A[c, p, "N3", m, 2026 + i], b)) for i in range(30))
            if m in ("WAGE", "BOTH"):
                mxs["nominal_wage_proxy_man"] = max(abs(d["res"][m][i]["ind_wage_proxy_man"] - f(A[c, p, "N3", m, 2026 + i], "nominal_wage_proxy_man")) for i in range(30))
            cmp_rows.append(dict(condition=c, path=p, mode=m, **{"maxdiff_" + k: v for k, v in mxs.items()}))
            for k, v in mxs.items(): worst[k] = max(worst[k], v)
wcsv("Rebuild_vs_Work_MaxDiff.csv", cmp_rows)
for k, v in worst.items(): chk("E_" + k, f"own rebuild vs Work, max abs diff over 2 cond x 4 paths x 4 modes x 30 yrs: {k}", v < 1e-6, v, "1e-6")

# ---------- F: previous diagnostic difference (0.116783...)
old = []
for c in "AC":
    for p in PATHS:
        d = json.load(open(IND / f"{c}_{SHORT[p]}" / f"ind_{c}_{p}.json"))
        prev = json.load(open(SENS.parent / "diag" / f"{c}_{p}_INCOME_INDEXED.json"))
        for y in (2040, 2055):
            i = y - 2026; w = f(A[c, p, "N3", "INCOME", y], "real_gdp_trn")
            old.append(dict(condition=c, path=p, year=y, work_income_real=w, claude_0311d99e_diag_real=prev["real"][i], diff_work_minus_prev=w - prev["real"][i],
                            rebuild_income_prem_cancelled=d["res"]["INCOME_PREM"][i]["real_GDP_trn"], rebuild_income_premium_scaled=d["res"]["INCOME_OLD"][i]["real_GDP_trn"],
                            rebuild_premium_scaled_minus_prev=d["res"]["INCOME_OLD"][i]["real_GDP_trn"] - prev["real"][i]))
wcsv("Prior_Diagnostic_Difference.csv", old)
r55 = [x for x in old if x["condition"] == "A" and x["path"] == "NEGATIVE_M05" and x["year"] == 2055][0]
chk("F01", "prior-diagnostic max difference 0.11678348203184896 reproduced (A, -0.5%, 2055)", abs(r55["diff_work_minus_prev"] - 0.11678348203184896) < 1e-9, r55["diff_work_minus_prev"], "1e-9")
chk("F02", "own rebuild with premium also scaled reproduces the prior diagnostic (|diff| small)", max(abs(x["rebuild_premium_scaled_minus_prev"]) for x in old) < 1e-6, max(abs(x["rebuild_premium_scaled_minus_prev"]) for x in old), "1e-6")

# ---------- G: income multiplier identity (condition C)
rows = []
for p in PATHS:
    for y in (2030, 2040, 2055):
        r0 = {m: A["C", p, "N3", m, y] for m in MODES}; i = y - 2026
        idx = f(r0["OFF"], "real_index"); idx_prev = f(A["C", p, "N3", "OFF", y - 1], "real_index")
        lag = {m: f(r0[m], "wage_lag") for m in MODES}
        pred = dict(INCOME=idx * lag["INCOME"] / lag["OFF"], WAGE=lag["WAGE"] / lag["OFF"], BOTH=(idx / idx_prev) * lag["BOTH"] / lag["OFF"])
        for m in ("INCOME", "WAGE", "BOTH"):
            obs = f(r0[m], "gross_income") / f(r0["OFF"], "gross_income")
            rows.append(dict(path=p, year=y, mode=m, observed_gross_income_ratio=obs, predicted_multiplier=pred[m], abs_diff=abs(obs - pred[m]), income_index=idx, lagged_wage_factor=lag[m], lagged_wage_factor_OFF=lag["OFF"]))
wcsv("Income_Multiplier_Identity_C.csv", rows)
chk("G01", "condition C: gross_income(mode)/gross_income(OFF) = predicted income multiplier (INCOME idx*lag/lagOFF; WAGE lag/lagOFF; BOTH idx_t/idx_t-1*lag/lagOFF)", max(x["abs_diff"] for x in rows if x["year"] > 2026) < 1e-6, max(x["abs_diff"] for x in rows), "1e-6")

# ---------- H: README 2055 table and path decomposition (C, -0.5%)
P = "NEGATIVE_M05"; rows = []
for pol, m in [("SQ", "OFF"), ("F", "OFF")] + [("N3", x) for x in MODES]:
    r = A["C", P, pol, m, 2055]; o = A["C", P, pol, "OFF", 2055]
    rows.append(dict(policy=pol, mode=m, real_gdp=f(r, "real_gdp_trn"), d_real_gdp=f(r, "real_gdp_trn") - f(o, "real_gdp_trn"), d_nominal_gdp=f(r, "nominal_gdp_trn") - f(o, "nominal_gdp_trn"),
                     d_consumption=f(r, "consumption_real_trn") - f(o, "consumption_real_trn"), d_common_tax=f(r, "tax_revenue_trn") - f(o, "tax_revenue_trn"),
                     d_pb=f(r, "pb") - f(o, "pb"), d_conditional_debt=f(r, "conditional_debt") - f(o, "conditional_debt"),
                     d_income_tax=f(r, "income_tax") - f(o, "income_tax"), d_corporate_tax=f(r, "corporate_tax") - f(o, "corporate_tax"), d_consumption_tax=f(r, "consumption_tax") - f(o, "consumption_tax"),
                     d_policy_tax=(f(r, "policy_tax") - f(o, "policy_tax")) if r["policy_tax"] != "" else None, d_gross_income=(f(r, "gross_income") - f(o, "gross_income")) if r["gross_income"] != "" else None,
                     d_household_resource=f(r, "household_resource_nominal_trn") - f(o, "household_resource_nominal_trn"), nominal_wage_proxy=f(r, "nominal_wage_proxy_man"),
                     d_nominal_wage_proxy=f(r, "nominal_wage_proxy_man") - f(o, "nominal_wage_proxy_man")))
wcsv("C_NEG_2055_Mode_Table.csv", rows)
b = [x for x in rows if x["mode"] == "BOTH"][0]
for k, v in dict(d_real_gdp=12.016, d_nominal_gdp=23.156, d_common_tax=-28.666, d_pb=-26.087, d_conditional_debt=2.775, d_nominal_wage_proxy=-250.203).items():
    chk(f"H01_{k}", f"README 2055 C/-0.5%/BOTH value {k} = {v}", abs(b[k] - v) < 6e-4, b[k], "6e-4")

# ---------- I: interaction (C and A)
rows = []
for c in "AC":
    for p in PATHS:
        for y in (2040, 2055):
            o = A[c, p, "N3", "OFF", y]
            for k in ("real_gdp_trn", "nominal_gdp_trn", "consumption_real_trn", "tax_revenue_trn", "pb", "conditional_debt", "household_resource_nominal_trn", "policy_tax", "gross_income"):
                di, dw, db = [f(A[c, p, "N3", m, y], k) - f(o, k) for m in ("INCOME", "WAGE", "BOTH")]
                rows.append(dict(condition=c, path=p, year=y, metric=k, d_income=di, d_wage=dw, d_both=db, sum_income_wage=di + dw, interaction=db - di - dw,
                                 both_over_income=(db / di if di else None), both_over_wage=(db / dw if dw else None)))
wcsv("Interaction_Decomposition.csv", rows)
x = [r for r in rows if r["condition"] == "C" and r["path"] == P and r["year"] == 2055]
chk("I01", "C/-0.5%/2055 BOTH - (INCOME+WAGE) real GDP = -13.693 (README)", abs([r for r in x if r["metric"] == "real_gdp_trn"][0]["interaction"] + 13.693) < 1e-3, [r for r in x if r["metric"] == "real_gdp_trn"][0]["interaction"], "1e-3")

# ---------- J: wage proxy definition
sq = json.load(open(SENS / f"C_{P}" / "common_n3.json"))[0]
prod = [r["coreY"] / r["labor"] for r in sq]; rows = []
for p in PATHS:
    s = json.load(open(SENS / f"C_{p}" / "common_n3.json"))[0]; pr = [r["coreY"] / r["labor"] for r in s]
    for y in (2035, 2045, 2055):
        i = y - 2026
        w_off = f(A["C", p, "N3", "OFF", y], "nominal_wage_proxy_man"); w_both = f(A["C", p, "N3", "BOTH", y], "nominal_wage_proxy_man"); w_w = f(A["C", p, "N3", "WAGE", y], "nominal_wage_proxy_man")
        price = f(A["C", p, "N3", "OFF", y], "nominal_gdp_trn") / f(A["C", p, "N3", "OFF", y], "real_gdp_trn")
        w0 = f(A["C", p, "N3", "OFF", 2026], "nominal_wage_proxy_man")
        rows.append(dict(path=p, year=y, wage_OFF=w_off, wage_WAGE=w_w, wage_BOTH=w_both, d_wage_BOTH=w_both - w_off, wage_2026=w0, ratio_BOTH_over_OFF=w_both / w_off, c4_real_index=f(A["C", p, "N3", "OFF", y], "real_index"),
                         OFF_wage_over_2026_wage=w_off / w0, SQ_core_output_per_worker_vs_2026=pr[i] / pr[0], implied_real_wage_vs_2026_OFF=(w_off / w0) / (price / (f(A["C", p, "N3", "OFF", 2026], "nominal_gdp_trn") / f(A["C", p, "N3", "OFF", 2026], "real_gdp_trn"))),
                         implied_real_wage_vs_2026_BOTH=(w_both / w0) / (price / (f(A["C", p, "N3", "OFF", 2026], "nominal_gdp_trn") / f(A["C", p, "N3", "OFF", 2026], "real_gdp_trn")))))
wcsv("Wage_Proxy_Definition_Table.csv", rows)

# ---------- K: GFS stock-flow (Colab intermediates), C / NEG, N3 OFF vs BOTH / INCOME / WAGE
def load(d, name):
    return {(r["condition"], int(r["year"]), r["scope"]): r for r in csv.DictReader(open(CG / "gfs" / d / name))}
rows = []; flows = {}
for m in MODES:
    d = f"{P}_{m}_N3"; flows[m] = (load(d, "Annual.csv"), load(d, "Stock_Flow_Bridge.csv"))
GG = "GENERAL_GOVERNMENT"
for m in ("INCOME", "WAGE", "BOTH"):
    cum_bal = cum_dbal_def = cum_dbal_sur = 0.0; cumpb = 0.0
    for y in range(2026, 2056):
        a1, s1 = flows[m]; a0, s0 = flows["OFF"]
        dpb = f(a1["C", y, GG], "pb") - f(a0["C", y, GG], "pb"); dbal = f(a1["C", y, GG], "conditional_balance") - f(a0["C", y, GG], "conditional_balance")
        ddebt = f(s1["C", y, "CENTRAL"], "conditional_debt") - f(s0["C", y, "CENTRAL"], "conditional_debt")
        niss = f(s1["C", y, "CENTRAL"], "conditional_net_issuance") - f(s0["C", y, "CENTRAL"], "conditional_net_issuance")
        bal1 = f(s1["C", y, "CENTRAL"], "conditional_balance"); bal0 = f(s0["C", y, "CENTRAL"], "conditional_balance")
        cum_bal += dbal; cumpb += dpb
        rows.append(dict(mode=m, year=y, d_pb_gg=dpb, d_cond_balance_gg=dbal, cum_d_cond_balance_gg=cum_bal, cum_d_pb_gg=cumpb, central_cond_balance_OFF=bal0, central_cond_balance_mode=bal1,
                         d_central_net_issuance=niss, d_central_cond_debt=ddebt, d_gg_cond_debt=f(a1["C", y, GG], "conditional_debt") - f(a0["C", y, GG], "conditional_debt"),
                         central_accrual_need_OFF=f(s0["C", y, "CENTRAL"], "conditional_accrual_need"), central_accrual_need_mode=f(s1["C", y, "CENTRAL"], "conditional_accrual_need"),
                         central_asset_acquisition_mode=f(s1["C", y, "CENTRAL"], "conditional_asset_acquisition"), d_central_assets=f(s1["C", y, "CENTRAL"], "conditional_assets") - f(s0["C", y, "CENTRAL"], "conditional_assets")))
wcsv("Stock_Flow_Explanation_C_NEG.csv", rows)
for m in ("INCOME", "WAGE", "BOTH"):
    rr = [r for r in rows if r["mode"] == m]
    mx = max(abs(r["d_central_cond_debt"] - sum(q["d_central_net_issuance"] for q in rr if q["year"] <= r["year"])) for r in rr)
    chk(f"K01_{m}", "central conditional debt change = cumulative change in conditional net issuance (stock-flow closes)", mx < 1e-6, mx, "1e-6")
bo = [r for r in rows if r["mode"] == "BOTH"]
sur = sum(r["d_cond_balance_gg"] for r in bo if r["central_cond_balance_OFF"] > 0)
tot = bo[-1]["cum_d_cond_balance_gg"]
chk("K02", "2055 conditional debt delta is explained by deficit-year net issuance only; surplus-year balance changes do not enter debt or assets", abs(bo[-1]["d_central_cond_debt"] - sum(r["d_central_net_issuance"] for r in bo)) < 1e-6 and all(abs(r["central_asset_acquisition_mode"]) < 1e-12 for r in bo), bo[-1]["d_central_cond_debt"])
json.dump(dict(BOTH_cum_delta_cond_balance_gg_2026_2055=tot, BOTH_delta_central_conditional_debt_2055=bo[-1]["d_central_cond_debt"], BOTH_sum_delta_balance_in_OFF_surplus_years=sur,
               BOTH_years_with_net_issuance_change=[r["year"] for r in bo if abs(r["d_central_net_issuance"]) > 1e-12]), open(OUT / "Stock_Flow_Summary.json", "w"), indent=1)

# ---------- L: primary revenue bridge, C/NEG/2055 (Colab)
rows = []
for m in ("INCOME", "WAGE", "BOTH"):
    a1, a0 = flows[m][0], flows["OFF"][0]
    for sc in ("CENTRAL", "LOCAL", "SOCIAL_SECURITY", GG):
        row = dict(mode=m, scope=sc)
        for k in ("income_tax", "corporate_tax", "consumption_tax", "other_tax", "social_contributions", "other_revenue", "transfer_in", "primary_revenue", "payroll", "pension", "medical", "other_benefits", "primary_expenditure", "pb"):
            row["d_" + k] = f(a1["C", 2055, sc], k) - f(a0["C", 2055, sc], k)
        rows.append(row)
wcsv("Primary_Balance_Bridge_C_NEG_2055.csv", rows)
g = [r for r in rows if r["mode"] == "BOTH" and r["scope"] == GG][0]; ss = [r for r in rows if r["mode"] == "BOTH" and r["scope"] == "SOCIAL_SECURITY"][0]
chk("L01", "d_PB(GG) = d_common_tax + d_(SS revenue not in tax columns) - d_primary_expenditure (BOTH, 2055)", abs(g["d_pb"] - ((g["d_income_tax"] + g["d_corporate_tax"] + g["d_consumption_tax"] + g["d_other_tax"]) + ss["d_primary_revenue"] - g["d_primary_expenditure"])) < 1e-6, g["d_pb"], "1e-6")

# ---------- M: C5 decomposition recheck (own rebuild GDP components vs Work C5 CSV, all years, C and A, -0.5%)
dec = {(r["condition"], r["path"], int(r["year"]), r["mode"]): r for r in csv.DictReader(open(W / "C4_C5_Decomposition.csv"))}
mxs = 0.0; mxb = 0.0
for c in "AC":
    d = json.load(open(IND2 / f"{c}_NEG" / f"ind_{c}_{P}.json"))["res"]
    for m in ("INCOME", "WAGE", "BOTH"):
        for i in range(30):
            r = dec[c, P, 2026 + i, m]; a = d[m][i]; o = d["OFF"][i]
            parts = [float(r[k]) for k in ("supply_side_core", "supply_absorbed", "demand_C", "demand_I", "demand_other")]
            mxb = max(mxb, abs(sum(parts) - float(r["total_vs_SQ"])))
            mine = [a["GDP_core_difference_trn"] - o["GDP_core_difference_trn"], a["GDP_supply_difference_trn"] - o["GDP_supply_difference_trn"], a["GDP_C_difference_trn"] - o["GDP_C_difference_trn"],
                    a["GDP_I_difference_trn"] - o["GDP_I_difference_trn"], a["GDP_other_difference_trn"] - o["GDP_other_difference_trn"] + a["GDP_G_domestic_trn"] - o["GDP_G_domestic_trn"] + a["GDP_unmet_difference_trn"] - o["GDP_unmet_difference_trn"]]
            mxs = max(mxs, max(abs(x - y) for x, y in zip(mine, parts)))
chk("M01", "C5 components sum to total (Work CSV, -0.5%, A and C, 3 modes x 30 yrs)", mxb < 1e-9, mxb, "1e-9")
chk("M02", "C5 components (core, absorbed supply, C, I, other) reproduced from own rebuild GDP identity terms (-0.5%, A and C, 3 modes x 30 yrs)", mxs < 1e-9, mxs, "1e-9")
rows = []
for m in ("INCOME", "WAGE", "BOTH"):
    r = dec["C", P, 2055, m]; rows.append(dict(mode=m, **{k: r[k] for k in ("total_vs_SQ", "supply_side_core", "supply_absorbed", "demand_C", "demand_I", "demand_other")}))
wcsv("C5_Decomposition_C_NEG_2055.csv", rows)

# ---------- N: other README claims
d2 = json.load(open(IND2 / f"C_NEG" / f"ind_C_{P}.json"))["res"]
ssrev = {m: [r for r in csv.DictReader(open(OUT / "Primary_Balance_Bridge_C_NEG_2055.csv")) if r["mode"] == m and r["scope"] == "SOCIAL_SECURITY"][0]["d_primary_revenue"] for m in ("INCOME", "WAGE", "BOTH")}
for m in ("INCOME", "WAGE", "BOTH"):
    dc = d2[m][-1]["pension_contribution_trn"] - d2["OFF"][-1]["pension_contribution_trn"]
    chk(f"L02_{m}", "Social-security primary revenue change (not in tax columns) = - change in N3 pension contribution (diversion) in 2055", abs(float(ssrev[m]) + dc) < 2e-3, f"{ssrev[m]} vs {-dc}", "2e-3")
b = A["A", P, "N3", "BOTH", 2055]; c_ = A["C", P, "N3", "BOTH", 2055]
chk("N01", "README: A same path/year partial redemption delta +57.939", abs(f(b, "delta_partial_redemption") - 57.939) < 1e-3, f(b, "delta_partial_redemption"), "1e-3")
chk("N02", "README: C same path/year conditional net interest delta +0.020, partial redemption delta 0", abs(f(c_, "delta_conditional_net_interest") - 0.020) < 1e-3 and abs(f(c_, "delta_partial_redemption")) < 1e-9, f(c_, "delta_conditional_net_interest"), "1e-3")
known = {("C", "SQ"): 672.548, ("C", "F"): 686.428, ("C", "N3"): 627.804}
chk("P01", "BASE_1PCT/C 2055 OFF real GDP equals my earlier independent M20 values (672.548/686.428/627.804)", all(abs(f(A["C", "BASE_1PCT", pol, "OFF", 2055], "real_gdp_trn") - v) < 6e-4 for (c, pol), v in known.items()), "")
bc = list(csv.DictReader(open(W / "C4_Base_Comparison.csv"))); mxbase = max(abs(float(r[k])) for r in bc for k in r if k.endswith("_minus_fixed"))
chk("P02", "BASE_1PCT OFF vs fixed M20 comparison: max |difference| (real, nominal GDP, PB, balance, conditional debt)", mxbase < 1e-9, mxbase, "1e-9")
mxz = max(abs(f(A[c, "BASE_1PCT", "N3", m, y], k) - f(A[c, "BASE_1PCT", "N3", "OFF", y], k)) for c in "AC" for m in ("INCOME", "WAGE", "BOTH") for y in YEARS_ for k in ("real_gdp_trn", "pb", "conditional_debt", "tax_revenue_trn")) if (YEARS_ := range(2026, 2056)) else 0
chk("P03", "unit index (BASE_1PCT): INCOME/WAGE/BOTH equal OFF", mxz < 1e-9, mxz, "1e-9")

# ---------- O: consistent-comparator diagnostic (own variant; diagnostic only)
rows = []
for c in "AC":
    d3 = json.load(open(Path(str(IND2).replace("ind2", "ind3")) / f"{c}_NEG" / f"ind_{c}_{P}.json"))["res"]
    for y in (2040, 2055):
        i = y - 2026; o = A[c, P, "N3", "OFF", y]
        for m in ("INCOME", "WAGE", "BOTH"):
            r = A[c, P, "N3", m, y]; rows.append(dict(condition=c, year=y, variant=m, real_gdp=f(r, "real_gdp_trn"), d_real_gdp=f(r, "real_gdp_trn") - f(o, "real_gdp_trn"), policy_tax=f(r, "policy_tax"), d_policy_tax=f(r, "policy_tax") - f(o, "policy_tax"), source="Work C4"))
        r = d3["INCOME_CONS"][i]; r0 = d3["OFF"][i]
        rows.append(dict(condition=c, year=y, variant="INCOME_CONS (own diagnostic: income and SQ comparator tax both x index)", real_gdp=r["real_GDP_trn"], d_real_gdp=r["real_GDP_trn"] - r0["real_GDP_trn"], policy_tax=r["policy_tax_delta_trn"], d_policy_tax=r["policy_tax_delta_trn"] - r0["policy_tax_delta_trn"], source="own rebuild"))
wcsv("Consistent_Comparator_Diagnostic.csv", rows)

# ---------- Q: all-path summary of BOTH vs OFF (2055)
rows = []
for c in "AC":
    for p in PATHS:
        o = A[c, p, "N3", "OFF", 2055]
        for m in ("INCOME", "WAGE", "BOTH"):
            r = A[c, p, "N3", m, 2055]
            rows.append(dict(condition=c, path=p, mode=m, real_index=f(o, "real_index"), d_real_gdp=f(r, "real_gdp_trn") - f(o, "real_gdp_trn"), d_nominal_gdp=f(r, "nominal_gdp_trn") - f(o, "nominal_gdp_trn"),
                             d_common_tax=f(r, "tax_revenue_trn") - f(o, "tax_revenue_trn"), d_pb=f(r, "pb") - f(o, "pb"), d_conditional_debt=f(r, "conditional_debt") - f(o, "conditional_debt"),
                             d_nominal_wage_proxy=f(r, "nominal_wage_proxy_man") - f(o, "nominal_wage_proxy_man"), d_policy_tax=f(r, "policy_tax") - f(o, "policy_tax")))
wcsv("All_Paths_2055_Summary.csv", rows)
# ---------- R: N3 - SQ gap before/after (SQ and F are not index-linked in C4: OFF only)
rows = []
for c in "AC":
    for p in PATHS:
        sqv = f(A[c, p, "SQ", "OFF", 2055], "real_gdp_trn"); fv = f(A[c, p, "F", "OFF", 2055], "real_gdp_trn")
        for m in MODES:
            n3 = f(A[c, p, "N3", m, 2055], "real_gdp_trn")
            rows.append(dict(condition=c, path=p, n3_mode=m, sq_real_gdp=sqv, f_real_gdp=fv, n3_real_gdp=n3, n3_minus_sq=n3 - sqv, n3_over_sq_minus_1_pct=100 * (n3 / sqv - 1), f_minus_sq=fv - sqv))
wcsv("N3_vs_SQ_Gap_Change_2055.csv", rows)
wcsv("Checks.csv", checks)
print(sum(c["result"] == "PASS" for c in checks), "PASS,", sum(c["result"] == "FAIL" for c in checks), "FAIL of", len(checks))
for c in checks:
    if c["result"] == "FAIL": print("FAIL", c)
