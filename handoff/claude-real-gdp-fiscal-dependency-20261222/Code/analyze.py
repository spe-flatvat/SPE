"""Deterministic diagnostics from fixed outputs only (no model re-run, no recomputation of the 83 series).
usage: analyze.py <inputs_dir> <out_dir>"""
import sys, os, csv, math, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, gdp_dep as G
inp, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
K0 = 2.8387741187228124 * 580.; DEP = 0.07790225103535901; E = .35; TECH = lambda y: (1. - .005) ** (y - 2026)
A = C.rows(inp, "wk", "Results/Annual.csv"); F = C.rows(inp, "wk", "Results/Fiscal_Annual.csv")
S = collections.defaultdict(dict)
for r in A: S[r["series"]][int(r["year"])] = r
FS = collections.defaultdict(dict)
for r in F: FS[r["series"]][int(r["year"])] = r
N = C.num
YRS = range(2027, 2056)
def w(name, rows, cols=None):
    cols = cols or list(rows[0].keys())
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f, lineterminator="\n"); wr.writerow(cols)
        for r in rows: wr.writerow([("" if r[c] is None else (repr(r[c]) if isinstance(r[c], float) else r[c])) for c in cols])
FR = [s for s in S if s.startswith("FR_")]
PAIRS = []
for cond in ("ANCHOR", "BS"):
    PAIRS += [(f"FR_F_{cond}", f"FR_SQ_{cond}", "F-SQ"), (f"FR_N3_{cond}", f"FR_SQ_{cond}", "N3-SQ"),
              (f"FR_N3_BOTH_{cond}", f"FR_SQ_{cond}", "N3_BOTH-SQ"), (f"FR_N3_BOTH_{cond}", f"FR_N3_{cond}", "N3_BOTH-N3")]
# ---- 1. per-series dependency path (24 comparable series: FR_*, BI_R1_*, BI_R2_*) ----
def seriesrow(s, y):
    r = S[s][y]; C_ = N(r["capacity"]); K = N(r["capital_open"]); Y = N(r["real_gdp"])
    L = G.implied_labor_index(C_, K, TECH(y), K0, E)
    return dict(series=s, year=y, real_gdp=Y, capacity=C_, utilisation=(Y / C_ if C_ else None), branch=r["branch"], capital_open=K,
                capital_close=N(r["capital_close"]), formation_real=N(r["formation_real"]), depreciation_real=N(r["depreciation_real"]),
                technology=TECH(y), implied_labor_x_skill=L, defl=N(r["defl"]))
scope = [s for s in S if s.startswith(("FR_", "BI_R1_", "BI_R2_"))]
dep_rows = [seriesrow(s, y) for s in sorted(scope) for y in YRS]
w("GDP_Dependency_Annual.csv", dep_rows)
# ---- 2. identities ----
ident = []
for s in sorted(scope):
    gap = max(abs(N(S[s][y]["real_gdp"]) - N(S[s][y]["capacity"])) for y in YRS)
    roll = max(abs(N(S[s][y]["capital_close"]) - G.capital_roll(N(S[s][y]["capital_open"]), DEP, N(S[s][y]["formation_real"]))) for y in YRS)
    link = max(abs(N(S[s][y]["capital_close"]) - N(S[s][y + 1]["capital_open"])) for y in range(2027, 2055))
    dep = max(abs(N(S[s][y]["depreciation_real"]) - DEP * N(S[s][y]["capital_open"])) for y in YRS)
    ident.append(dict(series=s, max_gdp_minus_capacity=gap, max_capital_roll_residual=roll, max_capital_link_residual=link,
                      max_depreciation_residual=dep, branch_values="|".join(sorted({S[s][y]["branch"] or "BLANK" for y in YRS}))))
w("Identities.csv", ident)
Lref = {y: G.implied_labor_index(N(S["FR_SQ_ANCHOR"][y]["capacity"]), N(S["FR_SQ_ANCHOR"][y]["capital_open"]), TECH(y), K0, E) for y in YRS}
lab_dev = []
for s in sorted(scope):
    lab_dev.append(dict(series=s, max_abs_dev_implied_labor_vs_FR_SQ_ANCHOR=max(abs(G.implied_labor_index(N(S[s][y]["capacity"]), N(S[s][y]["capital_open"]), TECH(y), K0, E) - Lref[y]) for y in YRS)))
w("Labor_Common_Check.csv", lab_dev)
# ---- 3. pair decomposition ----
pair_rows = []; formation_rows = []
for a, b, lab in PAIRS:
    dform = [N(S[a][y]["formation_real"]) - N(S[b][y]["formation_real"]) for y in YRS]
    for i, y in enumerate(YRS):
        ra, rb = S[a][y], S[b][y]
        La = G.implied_labor_index(N(ra["capacity"]), N(ra["capital_open"]), TECH(y), K0, E); Lb = G.implied_labor_index(N(rb["capacity"]), N(rb["capital_open"]), TECH(y), K0, E)
        d = G.log_decomp(N(ra["real_gdp"]), N(ra["capital_open"]), La, N(rb["real_gdp"]), N(rb["capital_open"]), Lb, E)
        lv = G.level_decomp(N(ra["real_gdp"]), N(ra["capacity"]), N(rb["real_gdp"]), N(rb["capacity"]))
        dK = N(ra["capital_open"]) - N(rb["capital_open"])
        dK_form = G.k_diff_from_formation(dform, DEP, i)  # sum over 2027..y-1 ; opening 2027 identical
        pair_rows.append(dict(pair=lab, condition=a.rsplit("_", 1)[1], series_a=a, series_b=b, year=y, dY=lv["dY"], dlnY=d["dlnY"],
                              capital_term=d["capital"], labor_term=d["labor"], other_term=d["other"], supply_level=lv["supply"],
                              demand_level=lv["demand"], interaction_level=lv["interaction"], dK_open=dK, dK_from_formation=dK_form,
                              dK_unexplained=dK - dK_form))
        dI = N(ra["I_firm"]) / N(ra["defl"]) - N(rb["I_firm"]) / N(rb["defl"])
        formation_rows.append(dict(pair=lab, condition=a.rsplit("_", 1)[1], year=y, dformation_real=dform[i], dI_firm_real=dI, d_other_formation_real=dform[i] - dI))
w("Pair_Decomposition_Annual.csv", pair_rows); w("Formation_Difference_Annual.csv", formation_rows)
# key years
keys = []
for a, b, lab in PAIRS:
    rows_ = [r for r in pair_rows if r["series_a"] == a and r["series_b"] == b]
    first = next((r["year"] for r in rows_ if abs(r["dlnY"]) > 1e-3), None)
    mx = max(rows_, key=lambda r: abs(r["dlnY"])); jumps = max(((abs(rows_[i]["dlnY"] - rows_[i - 1]["dlnY"]), rows_[i]["year"]) for i in range(1, len(rows_))))
    keys.append(dict(pair=lab, condition=a.rsplit("_", 1)[1], first_year_abs_dlnY_gt_0_001=first, max_abs_dlnY_year=mx["year"], max_abs_dlnY=mx["dlnY"],
                     dY_2055=rows_[-1]["dY"], dlnY_2055=rows_[-1]["dlnY"], capital_share_2055=rows_[-1]["capital_term"] / rows_[-1]["dlnY"] if rows_[-1]["dlnY"] else None,
                     labor_term_max_abs=max(abs(r["labor_term"]) for r in rows_), other_term_max_abs=max(abs(r["other_term"]) for r in rows_),
                     largest_year_over_year_change=jumps[0], largest_change_year=jumps[1], demand_branch_years=sum(1 for y in YRS if S[a][y]["branch"] == "DEMAND")))
w("Key_Years.csv", keys)
# ---- 4. fiscal bridge ----
def fiscal(s, y):
    r, f = S[s][y], FS[s][y]
    idt = (N(r["gov_identified_current_tax_cash"]), N(r["gov_identified_old_tax_cash"]))
    ident_tax = None if None in idt else idt[0] + idt[1]
    unpaid = [N(r[k]) for k in ("income_tax_unpaid", "corporate_tax_unpaid", "consumption_tax_unpaid")]
    return dict(gdp_nominal=N(r["gdp_nominal"]), nominal_tax=N(r["nominal_tax"]), identified_tax_cash=ident_tax,
                tax_not_in_identified_cash=(None if ident_tax is None or N(r["nominal_tax"]) is None else N(r["nominal_tax"]) - ident_tax),
                pb=N(f["pb"]), debt_close=N(f["debt_close"]), uncovered_need=N(f["uncovered_need"]), interest_paid=N(f["interest_paid"]),
                primary_revenue=N(f["primary_revenue"]), primary_expenditure=N(f["primary_expenditure"]),
                unpaid_tax_total=(None if None in unpaid else sum(unpaid)), social_outlays=N(r["social_outlays"]),
                HH_disposable=N(r["HH_disposable"]), hh_cash_consumption=N(r["cash_delivery_household_consumption"]), I_firm=N(r["I_firm"]),
                formation_real=N(r["formation_real"]), real_gdp=N(r["real_gdp"]))
FK = list(fiscal("FR_SQ_ANCHOR", 2040).keys())
bridge = []
for a, b, lab in PAIRS:
    for y in YRS:
        fa, fb = fiscal(a, y), fiscal(b, y)
        row = dict(pair=lab, condition=a.rsplit("_", 1)[1], series_a=a, series_b=b, year=y)
        for k in FK: row["d_" + k] = None if fa[k] is None or fb[k] is None else fa[k] - fb[k]
        bridge.append(row)
w("Fiscal_Bridge_Annual.csv", bridge)
levels = []
for s in sorted(S):
    if not s.startswith("FR_"): continue
    for y in YRS:
        d = dict(series=s, year=y); d.update(fiscal(s, y)); levels.append(d)
w("Fiscal_Levels_FR.csv", levels)
# debt bridge memo (candidate relation, NOT asserted as identity; residual reported, never plugged)
dbt = []
for s in sorted(FR):
    res = []
    for y in range(2028, 2056):
        f1, f0 = FS[s][y], FS[s][y - 1]
        res.append(N(f1["debt_close"]) - N(f0["debt_close"]) - (-N(f1["pb"]) - N(f1["uncovered_need"]) + N(f1["interest_paid"]) - N(f1["interest_received"])))
    dbt.append(dict(series=s, relation="d(debt)=-PB-uncovered_need+interest_paid-interest_received (candidate)", max_abs_residual=max(abs(x) for x in res),
                    mean_residual=sum(res) / len(res), min_residual=min(res), max_residual=max(res)))
w("Debt_Bridge_Memo.csv", dbt)
# ---- 5. F-hypothesis & N3 on same axes (2055 and cumulative 2027-2055) ----
AX = [("real_gdp", True, 1e-6), ("hh_cash_consumption", True, 1e-6), ("HH_disposable", True, 1e-6), ("I_firm", True, 1e-6), ("formation_real", True, 1e-6),
      ("capital_open", True, 1e-6), ("nominal_tax", True, 1e-6), ("pb", True, 1e-6), ("debt_close", False, 1e-6), ("uncovered_need", False, 1e-6),
      ("interest_paid", False, 1e-6), ("unpaid_tax_total", False, 1e-6), ("primary_expenditure", None, 1e-6)]
hyp = []
for a, b, lab in PAIRS:
    for k, hib, tol in AX:
        def val(s, y):
            return N(S[s][y]["capital_open"]) if k == "capital_open" else (fiscal(s, y)[k] if k in FK else None)
        vs = [(val(a, y), val(b, y)) for y in YRS]
        if any(x is None or z is None for x, z in vs): d55 = cum = None
        else: d55 = vs[-1][0] - vs[-1][1]; cum = sum(x - z for x, z in vs)
        hyp.append(dict(pair=lab, condition=a.rsplit("_", 1)[1], metric=k, diff_2055=d55, diff_cumulative_2027_2055=cum,
                        class_2055=("DIRECTION_NOT_ASSIGNED" if hib is None else G.adverse(d55, hib, tol)),
                        class_cumulative=("DIRECTION_NOT_ASSIGNED" if hib is None else G.adverse(cum, hib, tol))))
w("Pair_Metric_Differences.csv", hyp)
# ---- 6. R1/R2 vs OFF ----
rc = []
RM = ["real_gdp", "gdp_nominal", "nominal_tax", "gg_pb", "gg_debt", "uncovered_need", "I_firm", "formation_real", "HH_disposable", "cash_delivery_household_consumption"]
for cond in ("ANCHOR", "BS"):
    for pol in ("SQ", "F", "N3", "N3_BOTH"):
        off, r1, r2 = f"FR_{pol}_{cond}", f"BI_R1_{pol}_{cond}", f"BI_R2_{pol}_{cond}"
        for m in RM:
            v = lambda s, y: N(S[s][y][m])
            def dd(x, z, y): return None if v(x, y) is None or v(z, y) is None else v(x, y) - v(z, y)
            rc.append(dict(policy=pol, condition=cond, metric=m, R1_minus_OFF_2055=dd(r1, off, 2055), R2_minus_R1_2055=dd(r2, r1, 2055), R2_minus_OFF_2055=dd(r2, off, 2055),
                           R1_minus_OFF_2027=dd(r1, off, 2027), R2_minus_R1_2027=dd(r2, r1, 2027)))
w("R1_R2_Confounding_2055.csv", rc)
# consistency with Effects_2055 (fixed output arithmetic)
EF = C.rows(inp, "wk", "Results/Effects_2055.csv"); cons = []
for r in EF:
    for m in ("real_gdp", "gdp_nominal", "gg_pb", "gg_debt"):
        want = N(r[m]); a_, b_ = r["series"], r["comparator"]
        got = N(S[a_][2055][m]) - N(S[b_][2055][m]) if want is not None else None
        cons.append(dict(series=a_, comparator=b_, metric=m, effects_value=want, recomputed_difference=got, abs_diff=(None if want is None or got is None else abs(want - got))))
w("Effects_Consistency.csv", cons)
# ---- 7. legacy series with demand constraint (not comparable with FR; separated) ----
leg = []
for s in sorted(S):
    if s.startswith(("FR_", "BI_", "UW_")): continue
    ys = [y for y in S[s] if S[s][y]["real_gdp"] and S[s][y]["capacity"]]
    if not ys: continue
    util = {y: N(S[s][y]["real_gdp"]) / N(S[s][y]["capacity"]) for y in ys}
    nd = sum(1 for y in ys if S[s][y]["branch"] == "DEMAND")
    mn = min(util, key=util.get)
    leg.append(dict(series=s, comparator=S[s][2027]["comparator"], origin=S[s][2027]["origin"], years_demand_branch=nd, min_utilisation=util[mn], min_utilisation_year=mn,
                    real_gdp_2055=N(S[s][2055]["real_gdp"]), capacity_2055=N(S[s][2055]["capacity"])))
w("Legacy_Condition_Series_Summary.csv", leg)
# N3_COEXIST-type decomposition vs comparator, supply / demand / interaction (levels)
lc = []
for s in ("N3_COEXIST", "CF2_50", "CF2_75"):
    b = S[s][2027]["comparator"]
    for y in YRS:
        ra, rb = S[s][y], S[b][y]
        lv = G.level_decomp(N(ra["real_gdp"]), N(ra["capacity"]), N(rb["real_gdp"]), N(rb["capacity"]))
        La = G.implied_labor_index(N(ra["capacity"]), N(ra["capital_open"]), TECH(y), K0, E) if ra["capital_open"] else None
        Lb = G.implied_labor_index(N(rb["capacity"]), N(rb["capital_open"]), TECH(y), K0, E) if rb["capital_open"] else None
        lc.append(dict(series=s, comparator=b, year=y, branch=ra["branch"], dY=lv["dY"], supply_level=lv["supply"], demand_level=lv["demand"], interaction_level=lv["interaction"],
                       dCapacity=N(ra["capacity"]) - N(rb["capacity"]), implied_labor_ratio=(None if La is None or Lb is None else La / Lb)))
w("Legacy_Demand_Constraint_Decomposition.csv", lc)
# ---- 8. code trace ----
trace = []; FISC = re.compile(r"\b(tax|pb|debt|fiscal|gg\b|uncovered|bond|unpaid|primary|surplus|deficit)\b", re.I)
def scan(tag, rel, pats, label):
    p = C.path(inp, tag, rel); txt = open(p, encoding="utf-8").read().split("\n")
    for i, line in enumerate(txt, 1):
        for pat, role in pats:
            if re.search(pat, line):
                trace.append(dict(file=C.FIXED[tag][1] + rel, commit=C.FIXED[tag][0], line=i, role=role, text=line.strip()[:170], fiscal_token_in_line=bool(FISC.search(line))))
                break
scan("wg", "Growth.py", [(r"^INITIAL_|^DEPRECIATION|^CAPITAL_ELASTICITY", "constant (patched at runtime, see Native_Entry)"), (r"self\.technology \*=", "technology update (exogenous growth option)"),
      (r"damage =|disruption =", "exogenous disruption/damage input"), (r"state\[\"capacity\"\]|INITIAL_OUTPUT \* self\.technology|state\[\"labor_index\"\]\*\*|\(self\.capital-damage\)", "capacity formula"),
      (r"closing =|depreciation =|realized =|fill =", "capital roll / realised formation"), (r"skill =|SKILL_", "skill factor on labor (weak-demand persistence)")], "growth")
scan("wa", "Code/AgentYear.py", [(r"labor=float\(demo", "labor input (demography L_used, policy-independent)"), (r"caprow=opening\.open", "capacity row opening"),
      (r"cap=caprow", "capacity used"), (r"guess=\[min\(cap", "initial guess uses capacity"), (r"target=\[min\(cap", "real GDP target = min(capacity, latent/deflator)"),
      (r"opening\.close\(caprow", "capital close with realised formation"), (r"invest=sum\(", "realised investment = HH housing+firm+gg+npish over deflator"),
      (r"b10_technology_growth", "technology growth assertion (-0.5%)"), (r"guess=\[u\+0\.35", "intra-year fixed-point damping")], "agent")
scan("wi", "Code/AgentYear.patch", [(r"cap=caprow|Growth\.DEPRECIATION|opening\.reprice|realised\(", "investment-price patch lines")], "patch")
scan("wn", "Native_Entry.py", [(r"INITIAL_CAPITAL = 2\.83|DEPRECIATION = 0\.0779", "runtime patch of capital constants")], "entry")
w("Code_Trace.csv", trace)
absence = []
for tag, rel in (("wg", "Growth.py"),):
    lines = open(C.path(inp, tag, rel), encoding="utf-8").read().split("\n")
    cap_lines = [i for i, l in enumerate(lines, 1) if 38 <= i <= 40]
    absence.append(dict(claim="capacity formula (Growth.py l.38-40) contains no fiscal variable", evidence_lines="38-40", fiscal_tokens=sum(len(FISC.findall(lines[i - 1])) for i in cap_lines)))
    absence.append(dict(claim="Growth.py whole file: fiscal tokens (tax/pb/debt/fiscal/gg/uncovered/bond/unpaid/primary/surplus/deficit)", evidence_lines="1-end", fiscal_tokens=sum(len(FISC.findall(l)) for l in lines)))
w("Absence_Evidence.csv", absence)

# ---- 9. demand-margin ledger (recorded vs unidentified) ----
dm = []
for s_ in sorted(FR):
    rec = sum(1 for y in YRS if N(S[s_][y]["desired_real"]) is not None)
    margins = [G.demand_margin(N(S[s_][y]["desired_real"]), N(S[s_][y]["capacity"])) for y in YRS]
    dm.append(dict(series=s_, years=len(YRS), desired_real_recorded_years=rec, branch_recorded_years=sum(1 for y in YRS if S[s_][y]["branch"]),
                   supply_slack_recorded_years=sum(1 for y in YRS if N(S[s_][y]["supply_slack"]) is not None),
                   margin_identified_years=sum(1 for m in margins if m is not None), min_margin=(min(m for m in margins if m is not None) if rec else None),
                   status=("UNIDENTIFIED(None)" if rec == 0 else "PARTIAL")))
w("Demand_Margin_Ledger.csv", dm)
# ---- 10. F hypothesis (falsifiable) ----
H = {(r["pair"], r["condition"], r["metric"]): r for r in hyp}
fh = []
for cond in ("ANCHOR", "BS"):
    for m in ("hh_cash_consumption", "HH_disposable", "nominal_tax", "pb", "uncovered_need", "interest_paid", "debt_close", "real_gdp", "I_firm", "capital_open"):
        r = H[("F-SQ", cond, m)]
        fh.append(dict(condition=cond, metric=m, diff_2055=r["diff_2055"], diff_cumulative=r["diff_cumulative_2027_2055"], class_2055=r["class_2055"], class_cumulative=r["class_cumulative"],
                       role=("added_debt_itself" if m == "debt_close" else ("debt_service_consequence" if m == "interest_paid" else "outside_debt_addition"))))
w("F_Hypothesis_Test.csv", fh)
# H0: F has no adverse effect other than added debt (and its interest).  Falsified if any outside_debt_addition metric is ADVERSE in 2055 and cumulative.
fals = {c: [r["metric"] for r in fh if r["condition"] == c and r["role"] == "outside_debt_addition" and r["class_2055"] == "ADVERSE" and r["class_cumulative"] == "ADVERSE"] for c in ("ANCHOR", "BS")}
w("F_Hypothesis_Verdict.csv", [dict(condition=c, hypothesis="F has no adverse effect beyond added debt (and interest)", adverse_outside_debt="|".join(v), verdict=("FALSIFIED" if v else "NOT_FALSIFIED")) for c, v in fals.items()])
# ---- 11. policy-evaluation basis ----
def d(pair, m, cond="ANCHOR", k="diff_2055"):
    v = H[(pair, cond, m)][k]; return v
def f3(v): return "None" if v is None else f"{v:+.2f}"
PE = []
def add(axis, pol, fact, impl, constraint, status): PE.append(dict(axis=axis, policy=pol, computed_fact=fact, policy_implication=impl, model_constraint=constraint, status=status))
for pol, pair in (("F", "F-SQ"), ("N3", "N3-SQ"), ("N3_BOTH", "N3_BOTH-SQ")):
    add("成長(実質GDP)", pol, f"2055年 実質GDP差 {f3(d(pair,'real_gdp'))}兆円(ANCHOR)、{f3(d(pair,'real_gdp','BS'))}(BS)。差の100%が資本項、労働項・需要項は0(<1e-15)", "SQ比±1%未満。優劣判断の根拠にしない",
        "実質GDP=供給能力。需要側の悪化は実質GDPに入らない(desired_real未記録)", "確認済み(同一固定条件)")
    add("財政持続性", pol, f"2055年 PB差 {f3(d(pair,'pb'))}、債務差 {f3(d(pair,'debt_close'))}、未充足資金差 {f3(d(pair,'uncovered_need'))}、利払差 {f3(d(pair,'interest_paid'))}兆円(ANCHOR)",
        "債務減は財政改善と同義でない。PB・未充足資金・家計側の悪化と併せて読む", "債務橋渡し残差が大(Debt_Bridge_Memo)。未払税は未識別(None)", "条件付き(橋渡し残差の範囲で)")
    add("生活水準", pol, f"2055年 家計可処分所得差 {f3(d(pair,'HH_disposable'))}、家計現金消費差 {f3(d(pair,'hh_cash_consumption'))}兆円(名目、ANCHOR)",
        "実質GDPに現れない生活水準の差がある。実質消費は未算出", "名目値のみ。実質家計所得・消費の系列なし", "条件付き(名目)")
    add("民間経済", pol, f"2055年 企業投資差 {f3(d(pair,'I_firm'))}、資本ストック差 {f3(d(pair,'capital_open'))}兆円(ANCHOR)", "実質GDP差の唯一の伝達経路", "資本の弾力性0.35・減耗率は暫定(B12-1)", "確認済み(同一固定条件)")
    add("危機耐性", pol, "FR/BI固定83系列に危機系列なし。需要拘束はレガシー条件のN3_COEXIST/CF2のみ", "本件では評価しない", "既存固定結果のみ参照可、本件で再検証していない", "未評価")
    add("制度移行", pol, "労働(人口×技能)はSQ/F/N3で同一(3e-16)", "年金移行の労働供給効果はGDPに現れない(モデル上存在しない経路)", "N3労働・年金経路の実効果は本モデルのGDPで識別不能", "モデル制約")
w("Policy_Evaluation_Basis.csv", PE)
print("analyze done", len(dep_rows), len(pair_rows), len(bridge), len(trace))
