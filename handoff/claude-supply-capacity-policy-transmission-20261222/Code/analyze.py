"""Deterministic diagnostics from fixed outputs only (no native re-run, no recomputation of the 87 series).
usage: analyze.py <inputs_dir> <out_dir>"""
import sys, os, csv, json, math, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, supply_cap as SC
inp, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
N = C.num; E = .35
K0 = 2.8387741187228124 * 580.; DEP = 0.07790225103535901
K0A = 3.660510817795365 * 580.; DEPA = 0.0734790496342681
TECH = lambda y: (1. - .005) ** (y - 2026)
YRS = range(2027, 2056)
def w(name, rows, cols=None):
    cols = cols or list(rows[0].keys())
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f, lineterminator="\n"); wr.writerow(cols)
        for r in rows: wr.writerow([("" if r.get(c) is None else (repr(r[c]) if isinstance(r[c], float) else r[c])) for c in cols])
A = C.rows(inp, "wk", "Results/Annual.csv"); S = collections.defaultdict(dict)
for r in A: S[r["series"]][int(r["year"])] = r
R0 = ["BI_R0_SQ_ANCHOR", "BI_R0_F_ANCHOR", "BI_R0_N3_ANCHOR", "BI_R0_N3_BOTH_ANCHOR"]
FR = ["FR_SQ_ANCHOR", "FR_F_ANCHOR", "FR_N3_ANCHOR", "FR_N3_BOTH_ANCHOR"]
POL = {"BI_R0_SQ_ANCHOR": "SQ", "BI_R0_F_ANCHOR": "F", "BI_R0_N3_ANCHOR": "N3共通個人税", "BI_R0_N3_BOTH_ANCHOR": "N3置換100%"}
g = lambda s, y, k: N(S[s][y][k])
# ---------- 1. capacity reconciliation: implied labor vs demography L_ratio ----------
DM = {int(r["year"]): r for r in C.rows(inp, "dm", "SQ_Annual_Population_Labor_A_Core_GDP_2026_2055.csv")}
rec = []
for s in R0 + FR:
    for y in YRS:
        Ls = None if g(s, y, "capacity") is None else (g(s, y, "capacity") / (580. * TECH(y) * (g(s, y, "capital_open") / K0) ** E)) ** (1. / (1. - E))
        Lr = N(DM[y]["L_ratio"])
        rec.append(dict(series=s, year=y, capacity=g(s, y, "capacity"), real_gdp=g(s, y, "real_gdp"), implied_labor_x_skill=Ls, demography_L_ratio=Lr,
                        implied_skill_factor=(None if Ls is None else Ls / Lr), real_minus_capacity=g(s, y, "real_gdp") - g(s, y, "capacity")))
w("Capacity_Reconciliation.csv", rec)
# ---------- 2. capital formation split ----------
cf = []
for s in R0:
    for y in YRS:
        d = g(s, y, "defl"); gross = g(s, y, "formation_real"); dep = g(s, y, "depreciation_real")
        firm = g(s, y, "I_firm") / d; pub = g(s, y, "public_investment_nominal") / d
        rp, ex, sh = SC.formation_split(gross, dep)
        cf.append(dict(series=s, policy=POL[s], year=y, formation_real=gross, depreciation_real=dep, replacement=rp, expansion=ex, shortfall=sh, net_investment=gross - dep,
                       gross_over_dep=gross / dep, firm_real=firm, public_real_proxy=pub, other_residual_housing_npish_and_price_basis=gross - firm - pub,
                       firm_share=firm / gross, public_share=pub / gross, residual_share=(gross - firm - pub) / gross))
w("Capital_Formation_Split.csv", cf)
# ---------- 3. capital scope re-derivation (fixed-input, NOT endogenous) ----------
sc = []; scp = []
for s in R0:
    fl = [g(s, y, "formation_real") for y in YRS]
    ex = [g(s, y, "formation_real") - g(s, y, "I_firm") / g(s, y, "defl") - g(s, y, "public_investment_nominal") / g(s, y, "defl") for y in YRS]
    k_run = SC.capital_path(g(s, 2027, "capital_open"), DEP, fl)           # index 0 = opening 2027
    k_all = SC.capital_path(K0A, DEPA, fl)  # all-asset scope: K0=3.6605x580, dep 0.07348 (B11-2 case all_2020_2024_envelope90); same flows
    k_ex = SC.capital_path(g(s, 2027, "capital_open"), DEP, fl, ex)
    for i, y in enumerate(YRS):
        kr = g(s, y, "capital_open")
        sc.append(dict(series=s, policy=POL[s], year=y, K_run_reported=kr, K_run_rederived=k_run[i], K_all_assets_scope=k_all[i], K_nonhousing_flow_only_proxy=k_ex[i],
                       dlnC_all_vs_run=E * math.log((k_all[i] / K0A) / (kr / K0)),
                       dlnC_flowonly_vs_run=E * math.log(k_ex[i] / kr)))
w("Capital_Scope_Rederivation.csv", sc)
base = {r["year"]: r for r in sc if r["series"] == "BI_R0_SQ_ANCHOR"}
for s in R0[1:]:
    for r in sc:
        if r["series"] != s: continue
        b = base[r["year"]]
        scp.append(dict(series=s, policy=r["policy"], year=r["year"], dlnC_vs_SQ_as_run=E * math.log(r["K_run_reported"] / b["K_run_reported"]),
                        dlnC_vs_SQ_all_assets_scope=E * math.log(r["K_all_assets_scope"] / b["K_all_assets_scope"]),
                        dlnC_vs_SQ_flowonly_proxy=E * math.log(r["K_nonhousing_flow_only_proxy"] / b["K_nonhousing_flow_only_proxy"])))
w("Capital_Scope_Policy_Differences.csv", scp)
# ---------- 4. labor supply: observed rates, exposure and bound ----------
FF = json.load(open(C.path(inp, "ff", "Inputs.json"), encoding="utf-8")); c = FF["stage1_inputs"]["previous_inputs"]
rates = c["employment_rates_2025"]; BAND = lambda a: None if a < 15 else 0 if a < 25 else 1 if a < 35 else 2 if a < 45 else 3 if a < 55 else 4 if a < 60 else 5 if a < 65 else 6 if a < 70 else 7 if a < 75 else 8
lab = []
for yr in ("2025", "2030", "2035", "2040", "2045", "2050", "2055"):
    tot = c["age_all_five_year"][yr]; jp = c["age_japanese_five_year"][yr]
    pb = {sx: [0.] * 9 for sx in (0, 1)}
    for a, v in tot.items():
        b = BAND(int(a))
        if b is None: continue
        for sx in (0, 1): pb[sx][b] += v[sx]
    key = {0: "male", 1: "female"}
    base_e = sum(SC.employed_by_band(pb[sx], rates[key[sx]]) for sx in (0, 1))
    b2 = {sx: SC.raise_rates_to_reference(rates[key[sx]], [6, 7], 5) for sx in (0, 1)}
    b1 = {sx: SC.raise_rates_to_reference(rates[key[sx]], [6], 5) for sx in (0, 1)}
    e2 = sum(SC.employed_by_band(pb[sx], b2[sx]) for sx in (0, 1)); e1 = sum(SC.employed_by_band(pb[sx], b1[sx]) for sx in (0, 1))
    expo = {int(a): sum(v) for a, v in tot.items()}
    lab.append(dict(year=int(yr), population_15plus=sum(sum(pb[sx]) for sx in (0, 1)), employed_constant_2025_rates=base_e, pop_65_74=SC.pension_exposure(expo, 65, 75),
                    employed_65_74_base=sum(pb[sx][b] * rates[key[sx]][b] for sx in (0, 1) for b in (6, 7)),
                    bound_employed_if_65_69_at_60_64_rate=e1, bound_employed_if_65_74_at_60_64_rate=e2,
                    bound_dlnL_65_69=SC.labor_log_effect(e1, base_e), bound_dlnL_65_74=SC.labor_log_effect(e2, base_e),
                    bound_dlnCapacity_65_74=SC.capacity_log_effect(SC.labor_log_effect(e2, base_e), 0., E)))
w("Labor_Supply_Bound.csv", lab)
lab_rates = []
for sx in ("male", "female"):
    for i, nm in enumerate(("15-24", "25-34", "35-44", "45-54", "55-59", "60-64", "65-69", "70-74", "75+")):
        lab_rates.append(dict(sex=sx, band=nm, employment_rate_2025=rates[sx][i], source="LFS 2025 annual average (fixed Inputs.json sources[LFS])", status="OBSERVED"))
w("Labor_Rates_Observed.csv", lab_rates)
# ---------- 5. demand excess ----------
dx = []
for s in R0:
    for y in YRS:
        d_, cap = g(s, y, "desired_real"), g(s, y, "capacity")
        dx.append(dict(series=s, policy=POL[s], year=y, desired_real=d_, capacity=cap, demand_excess_reported=g(s, y, "demand_excess_real"), demand_excess_recomputed=SC.demand_excess(d_, cap),
                       excess_over_capacity=(d_ - cap) / cap, unpaid_domestic_orders=g(s, y, "cash_delivery_unpaid_domestic_orders"),
                       excess_components_unrealised_C_I=None, supply_bound=(d_ >= cap), real_gdp_equals_capacity=abs(g(s, y, "real_gdp") - cap) <= 1e-9))
w("Demand_Excess_Diagnostic.csv", dx)
# ---------- 6. policy differences on supply side (R0, vs SQ) ----------
pd_ = []
for s in R0[1:]:
    for y in YRS:
        b = "BI_R0_SQ_ANCHOR"
        pd_.append(dict(series=s, policy=POL[s], year=y, dY=g(s, y, "real_gdp") - g(b, y, "real_gdp"), dlnK_term=E * math.log(g(s, y, "capital_open") / g(b, y, "capital_open")),
                        dlnY=math.log(g(s, y, "real_gdp") / g(b, y, "real_gdp")), d_formation_real=g(s, y, "formation_real") - g(b, y, "formation_real"),
                        d_firm_real=g(s, y, "I_firm") / g(s, y, "defl") - g(b, y, "I_firm") / g(b, y, "defl"), d_demand_excess=g(s, y, "demand_excess_real") - g(b, y, "demand_excess_real")))
w("Policy_Supply_Differences_R0.csv", pd_)
# ---------- 7. code trace ----------
trace = []; FISC = re.compile(r"\b(tax|pb|debt|fiscal|gg\b|uncovered|bond|unpaid|primary)\b", re.I)
def scan(tag, rel, pats):
    p = C.path(inp, tag, rel)
    for i, line in enumerate(open(p, encoding="utf-8").read().split("\n"), 1):
        for pat, role in pats:
            if re.search(pat, line):
                trace.append(dict(file=C.FIXED[tag][1] + rel, commit=C.FIXED[tag][0], line=i, role=role, text=line.strip()[:170])); break
scan("gr", "Growth.py", [(r"^INITIAL_|^DEPRECIATION|^CAPITAL_ELASTICITY", "constant (patched at runtime by Native_Entry)"), (r"self\.technology \*=", "technology: exogenous growth option"),
      (r"INITIAL_OUTPUT \* self\.technology|\(self\.capital-damage\)|labor_index.\]\*\*", "capacity formula"), (r"closing =", "capital close"), (r"skill =", "skill factor (weak-demand persistence)"),
      (r"labor_index=labor/self\.labor_anchor", "labor index = labor / 2026 labor")])
scan("ay", "Code/AgentYear.py", [(r"labor=float\(demo", "labor input = demography L_used"), (r"b10_technology_growth", "technology growth assertion -0.5%"), (r"target=\[min\(cap", "real GDP target = min(capacity, latent/d)"),
      (r"latent=row", "latent demand = expenditure side + (1-m)*unrealised orders"), (r"invest=sum\(", "realised formation = housing+firm+gg+npish over deflator"), (r"opening\.close\(caprow", "capital close")])
scan("ip", "Code/AgentYear.patch", [(r"HH_housing_inv", "nominal formation incl. housing (investment-price patch)"), (r"Growth\.DEPRECIATION", "depreciation base")])
scan("ne", "Native_Entry.py", [(r"INITIAL_CAPITAL = 2\.83|DEPRECIATION = 0\.0779", "runtime patch of K0 / depreciation (non-housing case)")])
scan("dm", "Diagnostic_Reproduce.py", [(r"employment_rates_2025", "LFS 2025 rates used"), (r"hours_adjustment", "hours adjustment (NOT_CONNECTED)")])
scan("mn", "New3linesPolicies.md", [(r"75歳", "N3 pension start age 75"), (r"2033〜2038", "N3 transition window"), (r"投資促進係数", "N3 investment-promotion coefficient is not a policy effect"), (r"設備投資20%", "N3 capex-conditional corporate tax"), (r"外国人材", "N3 foreign workers")])
w("Code_Trace.csv", trace)
ab = []
Gtxt = open(C.path(inp, "gr", "Growth.py"), encoding="utf-8").read().split("\n")
ab.append(dict(claim="Growth.py has no pension-start-age / retirement / working-life variable", tokens=sum(len(re.findall(r"pension|retire|\bage\b|年金|定年", l, re.I)) for l in Gtxt)))
ab.append(dict(claim="Growth.py has no public-capital / housing-specific variable", tokens=sum(len(re.findall(r"public|housing|gg\b|npish", l, re.I)) for l in Gtxt)))
ab.append(dict(claim="Growth.py has no fiscal variable", tokens=sum(len(FISC.findall(l)) for l in Gtxt)))
DR = open(C.path(inp, "dm", "Diagnostic_Reproduce.py"), encoding="utf-8").read()
ab.append(dict(claim="labor construction uses constant 2025 rates (constant_rates_future true) and has no policy/pension-age input", tokens=len(re.findall(r"pension|受給", DR))))
w("Absence_Evidence.csv", ab)
# ---------- 8. evidence ledger ----------
ev = []
def add(i, topic, src, loc, kind, value, note): ev.append(dict(id=i, topic=topic, source=src, locator=loc, kind=kind, value=value, note=note))
sna = {"2024a3_jp.csv": "全部門", "2024c1_jp.csv": "非金融法人", "2024c2_jp.csv": "金融", "2024c3_jp.csv": "一般政府", "2024c4_jp.csv": "家計(個人企業含む)", "2024c5_jp.csv": "NPISH"}
tot = {}
for f, nm in sna.items():
    for r in csv.DictReader(open(C.path(inp, "ps", "Data/Extracted/" + f), encoding="utf-8")):
        if r["period"] == "2024" and r["period_basis"] == "FY" and r["sheet"].startswith("年度") and r["cell"] in ("AF8", "AF9") and ("総固定資本形成" in r["item"] or "固定資本減耗" in r["item"]):
            k = "GFCF" if "総固定" in r["item"] else "CFC"; tot[(nm, k)] = float(r["value"])
            add(f"E-SNA-{nm}-{k}", "capital formation (observed)", f"内閣府SNA 2024年度 {f}", f"{r['sheet']}!{r['cell']}", "OBSERVED", float(r["value"]), "名目・10億円・年度")
for nm in sna.values():
    add(f"E-SNA-{nm}-ratio", "GFCF / CFC (observed, nominal)", "derived from E-SNA rows", "GFCF/CFC", "OBSERVED_DERIVED", tot[(nm, "GFCF")] / tot[(nm, "CFC")], "1超=純増、1未満=純減(名目)")
add("E-K0", "initial capital scope", "B11-2 Cases.json", "nonhousing_2020_2024_envelope90", "ASSUMPTION(fixed case)", "k=2.8387741187228124, delta=0.07790225103535901", "非住宅資産に基づく。全資産案は k=3.6605, delta=0.07348")
add("E-FLOW", "realised formation scope", "AgentYear.py l.380 / AgentYear.patch", "invest=sum(HH_housing_inv,I_firm,I_gg,I_npish)/d", "CODE", "housing+firm+gg+NPISH", "ストックは非住宅、フローは住宅を含む(範囲不一致の候補)")
add("E-TECH", "technology", "AgentYear.py l.216", "b10_technology_growth", "ASSUMPTION(exogenous)", -0.005, "全政策共通。観測から識別不能(TFP NOT_IDENTIFIABLE)")
add("E-HOURS", "hours", "demography file", "hours column", "UNIDENTIFIED", None, "NOT_CONNECTED")
add("E-RATE", "employment rates", "Inputs.json", "employment_rates_2025 / constant_rates_future", "OBSERVED(2025) + ASSUMED(constant)", True, "LFS 2025年平均の9区分率を将来一定")
add("E-SKILL", "skill factor", "Capacity_Reconciliation.csv", "implied/demography", "DERIVED", 1.0, "全年1.0(弱需要の持続が生じないため)")
add("E-N3-AGE", "N3 pension start", "New3linesPolicies.md", "l.88", "POLICY_TEXT", "2033-2038に原則75歳へ段階移行", "移行の経路形状は未規定")
add("E-N3-INV", "N3 investment promotion", "New3linesPolicies.md", "l.152", "POLICY_TEXT", "旧投資促進係数(年+0.3〜0.5%)は政策効果・強制条件ではない", "係数をGDPへ入れない")
add("E-N3-TAX", "N3 capex-conditional tax", "New3linesPolicies.md", "l.64-66", "POLICY_TEXT", "配当性向60%以上かつ設備投資20%以上で実効税率16%", "対象企業割合・投資効果は未固定(None)")
w("Evidence.csv", ev)
# ---------- 9. transmission map ----------
tm = [
 ("年金受給開始年齢(N3: 75歳へ2033-38)", "就業率・労働時間", "労働指数", "ABSENT", "E-N3-AGE,E-RATE", "Growth.py/労働構成に受給年齢変数なし(Absence_Evidence)。受給年齢変更を就業増と同一視しない。上限診断のみ(Labor_Supply_Bound)"),
 ("就労期間延長(参加率・就業率)", "年齢別就業率", "労働指数", "ABSENT(定数)", "E-RATE", "2025年LFS率を将来一定。政策・景気・健康への応答なし"),
 ("労働時間・健康・技能", "時間当たり労働・技能", "労働×技能", "UNIDENTIFIED", "E-HOURS,E-SKILL", "hours未接続、技能係数は常に1.0(弱需要持続なし)"),
 ("資本: 維持更新と能力拡張", "企業・政府・家計の投資", "資本ストック", "IMPLEMENTED(総額のみ)", "E-FLOW", "実現形成−減耗で更新/拡張/不足を事後分離は可能(Capital_Formation_Split)。2055年は形成<減耗の純減"),
 ("資本: ストック・フロー範囲", "住宅・NPISH投資", "資本ストック", "SCOPE_MISMATCH_CANDIDATE", "E-K0,E-FLOW,E-SNA", "K0/減耗は非住宅、フローは住宅等を含む。範囲整合の再導出で2055年の供給能力が−4.3〜−6.0%動く(Capital_Scope_Rederivation)。採否はWork/Owner判断"),
 ("公共資本の民間生産能力への波及", "公共投資", "資本ストック", "UNIDENTIFIED", "E-SNA-一般政府", "公共投資は同じ0.35乗の総資本に入る。公共資本固有の弾力性・供用開始は固定入力から識別不能(None)。同一資産二重加算防止はAssetLedgerで担保"),
 ("技術・生産性", "外生年率-0.5%", "技術係数", "ASSUMPTION(共通)", "E-TECH", "設備更新・資本深化と外生技術の分離は観測から識別不能。政策固有ボーナスは設けない"),
 ("N3設備投資条件付き法人税", "企業投資行動", "実現形成", "UNIDENTIFIED", "E-N3-TAX", "対象企業割合・投資効果が未固定のためNone"),
 ("恒常的供給拘束(潜在需要超過)", "未実現注文", "GDP拘束", "OBSERVED_IN_RUN", "Demand_Excess_Diagnostic", "全116年次で需要超過。構成(家計C/住宅I/企業I)は未出力でNone。超過は実現GDPに加算しない"),
]
w("Transmission_Map.csv", [dict(policy_input=a, agent_behaviour=b, realised_quantity=c_, status=d_, evidence=e_, note=f_) for a, b, c_, d_, e_, f_ in tm])
print("analyze done")
