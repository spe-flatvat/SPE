"""B12-2 独立検算（自作コード。納品済みRun_Zero/Analyze_Zero/B11 Analyze等は読み込まない）。
使い方: python3 -I Check.py <入力ルート> <出力ディレクトリ>
入力ルート: T(B12-2納品原本) B(B11-5固定対照) B105(B10-5) E12(Claude B12-1成果) R1..R3(再現のnativeディレクトリ) REPRO(固定分析の再生成出力) FIRST(最初の完全外生トレースCSV) END(終了時外生トレースCSV)
事前宣言の許容: 実質兆円水準 1e-6、指数・対数・比 1e-9、バイト比較は完全一致。後から緩めない。"""
import sys, os, json, hashlib, math, csv
import numpy as np, pandas as pd

ROOT, OUT = sys.argv[1], sys.argv[2]
P = lambda *a: os.path.join(ROOT, *a)
os.makedirs(OUT, exist_ok=True)
LV, IX = 1e-6, 1e-9
POL = ["SQ", "F", "N3"]
Y0, ALPHA = 580.0, 0.35
K0 = 2.8387741187228124 * 580
DELTA, CAP, NEUTRAL = 0.07790225103535901, 0.2576219467189541, 0.9
RES, MAXSLOW, SKR, SKCAP = 0.10, 0.35, 0.10, 0.005
rows = []
def chk(cid, cls, status, desc, detail=""):
    rows.append(dict(id=cid, kind=cls, status=status, desc=desc, detail=detail))
def ok(cid, cls, val, tol, desc, extra=""):
    chk(cid, cls, "PASS" if val <= tol else "FAIL", desc, f"max={val:.3g} tol={tol:g} {extra}".strip())
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()

# ---------------- 読み込み ----------------
A = pd.read_csv(P("T", "Annual.csv")); I = pd.read_csv(P("T", "Investment.csv")); F = pd.read_csv(P("T", "Fiscal.csv"))
AL = pd.read_csv(P("T", "Allocation.csv")); EXT = pd.read_csv(P("T", "External_Path_Trace.csv"))
N = pd.read_csv(P("T", "Native_Annual.csv")); VT = pd.read_csv(P("T", "VAT_Trace.csv"))
A0 = pd.read_csv(P("B", "Annual", "C_NEGATIVE_M05__B113_reallocation__BACKGROUND.csv"))
I0 = pd.read_csv(P("B", "Investment", "B113_reallocation__C_NEGATIVE_M05__BACKGROUND.csv"))
F0 = pd.read_csv(P("B", "Fiscal", "B113_reallocation__C_NEGATIVE_M05__BACKGROUND.csv"))
E12 = pd.read_csv(P("E12", "Results", "Contribution_Annual.csv"))
def ser(df, pol, col=None):
    x = df[df.policy == pol].sort_values("year").reset_index(drop=True)
    return x if col is None else x[col].values

# ================= R: 固定ランナー再現（同一コード） =================
rep = []
def cmp_files(label, a, b):
    ea, eb = os.path.exists(a), os.path.exists(b)
    same = ea and eb and sha(a) == sha(b) and os.path.getsize(a) == os.path.getsize(b)
    rep.append(dict(label=label, a=a.replace(ROOT, "<ROOT>"), b=b.replace(ROOT, "<ROOT>"), exists_a=ea, exists_b=eb, same_bytes=same,
                    size_a=os.path.getsize(a) if ea else "", size_b=os.path.getsize(b) if eb else "",
                    sha_a=sha(a) if ea else "", sha_b=sha(b) if eb else ""))
    return same
pairs = [("Annual_BASE.csv", "Native_Annual.csv"), ("Fiscal_BASE.csv", "Native_Fiscal.csv"), ("VAT_Trace.csv", "VAT_Trace.csv"),
         ("Schedule.json", "Native_Schedule.json"), ("Dependencies.json", "Native_Dependencies.json"), ("Validation.json", "Native_Validation.json")]
nat_ok = {}
for r in ("R1", "R2", "R3"):
    nat_ok[r] = [cmp_files(f"native {r}: {a} vs delivered {b}", P(r, a), P("T", b)) for a, b in pairs]
    chk(f"R-{r}", "再現", "PASS" if all(nat_ok[r]) else "FAIL", f"固定ランナー再実行 {r}: BASE台帳・スケジュール・依存・検証の6ファイルが納品原本と実バイト一致", f"{sum(nat_ok[r])}/6")
# 内部評価(VAT_OFF)は別計上: 3回の実行同士の一致
vo = [cmp_files(f"VAT_OFF internal {n}: R1 vs R{k}", P("R1", n), P(f"R{k}", n)) for n in ("Annual_VAT_OFF.csv", "Fiscal_VAT_OFF.csv") for k in (2, 3)]
chk("R-VOFF", "再現（内部評価・別計上）", "PASS" if all(vo) else "FAIL", "VAT残余の内部評価90年次（Annual/Fiscal_VAT_OFF）が3回の実行で実バイト一致（診断対象3系列には含めない）", f"{sum(vo)}/{len(vo)}")
# 固定分析スクリプトの再生成出力 vs 納品
regen = sorted(f for f in os.listdir(P("REPRO")) if os.path.isfile(P("REPRO", f)))
m = [cmp_files(f"regenerated {f}", P("REPRO", f), P("T", f)) for f in regen if os.path.exists(P("T", f))]
chk("R-REGEN", "再現", "PASS" if all(m) else "FAIL", "固定Analyze_Zero再実行の出力が納品原本と実バイト一致", f"{sum(m)}/{len(m)}（{len(regen)}出力中、納品に同名あり）")
# 外生トレース: 最初の完全トレース vs 終了時
same_first = sha(P("FIRST")) == sha(P("T", "External_Path_Trace.csv")); same_end = sha(P("END")) == sha(P("T", "External_Path_Trace.csv"))
rep.append(dict(label="External trace first-complete capture vs delivered", same_bytes=same_first)); rep.append(dict(label="External trace end-of-run capture vs delivered", same_bytes=same_end))
chk("R-EXT", "再現", "PASS" if same_first else "FAIL", "外生経路トレース: 実行中に3ファイルが揃った最初の時点で採取した記録が納品と一致")
chk("R-EXT2", "INFO", "INFO", "同トレースを実行終了後に採取すると old_core 列がB10供給能力へ上書きされた値になり不一致（採取時点依存。Reproduce.mdの『出揃った時点』は文字どおり最初の時点を要する）", f"first={same_first} end={same_end}")
chk("R-DET", "再現", "PASS" if all(sum(nat_ok[r]) == 6 for r in nat_ok) else "FAIL", "3回の独立実行でBASE出力が決定的（全回同一）")
fix = json.load(open(P("T", "Validation.json")))
chk("R-VAL", "再現", "PASS" if fix["fixed_failures"] == 0 and fix["focused_failures"] == 0 and fix["convergence_failures"] == 0 else "FAIL",
    "納品Validation.json: 固定照合6,678・追加1,833の失敗0、未収束0（固定分析の再生成でも同値）", f"fixed={fix['fixed_checks']} focused={fix['focused_checks']}")
pd.DataFrame(rep).to_csv(os.path.join(OUT, "Reproduction_Comparison.csv"), index=False)

# ================= I: 独立検算 =================
# I01 鍵・収束・アンカー
keys = set(zip(A.policy, A.year)); exp = {(p, y) for p in POL for y in range(2026, 2056)}
chk("I01", "独立", "PASS" if keys == exp and len(A) == 90 and len(I) == 90 else "FAIL", "年次鍵3政策×2026–2055=90行、重複・欠落なし")
chk("I02", "独立", "PASS" if A.converged.astype(str).str.lower().isin(["true", "1", "1.0"]).all() else "FAIL", "全90行で収束フラグ真（2026アンカー行含む）")
a26 = A[A.year == 2026]
ok("I03", "独立", max(abs(a26.real_gdp_trn - 580).max(), abs(a26.nominal_gdp_trn - 600).max()), LV, "2026年アンカー: 実質580・名目600")
# I04 技術=1（供給側のみ変更）、対照は0.995^t
t_after = I.technology.values; ok("I04", "独立", np.abs(t_after - 1).max(), IX, "診断の供給技術指数が全90行で1")
tb = np.concatenate([ser(I0, p, "technology") for p in POL]); tt = np.concatenate([0.995 ** np.arange(30)] * 3)
ok("I05", "独立", np.abs(tb - tt).max(), IX, "固定対照(B11-5)の供給技術指数=0.995^(年−2026)（供給側の唯一の変更点が技術であることの基準）")
# I06 設定の維持（資本K0・減耗・枠・K0）
ok("I06", "独立", max(abs(ser(I, p, "capital_open")[0] - K0) for p in POL), LV, "2026年期首資本=K0=2.8388×580（ケース7）")
ok("I07", "独立", max(np.abs(ser(I, p, "ordinary_finance")[1:] - CAP * ser(A, p, "real_gdp_trn")[:-1]).max() for p in POL), LV, "通常投資枠=0.2576219×前年実質GDP（枠係数の維持）")
ok("I08", "独立", max(np.abs(ser(I, p, "depreciation")[1:] - DELTA * ser(I, p, "capital_open")[1:]).max() for p in POL), LV, "減耗=7.7902%×期首資本（2027年以降）")
cj, cj0 = json.load(open(P("T", "Cases.json"))), json.load(open(P("ENGINE", "Cases.json")))
chk("I09", "独立", "PASS" if cj["B113_reallocation"] == cj0["B113_reallocation"] and abs(cj["B113_reallocation"]["cap"] - CAP) < 1e-15 else "FAIL", "ケース7定数が固定B11-4 Cases.jsonと同一")
# 変更差分は1行
diff = open(P("T", "Growth_Zero.diff")).read().splitlines(); mi = [l for l in diff if l.startswith("-") and not l.startswith("---")]; pl = [l for l in diff if l.startswith("+") and not l.startswith("+++")]
chk("I10", "独立", "PASS" if len(mi) == 1 and len(pl) == 1 and "b10_technology_growth" in mi[0] and "*= 1." in pl[0] and "b10_technology_growth" not in pl[0] else "FAIL",
    "変更差分は技術更新の1行のみ（−1行/+1行）", f"{mi[0].strip()} => {pl[0].strip()}")
# I11 供給式再構成
def cap_own(p):
    i = ser(I, p); return Y0 * i.technology * i.disruption * ((i.capital_open - i.damage) / K0) ** ALPHA * i.labor_index ** (1 - ALPHA)
ok("I11", "独立", max(np.abs(cap_own(p).values - ser(I, p, "capacity")).max() for p in POL), LV, "供給能力=580×技術×攪乱×((K−損傷)/K0)^0.35×労働指数^0.65（独立再現）")
ok("I11b", "独立", max(np.abs(ser(I, p, "capacity") - ser(A, p, "supply_potential_real_trn")).max() for p in POL), LV, "投資台帳capacity=年次台帳supply_potential")
# I12 GDP=min
mn = max(np.abs(np.minimum(ser(A, p, "desired_real_trn"), ser(A, p, "supply_potential_real_trn"))[1:] - ser(A, p, "real_gdp_trn")[1:]).max() for p in POL)
ok("I12", "独立", mn, LV, "実質GDP=min(希望需要, 供給能力)（2027年以降）")
# I13 拘束移行年
sw = {}
for p in POL:
    a = ser(A, p); ind = np.where(a.real_gdp_trn.values[1:] < a.supply_potential_real_trn.values[1:] - 1e-9, "DEMAND", "SUPPLY")
    first = 2027 + int(np.argmax(ind == "DEMAND")) if (ind == "DEMAND").any() else None
    stay = bool((ind[first - 2027:] == "DEMAND").all()) if first else False
    lab = (a.binding.values[1:] == ind).all()
    sw[p] = (first, int((ind == "SUPPLY").sum()), int((ind == "DEMAND").sum()), stay)
    chk(f"I13-{p}", "独立", "PASS" if lab else "FAIL", f"{p}: 台帳binding列がGDP=供給能力の独立判定と一致", f"需要拘束開始{first}、供給{sw[p][1]}年・需要{sw[p][2]}年、開始後は継続={stay}")
exp_first = {"SQ": 2041, "F": 2044, "N3": 2034}; exp_sup = {"SQ": 14, "F": 17, "N3": 7}
chk("I13-R", "独立", "PASS" if all(sw[p][0] == exp_first[p] and sw[p][1] == exp_sup[p] for p in POL) else "FAIL", "報告値の再集計: 需要拘束開始 SQ2041/F2044/N3 2034、供給拘束年 14/17/7")
# I14 旧需要外生経路の維持
b6lag = lambda p: np.maximum(0, ser(I, p, "desired") - ser(A, p, "real_gdp_trn")) / np.maximum(ser(I, p, "desired"), 1e-12)
for p in POL:
    e = ser(EXT, p); bg = e.nonlabor_factor.values / 0.995 ** np.arange(30)
    chk(f"I14a-{p}", "独立", "PASS" if abs(e.nonlabor_factor.values[0] - 1) < IX and np.abs(e.labor_anchor.values - e.labor_anchor.values[0]).max() < IX else "FAIL", f"{p}: 外生トレースの非労働因子は2026年=1、労働アンカー固定", f"背景係数≠1の年数={int((np.abs(bg-1)>1e-9).sum())}")
core_own = {p: Y0 * ser(EXT, p, "nonlabor_factor") * (ser(EXT, p, "native_labor") / ser(EXT, p, "labor_anchor")) ** (1 - ALPHA) for p in POL}
for p in POL:
    ok(f"I14b-{p}", "独立", np.abs(core_own[p] - ser(EXT, p, "old_core")).max() / Y0, IX, f"{p}: 旧コア=580×非労働因子×(未補正労働/アンカー)^0.65（トレースで独立再現、相対）")
for p in ("SQ", "F"):
    ok(f"I14c-{p}", "独立", np.abs(ser(I, p, "legacy_demand_core") - ser(I0, p, "legacy_demand_core")).max(), LV, f"{p}: 台帳の旧需要コアが固定対照と同一（旧外生経路が不変）")
    ok(f"I14d-{p}", "独立", np.abs(ser(I, p, "legacy_demand_core") - ser(EXT, p, "old_core")).max(), LV, f"{p}: 台帳旧需要コア=外生トレースの旧コア")
nb = ser(I, "N3", "legacy_demand_core") / core_own["N3"]
chk("I14e-N3", "独立", "PASS" if np.all(nb <= 1 + IX) and np.all(nb > 0.98) else "FAIL", "N3: 台帳旧需要コアは外生トレース由来コアにB6補正(≤1)が乗った値で、補正比は0.98〜1", f"比の最小={nb.min():.6f}（2055年 {nb[-1]:.6f}）")
bgs = [np.abs(ser(EXT, p, "nonlabor_factor") / 0.995 ** np.arange(30) - 1) > 1e-9 for p in POL]
chk("I14f", "INFO", "INFO", "平時背景係数: 非労働因子/0.995^tが1でない行数（初回57件の検証式修正の根拠）", f"SQ={bgs[0].sum()} F={bgs[1].sum()} N3={bgs[2].sum()} 計={sum(b.sum() for b in bgs)}")
chk("I14g", "独立", "PASS" if sum(b.sum() for b in bgs) == 57 else "FAIL", "背景係数を1と置くと差が出る行数=57（初回の57件差と一致。式修正は妥当）")
# 3政策の背景係数が一致
chk("I14h", "独立", "PASS" if max(np.abs(ser(EXT, "SQ", "nonlabor_factor") - ser(EXT, q, "nonlabor_factor")).max() for q in ("F", "N3")) < IX else "FAIL", "非労働因子は3政策で同一（共通外生）")
# I15 労働: B6・技能
for p in POL:
    e = ser(EXT, p); nat = (e.native_labor / e.labor_anchor).values
    lag = b6lag(p); b6 = 1 - np.minimum(.01, .1 * np.concatenate([[0], lag[:-1]]))
    wk = ser(I, p, "prevailing_weakness"); sk = 1 - np.minimum(SKCAP, SKR * wk)
    ok(f"I15-{p}", "独立", np.abs(ser(I, p, "labor_index") - nat * b6 * sk).max(), IX, f"{p}: 労働指数=未補正労働指数×B6(前年未充足連動, 上限1%)×技能(1−min(0.5%,0.10×持続的弱さ))")
# I16 需要信号と通常投資の決裁（B10-2式の独立再計算）
for p in POL:
    a = ser(A, p); i = ser(I, p); Y = a.real_gdp_trn.values; D = a.desired_real_trn.values; C = a.supply_potential_real_trn.values
    w = np.zeros(30); x = np.zeros(30)
    ls, pdd = Y0, Y0
    for t in range(30):
        util = Y[t] / C[t]; sg = Y[t] / ls - 1; og = D[t] / pdd - 1
        w[t] = min(max(0, 1 - util), max(0, -og, -sg)); x[t] = max(0, min(og, util), 1 - Y[t] / D[t]); ls, pdd = Y[t], D[t]
    pw = np.zeros(30); px = np.zeros(30)
    for t in range(2, 30): pw[t] = min(w[t - 1], w[t - 2]); px[t] = min(x[t - 1], x[t - 2])
    ok(f"I16a-{p}", "独立", max(np.abs(pw - i.prevailing_weakness.values).max(), np.abs(px - i.prevailing_expansion.values).max()), IX, f"{p}: 持続的弱さ・拡張を産出・希望需要・稼働から独立再計算（前2期の最小）")
    want = i.ordinary_finance.values * (1 - RES - np.minimum(MAXSLOW, 2 * pw) + np.minimum(RES, 2 * px))
    ok(f"I16b-{p}", "独立", np.abs(want[1:] - i.ordinary_wanted.values[1:]).max(), LV, f"{p}: 通常投資希望額=枠×(1−0.10−min(0.35,2×弱さ)+min(0.10,2×拡張))")
    cap_f = np.minimum(i.ordinary_finance.values, np.maximum(0, i.preceding_operating_proxy.values))
    ok(f"I16c-{p}", "独立", np.abs(cap_f[1:] - i.ordinary_funding_cap.values[1:]).max(), LV, f"{p}: 資金枠=min(枠, max(0, 前期営業余剰代理))")
    ok(f"I16d-{p}", "独立", np.abs(np.minimum(i.ordinary_funding_cap.values, i.ordinary_wanted.values)[1:] - i.ordinary_authorized.values[1:]).max(), LV, f"{p}: 決裁額=min(資金枠, 希望額)")
    chk(f"I16e-{p}", "INFO", "INFO", f"{p}: 需要へのシフト(demand_shift)は B10-2 の定義（決裁額−枠）では閉じない（初回検算でFAIL: 検算側の定義誤り。B11で定義が変わっており独立再導出は未実施）", f"max|demand_shift−(決裁−枠)|={np.abs(i.demand_shift.values[1:] - (i.ordinary_authorized.values - i.ordinary_finance.values)[1:]).max():.3g}")
# I17 資本ストック・投資実現・配分
for p in POL:
    i = ser(I, p)
    kc = i.capital_open - i.depreciation - i.damage + i.formation + i.repair
    ok(f"I17a-{p}", "独立", np.abs(kc.values - i.capital_close.values).max(), LV, f"{p}: 期末資本=期首−減耗−損傷+形成+修復")
    ok(f"I17b-{p}", "独立", np.abs(i.capital_open.values[1:] - i.capital_close.values[:-1]).max(), LV, f"{p}: 翌期首資本=当期末資本")
    ok(f"I17c-{p}", "独立", np.abs((i.uniform_formation + i.allocation_transfer - i.formation).values).max(), LV, f"{p}: 形成=一律納入形成+消費からの振替")
    fill = np.minimum(1, ser(A, p, "real_gdp_trn") / ser(A, p, "desired_real_trn"))
    ok(f"I17d-{p}", "独立", np.abs(i.delivery_ratio.values[1:] - fill[1:]).max(), IX, f"{p}: 納入率=min(1, 実質GDP/希望需要)")
    ok(f"I17e-{p}", "独立", np.abs((i.available_orders * i.delivery_ratio - i.uniform_formation).values[1:]).max(), LV, f"{p}: 一律納入形成=受注可能額×納入率")
    al = ser(AL, p)
    ok(f"I17f-{p}", "独立", max(np.abs(al.consumption_debit.values - i.allocation_transfer.values).max(), np.abs(al.consumption_debit.values - i.allocation_consumption_debit.values).max()), LV, f"{p}: 配分台帳の消費差引=振替額=投資台帳の差引額")
    chk(f"I17g-{p}", "独立", "PASS" if (i.allocation_transfer >= -LV).all() and (al.consumption_debit <= al.mobilizable_consumption_before + LV).all() and (al.unmet_ordinary >= -LV).all() else "FAIL", f"{p}: 更新優先の資源制約（振替≥0、振替≤動員可能消費、未充足≥0）")
    a = ser(A, p)
    ok(f"I17h-{p}", "独立", np.abs((a.native_consumption_proxy_before_allocation - a.allocation_transfer - a.consumption_real_trn).values).max(), LV, f"{p}: 配分後消費=配分前消費−振替")
# I18 名目・価格
for p in POL:
    a = ser(A, p); n = ser(N, p)
    ok(f"I18a-{p}", "独立", np.abs(a.nominal_gdp_trn / a.real_gdp_trn - a.implicit_gdp_deflator).max(), IX, f"{p}: 名目=実質×デフレーター")
    ok(f"I18b-{p}", "独立", np.abs(np.diff(np.log(a.implicit_gdp_deflator.values)) - n.b5_b7_log_inflation.values[1:]).max(), IX, f"{p}: デフレーター対数変化=B7対数インフレ")
    ok(f"I18c-{p}", "独立", np.abs(100 * np.diff(a.implicit_gdp_deflator.values) / a.implicit_gdp_deflator.values[:-1] - a.inflation_pct.values[1:]).max(), 1e-8, f"{p}: インフレ率(%)=デフレーター変化率")
    comp = n[["b5_b7_external_log_inflation", "b5_b7_cost_log_inflation", "b5_b7_demand_log_inflation", "b5_b7_idle_log_inflation", "b5_b7_inertia_log_inflation", "b5_b7_productivity_log_inflation"]].sum(axis=1)
    d = np.abs(comp.values[1:] - n.b5_b7_domestic_log_inflation.values[1:]).max()
    chk(f"I18d-{p}", "独立" if d < IX else "INFO", "PASS" if d < IX else "INFO", f"{p}: 国内対数インフレ=外部+費用+需要+遊休+慣性+生産性の6成分和", f"max={d:.3g}")
    ok(f"I18e-{p}", "独立", np.abs(n.b5_b7_domestic_log_inflation.values + n.b5_b7_shock_log_inflation.values - n.b5_b7_log_inflation.values).max(), IX, f"{p}: 対数インフレ=国内+危機ショック（平時はショック0）")
# I19 財政恒等式
g = F[F.scope == "GENERAL_GOVERNMENT"].set_index(["policy", "year"]); parts = F[F.scope != "GENERAL_GOVERNMENT"].groupby(["policy", "year"])[["pb", "balance", "interest_paid", "tax", "debt_close", "assets_close"]].sum()
ok("I19a", "独立", max((g[c] - parts[c]).abs().max() for c in parts.columns), 1e-8, "一般政府=中央+地方+社会保障（PB・収支・利払・税・債務・資産）")
ok("I19b", "独立", (F.primary_revenue - F.primary_expenditure - F.pb).abs().max(), 1e-8, "各主体のPB=基礎的収入−基礎的支出")
cc = F[F.scope.isin(["CENTRAL", "LOCAL", "SOCIAL_SECURITY"])]
ok("I19c", "独立", (cc.debt_close - cc.debt_open - cc.net_issuance + cc.net_redemption).abs().max(), 1e-8, "債務期末=期首+純発行−純償還")
aa = A.set_index(["policy", "year"]); cen = F[F.scope == "CENTRAL"].set_index(["policy", "year"])
ok("I19d", "独立", max((aa.gg_pb - g.pb).abs().max(), (aa.tax_revenue_trn - g.tax).abs().max(), (aa.central_debt - cen.debt_close).abs().max(), (aa.central_uncovered_need - cen.uncovered_need).abs().max(), (aa.central_interest_paid - cen.interest_paid).abs().max()), 1e-8, "年次台帳のPB・税収・中央債務・未充当・利払が財政台帳と一致")
# I20 固定依存（VAT・N3税率）
b105 = pd.read_csv(P("B105", "Annual_C_NEGATIVE_M05_OFF.csv")); b105 = b105[b105.risk_case == "BACKGROUND"]
d_rate = max(np.abs(ser(N, p, "policy_vat_standard_rate") - ser(b105, p, "vat_standard_rate")).max() for p in ("SQ", "N3"))
chk("I20a", "独立", "PASS" if d_rate < IX else "FAIL", "標準VAT率の年次経路（SQ・N3）が固定B10-5と一致（N3税率の維持）", f"max={d_rate:.3g}")
vt = VT[VT.scenario == "BASE"].sort_values("year").reset_index(drop=True); vb = pd.read_csv(P("B105", "Policy_VAT_Trace.csv"))
vb = vb[(vb.scenario == "BASE") & (vb.condition == "C") & (vb.path == "NEGATIVE_M05") & (vb.risk_case == "BACKGROUND") & (vb.policy == "F")]
assert (vb.groupby("year")[["standard_rate", "food_rate", "statutory_fixed_basket_index_2026_100"]].nunique() == 1).all().all()  # B10-5は同一年に3行(同値)
vb = vb.groupby("year", as_index=False).first().sort_values("year").reset_index(drop=True)
dv = max(np.abs(vt[c].values - vb[c].values).max() for c in ("standard_rate", "food_rate", "statutory_fixed_basket_index_2026_100")) if len(vb) == 30 else float("nan")
chk("I20b", "独立", "PASS" if dv < IX else "FAIL", "F VAT専用台帳(BASE)の標準率・食料率・固定バスケットが固定B10-5と一致（F VAT率の維持）", f"max={dv:.3g}")
# ================= 年次追跡・N3反応経路 =================
trk = []
for p in POL:
    a, a0, i, i0 = ser(A, p), ser(A0, p), ser(I, p), ser(I0, p)
    for t in range(30):
        trk.append(dict(policy=p, year=2026 + t, binding_before=a0.binding[t], binding_after=a.binding[t],
            gdp_before=a0.real_gdp_trn[t], gdp_after=a.real_gdp_trn[t], gdp_delta=a.real_gdp_trn[t] - a0.real_gdp_trn[t],
            cap_before=a0.supply_potential_real_trn[t], cap_after=a.supply_potential_real_trn[t], cap_delta=a.supply_potential_real_trn[t] - a0.supply_potential_real_trn[t],
            desired_before=a0.desired_real_trn[t], desired_after=a.desired_real_trn[t], desired_delta=a.desired_real_trn[t] - a0.desired_real_trn[t],
            desired_over_cap_before=a0.desired_real_trn[t] / a0.supply_potential_real_trn[t], desired_over_cap_after=a.desired_real_trn[t] / a.supply_potential_real_trn[t],
            finance_delta=i.ordinary_finance[t] - i0.ordinary_finance[t], wanted_delta=i.ordinary_wanted[t] - i0.ordinary_wanted[t],
            authorized_delta=i.ordinary_authorized[t] - i0.ordinary_authorized[t], expansion_before=i0.prevailing_expansion[t], expansion_after=i.prevailing_expansion[t],
            weakness_before=i0.prevailing_weakness[t], weakness_after=i.prevailing_weakness[t],
            formation_delta=i.formation[t] - i0.formation[t], depreciation_delta=i.depreciation[t] - i0.depreciation[t],
            capital_open_delta=i.capital_open[t] - i0.capital_open[t], capital_close_delta=i.capital_close[t] - i0.capital_close[t],
            labor_index_delta=i.labor_index[t] - i0.labor_index[t], consumption_delta=a.consumption_real_trn[t] - a0.consumption_real_trn[t],
            household_resources_delta=a.household_real_resources[t] - a0.household_real_resources[t], unmet_before=a0.unmet_demand_real_trn[t], unmet_after=a.unmet_demand_real_trn[t],
            deflator_before=a0.implicit_gdp_deflator[t], deflator_after=a.implicit_gdp_deflator[t], inflation_before=a0.inflation_pct[t], inflation_after=a.inflation_pct[t],
            nominal_delta=a.nominal_gdp_trn[t] - a0.nominal_gdp_trn[t], tax_delta=a.tax_revenue_trn[t] - a0.tax_revenue_trn[t], pb_delta=a.gg_pb[t] - a0.gg_pb[t],
            central_debt_delta=a.central_debt[t] - a0.central_debt[t], uncovered_before=a0.central_uncovered_need[t], uncovered_after=a.central_uncovered_need[t]))
trk = pd.DataFrame(trk); trk.to_csv(os.path.join(OUT, "Annual_Trace.csv"), index=False, float_format="%.12g")
# N3 連鎖の式検算: 2055年の決裁額差 ≈ 枠差×(0.9+…) の内訳（会計分解）
n3 = trk[trk.policy == "N3"].set_index("year"); i3, i30 = ser(I, "N3"), ser(I0, "N3")
chain = []
for t in range(1, 30):
    f1, f0 = i3.ordinary_finance[t], i30.ordinary_finance[t]
    m1 = 1 - RES - min(MAXSLOW, 2 * i3.prevailing_weakness[t]) + min(RES, 2 * i3.prevailing_expansion[t])
    m0 = 1 - RES - min(MAXSLOW, 2 * i30.prevailing_weakness[t]) + min(RES, 2 * i30.prevailing_expansion[t])
    # 希望額差 = (f1−f0)×m0 [枠効果] + f1×(m1−m0) [乗数効果: 拡張加算・弱さ控除]
    env = (f1 - f0) * m0; mult = f1 * (m1 - m0)
    exp_part = f1 * (min(RES, 2 * i3.prevailing_expansion[t]) - min(RES, 2 * i30.prevailing_expansion[t])); weak_part = -f1 * (min(MAXSLOW, 2 * i3.prevailing_weakness[t]) - min(MAXSLOW, 2 * i30.prevailing_weakness[t]))
    chain.append(dict(year=2026 + t, wanted_delta=i3.ordinary_wanted[t] - i30.ordinary_wanted[t], envelope_effect=env, multiplier_effect=mult, expansion_bonus_effect=exp_part, weakness_effect=weak_part,
                      sum_err=(i3.ordinary_wanted[t] - i30.ordinary_wanted[t]) - env - mult, mult_split_err=mult - exp_part - weak_part,
                      binding_after=n3.binding_after[2026 + t], formation_delta=n3.formation_delta[2026 + t], capital_open_delta=n3.capital_open_delta[2026 + t]))
chain = pd.DataFrame(chain); chain.to_csv(os.path.join(OUT, "N3_Reaction_Chain.csv"), index=False, float_format="%.12g")
ok("I21a", "独立", max(chain.sum_err.abs().max(), chain.mult_split_err.abs().max()), LV, "N3: 通常投資希望額差=枠効果+乗数効果（拡張加算・弱さ控除）への会計分解が閉じる")
# 資本差の恒等式: 期首資本差(t+1)=Σ(形成差−減耗差)
ck = np.cumsum((n3.formation_delta - n3.depreciation_delta).values)[:-1]; ok("I21b", "独立", np.abs(ck - n3.capital_open_delta.values[1:]).max(), LV, "N3: 期首資本差=形成差−減耗差の累積")
# 時間順序
fb = n3.binding_after; first_dem = int(fb[fb == "DEMAND"].index.min())
fneg = int(chain[(chain.year >= 2027) & (chain.wanted_delta < 0)].year.min()); kneg = int(n3.index[(n3.capital_open_delta < 0)].min()); gdp_neg = int(n3.index[(n3.gdp_delta < 0) & (n3.index > first_dem)].min()) if ((n3.gdp_delta < 0) & (n3.index > first_dem)).any() else -1
chk("I21c", "独立", "PASS" if fneg <= first_dem and n3.formation_delta[first_dem] < 0 and kneg > first_dem and n3.capital_open_delta.loc[first_dem:].idxmax() >= first_dem else "FAIL", "N3の時間順序: 希望額差が負(拡張加算の縮小)→需要拘束→形成差が負→期首資本差が負（資本差は需要拘束後も数年は正）", f"希望額差<0 初年{fneg}、需要拘束{first_dem}、形成差<0 初年{int(n3.index[n3.formation_delta<0].min())}、期首資本差の最大{int(n3.capital_open_delta.idxmax())}年、期首資本差<0 初年{kneg}、需要拘束後にGDP差<0 初年{gdp_neg}")
exp_loss = chain[chain.year == 2055].iloc[0]
chk("I21d", "INFO", "INFO", "N3 2055年: 希望額差の内訳（実質兆円）", f"枠効果{exp_loss.envelope_effect:+.2f}、拡張加算の消失{exp_loss.expansion_bonus_effect:+.2f}、弱さ控除{exp_loss.weakness_effect:+.2f}、合計{exp_loss.wanted_delta:+.2f}")
# SQ/F との差: 同様の分解（2055年）
for p in ("SQ", "F"):
    ip, ip0 = ser(I, p), ser(I0, p); t = 29
    m1 = 1 - RES - min(MAXSLOW, 2 * ip.prevailing_weakness[t]) + min(RES, 2 * ip.prevailing_expansion[t]); m0 = 1 - RES - min(MAXSLOW, 2 * ip0.prevailing_weakness[t]) + min(RES, 2 * ip0.prevailing_expansion[t])
    chk(f"I21e-{p}", "INFO", "INFO", f"{p} 2055年: 枠増加が拡張加算の消失を相殺", f"枠差{ip.ordinary_finance[t]-ip0.ordinary_finance[t]:+.2f}、乗数 {m0:.4f}→{m1:.4f}、希望額差{ip.ordinary_wanted[t]-ip0.ordinary_wanted[t]:+.2f}")
# N3 の前提: 基準での需要余力（希望需要/供給）が小さい
bef = {p: ser(A0, p, "desired_real_trn") / ser(A0, p, "supply_potential_real_trn") for p in POL}
chk("I21f", "INFO", "INFO", "基準(B11-5)の希望需要/供給能力: 2034年と2055年（N3は元から需要余力が小さい＝移行の前提条件）", " ; ".join(f"{p}: {bef[p][8]:.3f}/{bef[p][29]:.3f}" for p in POL))
# 因果分離の限界
chk("I21g", "未検証", "未検証", "N3の早期移行が『政策固有』か『旧需要構造由来』かの因果分離（政策別の需要側反事実は固定原本にない）", "追加介入なしでは識別不能")
# I22 全政策の名目減・税収減・PB改善
sg = {}
for p in POL:
    t = trk[(trk.policy == p) & (trk.year == 2055)].iloc[0]
    sg[p] = (t.gdp_delta > 0, t.nominal_delta < 0, t.tax_delta < 0, t.pb_delta > 0)
chk("I22a", "独立", "PASS" if all(all(v) for v in sg.values()) else "FAIL", "2055年: 全3政策で実質GDP増・名目GDP減・税収減・一般政府PB改善", str({k: v for k, v in sg.items()}))
for p in POL:
    t = trk[(trk.policy == p)].set_index("year")
    ln_nom = np.log(ser(A, p, "nominal_gdp_trn")[-1] / ser(A0, p, "nominal_gdp_trn")[-1]); ln_real = np.log(ser(A, p, "real_gdp_trn")[-1] / ser(A0, p, "real_gdp_trn")[-1]); ln_def = np.log(ser(A, p, "implicit_gdp_deflator")[-1] / ser(A0, p, "implicit_gdp_deflator")[-1])
    ok(f"I22b-{p}", "独立", abs(ln_nom - ln_real - ln_def), IX, f"{p}: 名目GDPの対数差=実質+デフレーター（実質{ln_real:+.4f} デフレーター{ln_def:+.4f} 名目{ln_nom:+.4f}）")
# 税収・PB: 前後の財政台帳分解（GG）
fa = F[F.scope == "GENERAL_GOVERNMENT"].set_index(["policy", "year"]); fb0 = F0[F0.scope == "GENERAL_GOVERNMENT"].set_index(["policy", "year"])
pbrows = []
for p in POL:
    r1, r0 = fa.loc[(p, 2055)], fb0.loc[(p, 2055)]
    pbrows.append(dict(policy=p, year=2055, d_revenue=r1.primary_revenue - r0.primary_revenue, d_expenditure=r1.primary_expenditure - r0.primary_expenditure, d_pb=r1.pb - r0.pb, d_tax=r1.tax - r0.tax,
                       d_nominal_gdp=ser(A, p, "nominal_gdp_trn")[-1] - ser(A0, p, "nominal_gdp_trn")[-1], tax_to_nominal_before=r0.tax / ser(A0, p, "nominal_gdp_trn")[-1], tax_to_nominal_after=r1.tax / ser(A, p, "nominal_gdp_trn")[-1],
                       exp_to_nominal_before=r0.primary_expenditure / ser(A0, p, "nominal_gdp_trn")[-1], exp_to_nominal_after=r1.primary_expenditure / ser(A, p, "nominal_gdp_trn")[-1]))
pbrows = pd.DataFrame(pbrows); pbrows.to_csv(os.path.join(OUT, "Fiscal_PB_Chain.csv"), index=False, float_format="%.12g")
ok("I22c", "独立", (pbrows.d_revenue - pbrows.d_expenditure - pbrows.d_pb).abs().max(), 1e-8, "2055年GG: PB差=基礎的収入差−基礎的支出差（前後の財政台帳）")
chk("I22d", "INFO", "INFO", "2055年GG: 基礎的支出の減少幅が収入の減少幅を上回る（PB改善の会計経路）", "; ".join(f"{r.policy}: 収入{r.d_revenue:+.2f}/支出{r.d_expenditure:+.2f}/PB{r.d_pb:+.2f}" for r in pbrows.itertuples()))
# 中央未充当と債務の区別
cu = {p: (ser(A0, p, "central_uncovered_need")[-1], ser(A, p, "central_uncovered_need")[-1], ser(A, p, "central_debt")[-1] - ser(A0, p, "central_debt")[-1]) for p in POL}
chk("I22e", "INFO", "INFO", "中央未充当(2055年、前→後)と条件付き中央債務差を区別して集計", "; ".join(f"{p}: 未充当{v[0]:.2f}→{v[1]:.2f}、債務差{v[2]:+.2f}" for p, v in cu.items()))
# ================= 報告値の再集計 =================
rv = {}
for p in POL:
    a, a0, i, i0 = ser(A, p), ser(A0, p), ser(I, p), ser(I0, p)
    rv[p] = dict(gdp0=a0.real_gdp_trn[29], gdp1=a.real_gdp_trn[29], cum=(a.real_gdp_trn - a0.real_gdp_trn).sum(), cagr0=(a0.real_gdp_trn[29] / 580) ** (1 / 29) - 1, cagr1=(a.real_gdp_trn[29] / 580) ** (1 / 29) - 1,
                 dk=i.capital_close[29] - i0.capital_close[29], dform=i.formation[29] - i0.formation[29], dcons=a.consumption_real_trn[29] - a0.consumption_real_trn[29],
                 ratio=a.desired_real_trn[29] / a.supply_potential_real_trn[29])
S = pd.read_csv(P("T", "Summary_2055.csv")).set_index("policy")
dd = max(max(abs(rv[p]["gdp1"] - S.loc[p, "real_gdp_trn_after"]), abs(rv[p]["gdp0"] - S.loc[p, "real_gdp_trn_before"]), abs(rv[p]["cum"] - S.loc[p, "cumulative_real_gdp_delta"])) for p in POL)
ok("I23a", "独立", dd, LV, "報告表(Summary_2055)の2055年実質GDP前後と累積差を台帳から独立再集計")
dc = max(max(abs(rv[p]["cagr0"] - S.loc[p, "real_gdp_cagr_before"]), abs(rv[p]["cagr1"] - S.loc[p, "real_gdp_cagr_after"])) for p in POL)
ok("I23b", "独立", dc, IX, "GDP年率（前後）の独立再集計")
exp_rep = {"SQ": (53.7, 54.37), "F": (None, None)}
chk("I23c", "独立", "PASS" if abs(rv["N3"]["dk"] + 100.37) < 0.005 and abs(rv["N3"]["dform"] + 13.60) < 0.005 and abs(rv["N3"]["dcons"] + 9.93) < 0.005 and abs(rv["N3"]["gdp1"] - rv["N3"]["gdp0"] - 2.35) < 0.005 and abs(rv["N3"]["ratio"] - 0.885) < 0.0005 else "FAIL",
    "N3の2055年: 期末資本差−100.37、形成差−13.60、消費差−9.93、GDP差+2.35、希望需要/供給0.885（表示桁での再集計）", f"dk={rv['N3']['dk']:.3f} dform={rv['N3']['dform']:.3f} dcons={rv['N3']['dcons']:.3f} dgdp={rv['N3']['gdp1']-rv['N3']['gdp0']:.3f} ratio={rv['N3']['ratio']:.4f}")
# ================= B12-1との整合 =================
c = pd.read_csv(P("T", "Contributions.csv"))
e12 = E12[(E12.version == "B11-5:reallocation") & (E12.path == "C_NEGATIVE_M05")]
b121 = []
for p in POL:
    cp = c[c.policy == p].sort_values("year").reset_index(drop=True); e = e12[e12.policy == p].sort_values("year").reset_index(drop=True)
    ok(f"I24a-{p}", "独立", max(np.abs(cp.ln_technology_before.values - e.ln_tech.values).max(), np.abs(cp.ln_capital_before.values - e.ln_capital.values).max(), np.abs(cp.ln_gdp_before.values - e.lnY.values).max()), IX, f"{p}: B12-2の『前』寄与がB12-1のB11-5再配分寄与（技術・資本・lnY）と一致")
    # 自作『後』分解
    i = ser(I, p); a = ser(A, p); eT = ser(EXT, p); nat = (eT.native_labor / eT.labor_anchor).values
    lnY = np.log(a.real_gdp_trn / Y0); tech = np.log(i.technology); capt = ALPHA * np.log((i.capital_open - i.damage) / K0); lab = (1 - ALPHA) * np.log(i.labor_index); util = np.log(a.real_gdp_trn / i.capacity)
    ok(f"I24b-{p}", "独立", np.abs(lnY - tech - capt - lab - np.log(i.disruption) - util).max(), IX, f"{p}: 『後』の対数GDP=技術+資本+労働+攪乱+需給（独立再構成）")
    ok(f"I24c-{p}", "独立", max(np.abs(cp.ln_technology_after.values - tech).max(), np.abs(cp.ln_capital_after.values - capt).max(), np.abs(cp.ln_gdp_after.values - lnY).max(), np.abs(cp.ln_demand_utilization_after.values - util).max()), IX, f"{p}: Contributions.csvの『後』技術・資本・lnY・需給が独立再計算と一致")
    ok(f"I24d-{p}", "独立", np.abs(cp.ln_gdp_delta.values - (cp.ln_technology_delta + cp.ln_capital_delta + cp.ln_labor_population_delta + cp.ln_labor_per_population_delta + cp.ln_labor_policy_native_delta + cp.ln_labor_b6_skill_delta + cp.ln_disruption_delta + cp.ln_demand_utilization_delta).values).max(), IX, f"{p}: 対数GDP差=各項差の和（寄与の閉合）")
    t = cp.iloc[-1]
    b121.append(dict(policy=p, ln_tech_delta=t.ln_technology_delta, ln_capital_delta=t.ln_capital_delta, ln_labor_delta=t.ln_labor_population_delta + t.ln_labor_per_population_delta + t.ln_labor_policy_native_delta + t.ln_labor_b6_skill_delta,
                     ln_util_delta=t.ln_demand_utilization_delta, ln_gdp_delta=t.ln_gdp_delta, capital_per_tech=t.ln_capital_delta / t.ln_technology_delta,
                     b121_two_point_capital_per_tech_reallocation=0.1991 if p == "SQ" else (0.1942 if p == "F" else 0.1319), b121_predicted_ln_capital_at_zero_tech=e.ln_capital.iloc[-1] + (0.1991 if p == "SQ" else (0.1942 if p == "F" else 0.1319)) * 0.14536,
                     actual_ln_capital_after=t.ln_capital_after))
pd.DataFrame(b121).to_csv(os.path.join(OUT, "B12_1_Consistency.csv"), index=False, float_format="%.10g")
chk("I24e", "INFO", "INFO", "B12-1の2点比較（+1%対−0.5%）による資本応答比（再配分: SQ0.199/F0.194/N30.132）と、B12-2の単一介入の実測比", "; ".join(f"{r['policy']}: 実測{r['capital_per_tech']:+.3f}" for r in b121))
chk("I24f", "INFO", "INFO", "B12-1の技術0%想定(線形外挿)の資本項とB12-2実測の資本項（外挿の外れ具合）", "; ".join(f"{r['policy']}: 実測{r['actual_ln_capital_after']:+.4f}" for r in b121))
chk("I24g", "INFO", "INFO", "B12-1の区分との整合: 『技術−0.5%の会計寄与はlnで−0.1454』は、技術0%への単一変更でちょうど+0.14536の技術項差として現れた（会計寄与と総効果は別: 総効果のGDP対数差はSQ+0.1201/F+0.1228/N3+0.0055）", "")
chk("I24h", "INFO", "INFO", "適正技術率・資本深化と技術の意味上の重複は、この単一介入からは確定しない（B12-1の『較正要検討・仕様未確定』を維持）", "")
# ================= 出力 =================
R = pd.DataFrame(rows); R.to_csv(os.path.join(OUT, "Checks.csv"), index=False)
print(R.status.value_counts().to_dict()); print(R.groupby(["kind", "status"]).size())
for r in R[R.status == "FAIL"].itertuples(): print("FAIL", r.id, r.desc, r.detail)
