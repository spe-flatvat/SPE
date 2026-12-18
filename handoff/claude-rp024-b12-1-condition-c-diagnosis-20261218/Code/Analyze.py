"""B12-1 条件C 寄与度分析（固定台帳の再集計。ネイティブ再実行なし。納品済みRun/Analyze/Integrate/Compareコードは取り込まない）。
使い方: python3 -I Analyze.py <入力ルート> <出力ディレクトリ>
入力ルート配下: T5(B11-5), B105(B10-5), B112(B11-2), B113(B11-3), Tfix(B11-4), B9, GD(Claude GDP構造診断), b111(B11-1)
"""
import sys, os, json, math
import numpy as np, pandas as pd

ROOT, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
P = lambda *a: os.path.join(ROOT, *a)
POL = ["SQ", "F", "N3"]
PATHS = ["C_NEGATIVE_M05", "C_BASE_1PCT"]
ALPHA = 0.35          # 資本弾性（B10-1仕様）
Y0 = 580.0
G = {"C_NEGATIVE_M05": -0.005, "C_BASE_1PCT": 0.01}
TOL = 1e-9            # 再構成誤差の事前許容（対数）
checks = []
USED = set()
_orig_read = pd.read_csv
def _read(f, *a, **k):
    USED.add(os.path.realpath(f)); return _orig_read(f, *a, **k)
pd.read_csv = _read

def chk(cid, status, desc, detail=""):
    checks.append(dict(id=cid, status=status, desc=desc, detail=detail))

# ---------------- 入力 ----------------
gd = pd.read_csv(P("GD", "Results", "GDP_Skeleton_SQ_Annual.csv"))
def common_labor(path):
    g = gd[(gd.condition == "C") & (gd.path == path.split("_", 1)[1])].sort_values("year").reset_index(drop=True)
    pop = g.population / g.population.iloc[0]
    perpop = g.labor_per_population_index
    return g.year.values, pop.values, perpop.values, g.labor_index.values

b9led = {p: pd.read_csv(P("B9", f"Dynamics_Ledger_{p}.csv")) for p in PATHS}
b9ann = {p: pd.read_csv(P("B9", f"Annual_B9_{p}.csv")) for p in PATHS}

def load_inv(version, path, route=None):
    """B10+版の(Annual, Investment/Capital)を返す。BACKGROUND（平時）のみ。"""
    if version == "B10-5_OFF" or version == "B10-5_ON":
        m = version.split("_")[1]
        A = pd.read_csv(P("B105", f"Annual_{path}_{m}.csv")); I = pd.read_csv(P("B105", f"Capital_{path}_{m}.csv"))
        A = A[A.risk_case == "BACKGROUND"]; I = I[I.risk_case == "BACKGROUND"]
    elif version.startswith("B11-2:"):
        case = version.split(":", 1)[1]
        A = pd.read_csv(P("B112", "Annual", f"{case}__{path}__BACKGROUND.csv")); I = pd.read_csv(P("B112", "Investment", f"{case}__{path}__BACKGROUND.csv"))
    elif version.startswith("B11-5:"):
        r = version.split(":", 1)[1]
        A = pd.read_csv(P("T5", "Annual", f"{path}__B113_{r}__BACKGROUND.csv")); I = pd.read_csv(P("T5", "Investment", f"B113_{r}__{path}__BACKGROUND.csv"))
    else:
        raise ValueError(version)
    return A, I

def decompose_b10(version, path, pol):
    """B10-1以降の供給式 Y=min(desired,capacity), capacity=580*tech*disr*((K-dmg)/K0)^0.35*L^0.65 の対数分解。"""
    A, I = load_inv(version, path)
    a = A[A.policy == pol].sort_values("year").reset_index(drop=True)
    i = I[I.policy == pol].sort_values("year").reset_index(drop=True)
    assert (a.year.values == i.year.values).all() and len(a) == 30
    K0 = i.capital_open.iloc[0]
    yrs, pop, perpop, native_sq_gd = common_labor(path)
    l9 = b9led[path]; l9 = l9[(l9.risk_case == "BACKGROUND") & (l9.policy == pol)].sort_values("year")
    native = l9.b5_b6_effective_labor_native.values; native = native / native[0]
    keff = i.capital_open.values - i.damage.values
    Y = a.real_gdp_trn.values
    r = pd.DataFrame(dict(year=i.year.values))
    r["real_gdp"] = Y
    r["lnY"] = np.log(Y / Y0)
    r["ln_tech"] = np.log(i.technology.values)
    r["ln_capital"] = ALPHA * np.log(keff / K0)
    # 労働: 人口 / 人口当たり実効労働 / 政策別ネイティブ差 / B6・技能補正
    r["ln_labor_pop"] = (1 - ALPHA) * np.log(pop)
    r["ln_labor_perpop"] = (1 - ALPHA) * np.log(perpop)
    r["ln_labor_policy_native"] = (1 - ALPHA) * (np.log(native) - np.log(native_sq_gd))
    r["ln_labor_b6_skill"] = (1 - ALPHA) * (np.log(i.labor_index.values) - np.log(native))
    r["ln_disruption"] = np.log(i.disruption.values)
    cap = i.capacity.values
    r["ln_util"] = np.log(Y / cap)                       # GDP/供給能力（需要拘束時に負）
    terms = ["ln_tech", "ln_capital", "ln_labor_pop", "ln_labor_perpop", "ln_labor_policy_native", "ln_labor_b6_skill", "ln_disruption", "ln_util"]
    r["recon_err"] = r.lnY - r[terms].sum(axis=1)
    # 供給式再構成誤差（独立式 vs 台帳capacity）
    cap_own = Y0 * i.technology.values * i.disruption.values * (keff / K0) ** ALPHA * i.labor_index.values ** (1 - ALPHA)
    r["capacity_recon_rel_err"] = cap_own / cap - 1
    # 資本ストック恒等式とShapley分解（フロー: 形成+修復=F, 減耗+損傷=D）
    F = (i.formation.values + i.repair.values); D = (i.depreciation.values + i.damage.values)
    Fc = np.concatenate([[0], np.cumsum(F)[:-1]])           # 期首まで累積
    Dc_open = np.concatenate([[0], np.cumsum(i.depreciation.values + i.damage.values)[:-1]])
    kopen_id = K0 + Fc - Dc_open
    r["stock_identity_err"] = kopen_id - i.capital_open.values
    # 毎期のストック遷移 K[t+1]=K[t]+F-D を2要因Shapleyで分解（各期の引数は正）、累積。
    Kt = i.capital_open.values
    stepF = np.zeros(30); stepD = np.zeros(30)      # 期首t→期首t+1 の対数変化の割当（年t+1に計上）
    for t in range(29):
        Fz, Dz, Kz = F[t], D[t], Kt[t]
        phiF = 0.5 * (np.log((Kz + Fz) / Kz) + np.log((Kz + Fz - Dz) / (Kz - Dz)))
        stepF[t + 1] = phiF; stepD[t + 1] = np.log((Kz + Fz - Dz) / Kz) - phiF
    shap_F = np.cumsum(stepF); shap_D = np.cumsum(stepD)
    dmg_term = np.log(keff / Kt)                      # 当期損傷による有効K低下（平時は0）
    r["ln_capital_form"] = ALPHA * shap_F
    r["ln_capital_dep"] = ALPHA * shap_D
    r["ln_capital_damage_now"] = ALPHA * dmg_term
    r["capital_shapley_err"] = r.ln_capital - r.ln_capital_form - r.ln_capital_dep - r.ln_capital_damage_now
    r["capital_open"] = i.capital_open.values; r["K0"] = K0
    r["formation"] = i.formation.values; r["depreciation"] = i.depreciation.values
    r["form_over_dep"] = np.where(i.depreciation.values > 0, i.formation.values / np.where(i.depreciation.values > 0, i.depreciation.values, 1), np.nan)
    r["desired"] = i.desired.values; r["capacity"] = cap
    r["desired_over_capacity"] = i.desired.values / cap
    r["binding"] = np.where(np.arange(30) == 0, "ANCHOR", np.where(np.abs(np.log(Y / cap)) <= 1e-9, "SUPPLY", "DEMAND"))   # 独立判定: GDP=供給能力なら供給拘束
    r["technology"] = i.technology.values; r["labor_index"] = i.labor_index.values
    r["legacy_demand_core"] = i.legacy_demand_core.values
    return r

def decompose_b9(path, pol):
    l = b9led[path]; l = l[(l.risk_case == "BACKGROUND") & (l.policy == pol)].sort_values("year").reset_index(drop=True)
    a = b9ann[path]; a = a[(a.risk_case == "BACKGROUND") & (a.policy == pol)].sort_values("year").reset_index(drop=True)
    yrs, pop, perpop, native_sq_gd = common_labor(path)
    native = l.b5_b6_effective_labor_native.values; native = native / native[0]
    Y = a.real_gdp_trn.values
    r = pd.DataFrame(dict(year=a.year.values, real_gdp=Y))
    r["lnY"] = np.log(Y / Y0)
    t = np.arange(30)
    r["ln_tech"] = t * np.log(1 + G[path])              # B9: 非労働経路（外生）
    r["ln_capital"] = 0.0                               # B9は生産資本を供給式に持たない
    r["ln_labor_pop"] = 0.65 * np.log(pop)
    r["ln_labor_perpop"] = 0.65 * np.log(perpop)
    r["ln_labor_policy_native"] = 0.65 * (np.log(native) - np.log(native_sq_gd))
    r["ln_labor_b6_skill"] = 0.0
    r["ln_disruption"] = 0.0
    core = l.b5_b6_core_real.values
    # 政策・需給の増分 = 実現GDP / (580 * 非労働 * 労働^0.65)
    r["ln_util"] = np.log(Y / (Y0 * np.exp(r.ln_tech.values + r.ln_labor_pop.values + r.ln_labor_perpop.values + r.ln_labor_policy_native.values)))
    terms = ["ln_tech", "ln_capital", "ln_labor_pop", "ln_labor_perpop", "ln_labor_policy_native", "ln_labor_b6_skill", "ln_disruption", "ln_util"]
    r["recon_err"] = r.lnY - r[terms].sum(axis=1)
    r["core_over_own"] = core / (Y0 * np.exp(r.ln_tech + r.ln_labor_pop + r.ln_labor_perpop + r.ln_labor_policy_native))
    r["desired"] = a.desired_real_trn.values; r["capacity"] = a.supply_potential_real_trn.values
    r["desired_over_capacity"] = r.desired / r.capacity
    r["capital_open"] = l.capital_open_real_trn.values
    r["binding"] = np.where(np.arange(30) == 0, "ANCHOR", np.where(r.desired.values <= r.capacity.values, "DEMAND", "SUPPLY"))   # B9: 希望需要<=供給上限なら需要拘束
    return r

# ---------------- 版の定義 ----------------
VERSIONS = [
    ("B9", None), ("B10-5_OFF", None), ("B10-5_ON", None),
    ("B11-2:B10_control", None), ("B11-2:nonhousing_2020_2024_envelope90", None),
    ("B11-5:uniform", None), ("B11-5:reallocation", None),
]
rows = []
for v, _ in VERSIONS:
    for path in PATHS:
        for pol in POL:
            r = decompose_b9(path, pol) if v == "B9" else decompose_b10(v, path, pol)
            r.insert(0, "policy", pol); r.insert(0, "path", path); r.insert(0, "version", v)
            rows.append(r)
ann = pd.concat(rows, ignore_index=True)

# 年次寄与（累積・年次増分）
terms = ["ln_tech", "ln_capital", "ln_labor_pop", "ln_labor_perpop", "ln_labor_policy_native", "ln_labor_b6_skill", "ln_disruption", "ln_util"]
keys = ["version", "path", "policy"]
for t in terms + ["lnY", "ln_capital_form", "ln_capital_dep", "ln_capital_damage_now"]:
    if t in ann.columns:
        ann["d_" + t] = ann.groupby(keys)[t].diff()
ann.to_csv(os.path.join(OUT, "Contribution_Annual.csv"), index=False, float_format="%.12g")

# 期間寄与
periods = [("2026-2055", 2026, 2055), ("2026-2040", 2026, 2040), ("2040-2055", 2040, 2055), ("2026-2035", 2026, 2035), ("2035-2045", 2035, 2045), ("2045-2055", 2045, 2055)]
prow = []
for (v, path, pol), g in ann.groupby(keys):
    g = g.set_index("year")
    for pn, y0, y1 in periods:
        n = y1 - y0
        dY = g.lnY[y1] - g.lnY[y0]; lvl0, lvl1 = g.real_gdp[y0], g.real_gdp[y1]
        cols = terms + (["ln_capital_form", "ln_capital_dep", "ln_capital_damage_now"] if "ln_capital_form" in g.columns and g.ln_capital_form.notna().any() else [])
        for t in cols:
            d = g[t][y1] - g[t][y0]
            prow.append(dict(version=v, path=path, policy=pol, period=pn, term=t, delta_ln=d,
                             pct_per_year=100 * d / n, share_of_lnY=d / dY if abs(dY) > 1e-12 else np.nan,
                             accounting_trn=(d / dY) * (lvl1 - lvl0) if abs(dY) > 1e-12 else np.nan,
                             level_without_term_trn=lvl1 * math.exp(-d) if t in ("ln_tech", "ln_capital", "ln_labor_pop", "ln_labor_perpop", "ln_labor_policy_native", "ln_labor_b6_skill") else np.nan,
                             lnY_total=dY, real_gdp_start=lvl0, real_gdp_end=lvl1))
period = pd.DataFrame(prow)
period.to_csv(os.path.join(OUT, "Contribution_Period.csv"), index=False, float_format="%.12g")

# ---------------- 版間比較 ----------------
vc = []
for (v, path, pol), g in ann.groupby(keys):
    g = g.set_index("year"); e = g.loc[2055]
    nb = (g.binding == "SUPPLY").sum() if g.binding.dtype == object else np.nan
    d = dict(version=v, path=path, policy=pol, real_gdp_2055=e.real_gdp, lnY_2055=e.lnY,
             cagr_pct=100 * (math.exp(e.lnY / 29) - 1), ln_tech_2055=e.ln_tech, ln_capital_2055=e.ln_capital,
             ln_labor_pop_2055=e.ln_labor_pop, ln_labor_perpop_2055=e.ln_labor_perpop,
             ln_labor_policy_native_2055=e.ln_labor_policy_native, ln_labor_b6_skill_2055=e.ln_labor_b6_skill,
             ln_util_2055=e.ln_util, supply_bound_years=int((g.binding == "SUPPLY").sum()), demand_bound_years=int((g.binding == "DEMAND").sum()),
             desired_over_capacity_2055=e.desired_over_capacity, capital_over_K0_2055=e.capital_open / g.capital_open.iloc[0] if v != "B9" else np.nan,
             mean_form_over_dep=g.form_over_dep.iloc[1:].mean() if "form_over_dep" in g.columns else np.nan, max_abs_recon_err=g.recon_err.abs().max())
    vc.append(d)
vc = pd.DataFrame(vc)
vc.to_csv(os.path.join(OUT, "Version_Comparison.csv"), index=False, float_format="%.10g")


# ---------------- 版の橋渡し（項ごとの2055年lnY差） ----------------
steps = [("B9", "B10-5_OFF"), ("B10-5_OFF", "B11-2:nonhousing_2020_2024_envelope90"), ("B11-2:nonhousing_2020_2024_envelope90", "B11-5:reallocation")]
bt = []
for (v0, v1) in steps:
    for path in PATHS:
        for pol in POL:
            a0 = ann[(ann.version == v0) & (ann.path == path) & (ann.policy == pol) & (ann.year == 2055)].iloc[0]
            a1 = ann[(ann.version == v1) & (ann.path == path) & (ann.policy == pol) & (ann.year == 2055)].iloc[0]
            d = dict(step=f"{v0} -> {v1}", path=path, policy=pol, gdp_from=a0.real_gdp, gdp_to=a1.real_gdp, d_lnY=a1.lnY - a0.lnY)
            for t in terms: d["d_" + t] = a1[t] - a0[t]
            d["bridge_err"] = d["d_lnY"] - sum(d["d_" + t] for t in terms)
            bt.append(d)
pd.DataFrame(bt).to_csv(os.path.join(OUT, "Version_Bridge.csv"), index=False, float_format="%.10g")

# ---------------- B11-2感度（資本再生産仮定別の資本寄与） ----------------
cases = pd.read_csv(P("B112", "Cases.csv"))
srow = []
for _, c in cases.iterrows():
    for path in PATHS:
        fn = P("B112", "Annual", f"{c.case_id}__{path}__BACKGROUND.csv")
        if not os.path.exists(fn): continue
        for pol in POL:
            r = decompose_b10(f"B11-2:{c.case_id}", path, pol).set_index("year"); e = r.loc[2055]
            srow.append(dict(case=c.case_id, k=c.k, delta=c.delta, cap=c.cap, neutral=c.neutral, path=path, policy=pol,
                             real_gdp_2055=e.real_gdp, ln_tech=e.ln_tech, ln_capital=e.ln_capital, ln_labor=e.ln_labor_pop + e.ln_labor_perpop + e.ln_labor_policy_native + e.ln_labor_b6_skill,
                             ln_util=e.ln_util, capital_over_K0=e.capital_open / e.K0,
                             mean_form_over_dep=r.form_over_dep.iloc[1:].mean(), supply_bound_years=int((r.binding == "SUPPLY").sum()), max_abs_recon_err=r.recon_err.abs().max()))
pd.DataFrame(srow).to_csv(os.path.join(OUT, "Sensitivity_B11_2_Decomposed.csv"), index=False, float_format="%.10g")

# ---------------- 需要側の外生経路の再利用（二重使用の定量） ----------------
dd = []
for v in ["B10-5_OFF", "B11-5:uniform", "B11-5:reallocation"]:
    for path in PATHS:
        for pol in POL:
            A, I = load_inv(v, path); i = I[I.policy == pol].sort_values("year").reset_index(drop=True)
            l = np.log(i.legacy_demand_core.values / Y0)
            # 旧コアが 技術×労働^0.65 に一致するか（資本は含まない）
            yrs, pop, perpop, native_sq = common_labor(path)
            rec = l - (np.log(i.technology.values) + 0.65 * np.log(i.labor_index.values))
            dd.append(dict(version=v, path=path, policy=pol, legacy_core_2055=i.legacy_demand_core.iloc[-1], capacity_2055=i.capacity.iloc[-1],
                           desired_2055=i.desired.iloc[-1], desired_over_legacy_core_2055=i.desired.iloc[-1] / i.legacy_demand_core.iloc[-1],
                           capacity_over_legacy_core_2055=i.capacity.iloc[-1] / i.legacy_demand_core.iloc[-1],
                           ln_legacy_minus_tech_labor_2055=rec[-1], max_abs_ln_legacy_minus_tech_labor=np.abs(rec).max()))
pd.DataFrame(dd).to_csv(os.path.join(OUT, "Demand_Reference_Reuse.csv"), index=False, float_format="%.10g")


# ---------------- 経路間の資本応答（2点間・条件付き） ----------------
cp = []
for v in ["B10-5_OFF", "B11-5:uniform", "B11-5:reallocation"]:
    for pol in POL:
        for yr in (2040, 2055):
            a = ann[(ann.version == v) & (ann.policy == pol) & (ann.year == yr)].set_index("path")
            dt = a.loc["C_BASE_1PCT", "ln_tech"] - a.loc["C_NEGATIVE_M05", "ln_tech"]
            dk = a.loc["C_BASE_1PCT", "ln_capital"] - a.loc["C_NEGATIVE_M05", "ln_capital"]
            cp.append(dict(version=v, policy=pol, year=yr, delta_ln_tech=dt, delta_ln_capital=dk, capital_response_per_tech=dk / dt,
                           ln_capital_negative=a.loc["C_NEGATIVE_M05", "ln_capital"], ln_capital_positive=a.loc["C_BASE_1PCT", "ln_capital"],
                           note="2経路の2点比較（線形外挿の根拠なし）。+1%側は需要拘束年を含む。因果効果の識別ではない"))
pd.DataFrame(cp).to_csv(os.path.join(OUT, "Cross_Path_Capital_Response.csv"), index=False, float_format="%.10g")


# ---------------- 条件Aとの静的比較（SQ・平時・B11-5 uniform。主対象外のINFO） ----------------
ar = []
for cond in ["A_NEGATIVE_M05", "C_NEGATIVE_M05"]:
    I = pd.read_csv(P("T5", "Investment", f"B113_uniform__{cond}__BACKGROUND.csv")); A = pd.read_csv(P("T5", "Annual", f"{cond}__B113_uniform__BACKGROUND.csv"))
    for pol in POL:
        i = I[I.policy == pol].sort_values("year").reset_index(drop=True); a = A[A.policy == pol].sort_values("year").reset_index(drop=True)
        ar.append(dict(condition_path=cond, policy=pol, technology_2055=i.technology.iloc[-1], legacy_demand_core_2055=i.legacy_demand_core.iloc[-1],
                       capacity_2055=i.capacity.iloc[-1], desired_2055=i.desired.iloc[-1], real_gdp_2055=a.real_gdp_trn.iloc[-1],
                       supply_bound_years=int((np.abs(np.log(a.real_gdp_trn.values[1:] / i.capacity.values[1:])) <= 1e-9).sum()),
                       note="Aは技術・供給式がCと同一で、差は旧需要コア（リスク恒久控除）。A/N3はB11-5でF1修正系列"))
pd.DataFrame(ar).to_csv(os.path.join(OUT, "Static_A_vs_C.csv"), index=False, float_format="%.10g")

# ---------------- B11-1統計との比較 ----------------
ast = pd.read_csv(P("b111", "Asset_Statistics.csv")); br = pd.read_csv(P("b111", "SNA_Bridge.csv"))
srows = []
for sc in ["all", "nonhousing"]:
    b = br[br.scope == sc].set_index("year")
    for (y0, y1) in [(2000, 2024), (2010, 2024), (2015, 2024), (2020, 2024)]:
        s = b.loc[y0:y1]
        srows.append(dict(source="B11-1 SNA_Bridge", scope=sc, window=f"{y0}-{y1}", mean_open_k_gdp=s.open_k_gdp.mean(), mean_cfc_rate_open=s.normal_loss_per_open_k_proxy.mean(),
                          mean_formation_gdp=s.formation_gdp.mean(), mean_cfc_gdp=s.cfc_gdp.mean(), mean_formation_over_cfc=s.formation_cfc.mean(), note="名目・現行価格比。実質資本とは別"))
for a in ["all", "dwellings", "nonresidential_buildings", "structures", "machinery", "ict_equipment", "intellectual_property"]:
    x = ast[ast.asset == a].set_index("year")
    for (y0, y1) in [(2000, 2024), (2010, 2024), (2020, 2024)]:
        srows.append(dict(source="B11-1 Asset_Statistics", scope=a, window=f"{y0}-{y1}", mean_real_stock_growth_pct=x.real_stock_growth_pct.loc[y0:y1].mean(),
                          note="2020年連鎖実質ストック成長率(%/年)"))
mrow = []
for v in ["B10-5_OFF", "B11-5:uniform", "B11-5:reallocation"]:
    for path in PATHS:
        for pol in POL:
            r = ann[(ann.version == v) & (ann.path == path) & (ann.policy == pol)].set_index("year")
            kk = r.capital_open
            srows.append(dict(source="model(B12-1 recompute)", scope=f"{v}|{path}|{pol}", window="2026-2055",
                              mean_real_stock_growth_pct=100 * ((kk[2055] / kk[2026]) ** (1 / 29) - 1), mean_formation_over_cfc=r.form_over_dep.iloc[1:].mean(),
                              mean_open_k_gdp=(kk / r.real_gdp).iloc[[0, -1]].mean(), note="モデル資本Kは台帳期首（実質兆円）。K/GDP=期首K/実質GDP(2026,2055平均)"))
pd.DataFrame(srows).to_csv(os.path.join(OUT, "Statistics_Comparison.csv"), index=False, float_format="%.10g")

# ---------------- 検証 ----------------
# C1 2026アンカー
a26 = ann[ann.year == 2026]
chk("A01", "PASS" if (a26.real_gdp.sub(580).abs().max() < 1e-9) else "FAIL", "2026年実質GDP=580（全版・全系列）", f"max|diff|={a26.real_gdp.sub(580).abs().max():.3g}")
# C2 再構成誤差（2027年以降はB10+のみ。B9は定義上ln_utilが残差項）
b10p = ann[ann.version != "B9"]
mx = b10p.recon_err.abs().max()
chk("A02", "PASS" if mx < TOL else "FAIL", f"B10+版: lnY=Σ項の再構成誤差が事前許容{TOL:g}以内", f"max={mx:.3g}")
mx9 = ann[ann.version == "B9"].recon_err.abs().max()
chk("A03", "PASS" if mx9 < TOL else "FAIL", "B9: lnY=Σ項（残差項ln_utilを含む定義）", f"max={mx9:.3g}")
# C3 供給能力式の独立再現
mc = b10p.capacity_recon_rel_err.abs().max()
chk("A04", "PASS" if mc < 1e-9 else "FAIL", "供給能力=580×技術×攪乱×((K−損傷)/K0)^0.35×L^0.65 の独立再現（台帳capacityとの相対差）", f"max={mc:.3g}")
# C4 資本ストック恒等式
mi = b10p.stock_identity_err.abs().max()
chk("A05", "PASS" if mi < 1e-6 else "FAIL", "期首資本=K0+累積(形成+修復−減耗−損傷)の恒等式", f"max abs diff={mi:.3g} 兆円")
# C5 Shapley完全分解
ms = b10p.capital_shapley_err.abs().max(); nn_ = int(b10p.capital_shapley_err.isna().sum())
chk("A06", "PASS" if (ms < 1e-12 and nn_ == 0) else "FAIL", "資本項=形成側+減耗側+当期損傷（期別Shapley累積）の完全分解、NaNなし", f"max={ms:.3g} NaN={nn_}")
# C6 技術=(1+g)^t
tt = []
for (v, path, pol), g in b10p.groupby(keys):
    tt.append(np.abs(g.technology.values - (1 + G[path]) ** np.arange(30)).max())
chk("A07", "PASS" if max(tt) < 1e-12 else "FAIL", "技術水準=(1+g)^(t−2026)（C/−0.5%: g=−0.005、C/+1%: g=+0.01）", f"max|diff|={max(tt):.3g}")
# C7 同版内で技術は政策・版に依存しない
tv = b10p.groupby(["path", "year"]).technology.agg(lambda s: s.max() - s.min()).max()
chk("A08", "PASS" if tv < 1e-12 else "FAIL", "技術水準が版・政策間で同一（政策別の成長加算なし）", f"max spread={tv:.3g}")
# C8 B9ネイティブ労働とGD人口労働の一致（SQ）
m_ = []
for path in PATHS:
    l = b9led[path]; l = l[(l.risk_case == "BACKGROUND") & (l.policy == "SQ")].sort_values("year")
    n = l.b5_b6_effective_labor_native.values; n = n / n[0]
    m_.append(np.abs(n - common_labor(path)[3]).max())
chk("A09", "PASS" if max(m_) < 1e-9 else "FAIL", "B9台帳SQのネイティブ有効労働指数 = Claude GDP構造診断の労働指数", f"max={max(m_):.3g}")
# C9 B11-5表示台帳GDPと元版フォルダの照合（同一値）
dif = []
for v, path, pol in [(v, p, q) for v in ["B9", "B10-5_OFF"] for p in PATHS for q in POL]:
    mine = ann[(ann.version == v) & (ann.path == path) & (ann.policy == pol)].set_index("year").real_gdp
    tag = "B9" if v == "B9" else "B10"
    t5 = pd.read_csv(P("T5", "Annual", f"{path}__{tag}__BACKGROUND.csv")); t5 = t5[t5.policy == pol].sort_values("year").set_index("year").real_gdp_trn
    dif.append((mine - t5).abs().max())
chk("A10", "PASS" if max(dif) < 1e-6 else "FAIL", "B9/B10-5原フォルダのC平時実質GDP = B11-5固定参照表示台帳", f"max|diff|={max(dif):.3g}")
# C10 B11-5 Cの平時は B11-3(B113)/B11-4(Tfix) 原本とバイト同一か
import hashlib
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
same4, tot4, mx3, n3 = 0, 0, 0.0, 0
for r in ["uniform", "reallocation"]:
    for path in PATHS:
        f5 = P("T5", "Investment", f"B113_{r}__{path}__BACKGROUND.csv")
        f4 = P("Tfix", "Investment", f"B113_{r}__{path}__BACKGROUND.csv")
        f3 = P("B113", "Investment", f"B113_{r}__{path}__BACKGROUND.csv")
        if os.path.exists(f4):
            tot4 += 1; same4 += int(sha(f5) == sha(f4))
        if os.path.exists(f3):
            x5, x3 = pd.read_csv(f5), pd.read_csv(f3); cc = [c for c in x5.columns if c in x3.columns and c != "provenance"]
            nm = x5[cc].select_dtypes("number").columns
            mx3 = max(mx3, float((x5[nm] - x3[nm]).abs().max().max())); n3 += 1
chk("A11", "PASS" if (same4 == tot4 and mx3 < 1e-9) else "FAIL", "C平時Investment台帳: B11-5はB11-4とバイト同一、B11-3とは数値列が一致（provenance列のみ差）", f"B11-4バイト同一 {same4}/{tot4}; B11-3 数値列max|diff|={mx3:.3g}（{n3}ファイル）")
# C13 B11-2対照(B10_control) = B10-5 OFF（C平時GDP）、B11-2ケース7 = B11-5 uniform
def gdp(v, path, pol):
    return ann[(ann.version == v) & (ann.path == path) & (ann.policy == pol)].sort_values("year").real_gdp.values
d1 = max(np.abs(gdp("B11-2:B10_control", pa, po) - gdp("B10-5_OFF", pa, po)).max() for pa in PATHS for po in POL)
chk("A14", "PASS" if d1 < 1e-6 else "FAIL", "B11-2対照(B10_control)のC平時実質GDP = B10-5 OFF", f"max|diff|={d1:.3g}")
d2 = max(np.abs(gdp("B11-2:nonhousing_2020_2024_envelope90", pa, po) - gdp("B11-5:uniform", pa, po)).max() for pa in PATHS for po in POL)
chk("A15", "PASS" if d2 < 1e-6 else "FAIL", "B11-2ケース7のC平時実質GDP = B11-5 uniform（同一定数）", f"max|diff|={d2:.3g}")
d3 = max(np.abs(gdp("B11-5:uniform", "C_BASE_1PCT", po) - gdp("B11-5:reallocation", "C_BASE_1PCT", po)).max() for po in POL)
chk("A16", "INFO", "C/+1% 平時の uniform 対 reallocation の実質GDP最大差（配分調整はほぼ無影響）", f"max|diff|={d3:.3g} 兆円")
# C11 C/-0.5% 平時は全版で供給拘束（B10+）、C/+1%は需給混在
sb = vc[(vc.version != "B9")]
nn = sb[sb.path == "C_NEGATIVE_M05"]
chk("A12", "INFO", "C/−0.5% 平時の供給拘束年数（B10+各版・政策）", f"min={nn.supply_bound_years.min()} max={nn.supply_bound_years.max()}（2026アンカー除く29年中）")
# C12 算術参照（説明用）
chk("A13", "INFO", "説明用算術: 580×0.995^29 = " + f"{580 * 0.995 ** 29:.2f}" + " 兆円。期待値・合否基準ではない", "技術項のみの対数 = " + f"{29 * math.log(0.995):.4f}")
pd.DataFrame(checks).to_csv(os.path.join(OUT, "Checks.csv"), index=False)
import hashlib as _h
rec = []
for f in sorted(USED | {os.path.realpath(P("T5", "Investment", f"B113_{r}__{pa}__BACKGROUND.csv")) for r in ["uniform", "reallocation"] for pa in PATHS} | {os.path.realpath(P(o, "Investment", f"B113_{r}__{pa}__BACKGROUND.csv")) for o in ["B113", "Tfix"] for r in ["uniform", "reallocation"] for pa in PATHS if os.path.exists(P(o, "Investment", f"B113_{r}__{pa}__BACKGROUND.csv"))}):
    rec.append(dict(root_relative=[k for k in ["T5","B105","B112","B113","Tfix","B9","GD","b111"] if os.path.realpath(f).startswith(os.path.realpath(P(k)) + os.sep)][0] + "/" + os.path.relpath(f, os.path.realpath(P([k for k in ["T5","B105","B112","B113","Tfix","B9","GD","b111"] if os.path.realpath(f).startswith(os.path.realpath(P(k)) + os.sep)][0]))),
                    size=os.path.getsize(f), sha256=_h.sha256(open(f, "rb").read()).hexdigest()))
pd.DataFrame(rec).to_csv(os.path.join(OUT, "Input_Receipts.csv"), index=False)
print(pd.DataFrame(checks).to_string())
print(pd.DataFrame(checks).status.value_counts().to_dict())
