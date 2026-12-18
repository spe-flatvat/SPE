"""B12-3 独立検算・N3需要消費構造精査（自作コード。納品済みRun_Expansion/Analyze_Expansion/B11 Analyze等は読み込まない）。
使い方: python3 -I Check.py <入力ルート> <出力ディレクトリ>
入力ルート: T(B12-3納品原本) B5(B11-5固定対照) T2(B12-2固定成果) R1,R2(再現のnativeディレクトリ) REGEN(固定分析の再生成出力) ENGINE(B11-4) B105(B10-5)
事前宣言の許容: 実質兆円水準 1e-6、指数・対数・比 1e-9、バイト比較は完全一致。
構造精査の近似照合（B11-5のb5列が無いため仮定を置く項目）の許容: 0.05実質兆円。事後に緩めない。"""
import sys, os, json, hashlib
import numpy as np, pandas as pd

ROOT, OUT = sys.argv[1], sys.argv[2]
P = lambda *a: os.path.join(ROOT, *a)
os.makedirs(OUT, exist_ok=True)
LV, IX, APX = 1e-6, 1e-9, 0.05
Y0, ALPHA = 580.0, 0.35
K0 = 2.8387741187228124 * 580
DELTA, CAP = 0.07790225103535901, 0.2576219467189541
RES, MAXSLOW, SKR, SKCAP = 0.10, 0.35, 0.10, 0.005
LAMC, MPC, DOM, FB, INC = 0.6, 0.72, 0.8, 0.08, 0.6      # 旧N3モデルの固定定数（固定ソースから転記。独立再導出ではない）
CON26 = 0.454874699 + 1.739274699 + 83.016974096
rows = []
def chk(cid, kind, status, desc, detail=""): rows.append(dict(id=cid, kind=kind, status=status, desc=desc, detail=detail))
def ok(cid, kind, val, tol, desc, extra=""): chk(cid, kind, "PASS" if val <= tol else "FAIL", desc, f"max={val:.3g} tol={tol:g} {extra}".strip())
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()

# ---------------- 読み込み ----------------
def n3(df): return df[df.policy == "N3"].sort_values("year").set_index("year")
def pol(df, p): return df[df.policy == p].sort_values("year").set_index("year")
A3 = pd.read_csv(P("T", "Annual.csv")); I3 = pd.read_csv(P("T", "Investment.csv")); F3 = pd.read_csv(P("T", "Fiscal.csv")); AL3 = pd.read_csv(P("T", "Allocation.csv"))
N3n = pd.read_csv(P("T", "Native_Annual.csv")).set_index("year"); EX = pd.read_csv(P("T", "Expansion_Trace.csv")).set_index("year")
FX = pd.read_csv(P("T", "Fixed_Expansion.csv")).set_index("year"); CMP = pd.read_csv(P("T", "Comparison.csv")).set_index("year"); RC = pd.read_csv(P("T", "Reaction_Chain.csv")).set_index("year")
A5 = pd.read_csv(P("B5", "Annual", "C_NEGATIVE_M05__B113_reallocation__BACKGROUND.csv")); I5 = pd.read_csv(P("B5", "Investment", "B113_reallocation__C_NEGATIVE_M05__BACKGROUND.csv"))
F5 = pd.read_csv(P("B5", "Fiscal", "B113_reallocation__C_NEGATIVE_M05__BACKGROUND.csv"))
A2 = pd.read_csv(P("T2", "Annual.csv")); I2 = pd.read_csv(P("T2", "Investment.csv")); N2all = pd.read_csv(P("T2", "Native_Annual.csv")); EXT2 = pd.read_csv(P("T2", "External_Path_Trace.csv"))
N2 = n3(N2all).copy()
a3, a5, a2 = n3(A3), n3(A5), n3(A2); i3, i5, i2 = n3(I3), n3(I5), n3(I2)

# ================= R: 固定ランナー再現（同一コード） =================
rep = []
def cmp_files(label, a, b):
    ea, eb = os.path.exists(a), os.path.exists(b)
    same = ea and eb and sha(a) == sha(b) and os.path.getsize(a) == os.path.getsize(b)
    rep.append(dict(label=label, a=a.replace(ROOT, "<ROOT>"), b=b.replace(ROOT, "<ROOT>"), same_bytes=same,
                    size_a=os.path.getsize(a) if ea else "", size_b=os.path.getsize(b) if eb else "", sha_a=sha(a) if ea else "", sha_b=sha(b) if eb else ""))
    return same
for r in ("R1", "R2"):
    s = [cmp_files(f"native {r}: {a} vs delivered {b}", P(r, a), P("T", b)) for a, b in (("Schedule.json", "Native_Schedule.json"), ("Dependencies.json", "Native_Dependencies.json"), ("Validation.json", "Native_Validation.json"))]
    chk(f"R-{r}a", "再現", "PASS" if all(s) else "FAIL", f"固定ランナー再実行 {r}: スケジュール・依存・検証の3ファイルが納品原本と実バイト一致", f"{sum(s)}/3")
# BASE台帳はN3行のみ納品（Native_Annual/Fiscal）。全90行/360行の実行出力からN3行を抽出し、納品と値一致（形式は固定分析の再生成で別途バイト比較）
for r in ("R1", "R2"):
    full = pd.read_csv(P(r, "Annual_BASE.csv")); sub = full[full.policy == "N3"].reset_index(drop=True); dl = pd.read_csv(P("T", "Native_Annual.csv"))
    chk(f"R-{r}b", "再現", "PASS" if sub.equals(dl) and len(full) == 90 else "FAIL", f"{r}: BASE台帳90行のN3 30行が納品Native_Annual（256列）と値一致", f"rows={len(full)}")
    ff = pd.read_csv(P(r, "Fiscal_BASE.csv")); fs = ff[ff.policy == "N3"].reset_index(drop=True); fd = pd.read_csv(P("T", "Native_Fiscal.csv"))
    chk(f"R-{r}c", "再現", "PASS" if fs.equals(fd) and len(ff) == 360 else "FAIL", f"{r}: BASE財政台帳360行のN3 120行が納品Native_Fiscalと値一致", f"rows={len(ff)}")
same12 = [cmp_files(f"R1 vs R2 {n}", P("R1", n), P("R2", n)) for n in ("Annual_BASE.csv", "Fiscal_BASE.csv", "Annual_VAT_OFF.csv", "Fiscal_VAT_OFF.csv", "VAT_Trace.csv")]
chk("R-DET", "再現", "PASS" if all(same12) else "FAIL", "2回の独立実行でBASE・内部評価・VAT台帳が実バイト一致（決定的）", f"{sum(same12)}/5")
regen = sorted(f for f in os.listdir(P("REGEN")) if os.path.isfile(P("REGEN", f)))
m = [cmp_files(f"regenerated {f}", P("REGEN", f), P("T", f)) for f in regen if os.path.exists(P("T", f))]
chk("R-REGEN", "再現", "PASS" if all(m) and len(m) == len(regen) else "FAIL", "固定Analyze_Expansion再実行の出力が納品原本と実バイト一致", f"{sum(m)}/{len(m)}（出力{len(regen)}）")
val = json.load(open(P("T", "Validation.json")))
chk("R-VAL", "再現", "PASS" if val["fixed_failures"] == 0 and val["focused_failures"] == 0 else "FAIL", "納品Validation.json: 固定照合・追加照合の失敗0（固定分析の再生成でも同値）", f"fixed={val['fixed_checks']} focused={val['focused_checks']} diag_series={val['diagnostic_series']} diag_rows={val['diagnostic_rows']} internal_SQF={val['internal_base_SQ_F_rows']} VAT_OFF={val['internal_VAT_OFF_rows']}")
# 内部評価（別計上）: 内部SQ/F 60行と、VAT_OFF 90行への介入非適用
full = pd.read_csv(P("R1", "Annual_BASE.csv")); vo = pd.read_csv(P("R1", "Annual_VAT_OFF.csv"))
col = "b5_b10_b123_applied_expansion"
chk("R-INT1", "再現（内部評価・別計上）", "PASS" if full[full.policy != "N3"][col].isna().all() and (col not in vo.columns or vo[col].isna().all()) and len(vo) == 90 else "FAIL", "内部SQ・F（BASE 60行）とVAT_OFF補助計算（90行）に適用拡張加算の記録が無い（介入非適用）", f"SQ/F rows={int((full.policy!='N3').sum())} VAT_OFF rows={len(vo)} VAT_OFF列に適用E記録={col in vo.columns}")
sf = full[full.policy != "N3"].sort_values(["policy", "year"]).reset_index(drop=True); s2 = N2all[N2all.policy != "N3"].sort_values(["policy", "year"]).reset_index(drop=True)
common = [c for c in sf.columns if c in s2.columns and pd.api.types.is_numeric_dtype(sf[c]) and pd.api.types.is_numeric_dtype(s2[c]) and sf[c].dtype != bool and s2[c].dtype != bool]
dif = max(float(np.nanmax(np.abs(sf[c].values - s2[c].values))) if sf[c].notna().any() else 0. for c in common)
chk("R-INT2", "再現（内部評価・別計上）", "PASS" if dif <= LV else "FAIL", "内部SQ・Fの数値列がB12-2固定成果と一致（介入の影響なし）", f"比較列{len(common)} 行{len(sf)} セル{len(common)*len(sf)} 最大差{dif:.3g}")
pd.DataFrame(rep).to_csv(os.path.join(OUT, "Reproduction_Comparison.csv"), index=False)

# ================= I: 独立検算 =================
# I01 年次鍵・収束・アンカー・保存照合
chk("I01", "独立", "PASS" if list(a3.index) == list(range(2026, 2056)) and len(A3) == 30 and set(A3.policy) == {"N3"} else "FAIL", "診断系列はN3・C/−0.5%・BACKGROUND・30年次（2026–2055）、重複欠落なし")
chk("I02", "独立", "PASS" if A3.converged.astype(str).str.lower().isin(["true", "1", "1.0"]).all() else "FAIL", "全30行で収束フラグ真")
ok("I03", "独立", max(abs(a3.real_gdp_trn[2026] - 580), abs(a3.nominal_gdp_trn[2026] - 600)), LV, "2026年アンカー実質580・名目600")
man = pd.read_csv(P("T", "Manifest.csv")); bad = [r.path for r in man.itertuples() if sha(P("T", r.path)) != r.sha256 or os.path.getsize(P("T", r.path)) != r.bytes]
chk("I04", "独立", "PASS" if not bad and len(man) == 25 else "FAIL", "納品Manifest（自身・SHA256SUMSを除く25行）の実バイト・サイズ一致", f"不一致={bad}")
sums = [l.split("  ", 1) for l in open(P("T", "SHA256SUMS.txt")).read().splitlines()]
bad = [p for h, p in sums if sha(P("T", p)) != h]
chk("I05", "独立", "PASS" if not bad and len(sums) == 26 and "Manifest.csv" in [p for _, p in sums] and "SHA256SUMS.txt" not in [p for _, p in sums] else "FAIL", "SHA256SUMS（26行、Manifestを含み自身を含まない）の全件一致", f"件数={len(sums)} 不一致={bad}")
# I10 介入の範囲: 固定対照のEを独立に再計算して固定表と比較
pe5, pw5 = i5.prevailing_expansion.values, i5.prevailing_weakness.values
E5 = np.minimum(RES, 2 * pe5)
ok("I10a", "独立", np.abs(E5 - FX.fixed_expansion.values).max(), IX, "固定E表=min(0.10, 2×B11-5同年の持続的拡張指標)（B11-5投資台帳から独立再抽出）")
w5 = i5.ordinary_finance.values * (1 - RES - np.minimum(MAXSLOW, 2 * pw5) + E5)
ok("I10b", "独立", np.abs(w5[1:] - i5.ordinary_wanted.values[1:]).max(), LV, "B11-5の通常投資希望額=枠×(1−0.10−min(0.35,2×弱さ)+E)（E抽出の根拠式。2027年以降）")
ok("I10c", "独立", np.abs(N3n.b5_b10_b123_applied_expansion.values - E5).max(), IX, "ネイティブ台帳の適用E＝B11-5同年E（全30年）")
ok("I10d", "独立", np.abs(EX.applied_E.values - E5).max(), IX, "Expansion_Trace.applied_E＝B11-5同年E")
# 自然E（B12-3自身の動学）を産出・希望需要・稼働から独立再計算
Y, D, C = a3.real_gdp_trn.values, a3.desired_real_trn.values, a3.supply_potential_real_trn.values
w = np.zeros(30); x = np.zeros(30); ls, pdd = Y0, Y0
for t in range(30):
    util = Y[t] / C[t]; sg = Y[t] / ls - 1; og = D[t] / pdd - 1
    w[t] = min(max(0, 1 - util), max(0, -og, -sg)); x[t] = max(0, min(og, util), 1 - Y[t] / D[t]); ls, pdd = Y[t], D[t]
pw = np.zeros(30); px = np.zeros(30)
for t in range(2, 30): pw[t] = min(w[t - 1], w[t - 2]); px[t] = min(x[t - 1], x[t - 2])
ok("I11a", "独立", max(np.abs(pw - i3.prevailing_weakness.values).max(), np.abs(px - i3.prevailing_expansion.values).max()), IX, "B12-3の持続的弱さ・拡張指標を産出・希望需要・稼働から独立再計算（前2期の最小）")
nat = np.minimum(RES, 2 * px)
ok("I11b", "独立", np.abs(nat - N3n.b5_b10_b123_natural_expansion.values).max(), IX, "自然E=min(0.10, 2×B12-3自身の持続的拡張指標)（独立再計算）")
ok("I11c", "独立", np.abs(nat - EX.natural_E.values).max(), IX, "Expansion_Trace.natural_Eが独立再計算と一致")
wanted = i3.ordinary_finance.values * (1 - RES - np.minimum(MAXSLOW, 2 * pw) + E5)
ok("I11d", "独立", np.abs(wanted[1:] - i3.ordinary_wanted.values[1:]).max(), LV, "B12-3の通常投資希望額=枠×(1−0.10−min(0.35,2×弱さ)+固定E)（Eのみ置換）")
chk("I11e", "INFO", "INFO", "適用Eが自然Eと異なる年数（置換の実効年）", f"{int((np.abs(E5-nat)>1e-12).sum())}/30年。自然E=0の年は{int((nat==0).sum())}、適用Eが0.10の年は{int((np.abs(E5-0.10)<1e-12).sum())}")
cap_f = np.minimum(i3.ordinary_finance.values, np.maximum(0, i3.preceding_operating_proxy.values))
ok("I11f", "独立", np.abs(cap_f[1:] - i3.ordinary_funding_cap.values[1:]).max(), LV, "資金枠=min(枠, max(0, 前期営業余剰代理))")
ok("I11g", "独立", np.abs(np.minimum(i3.ordinary_funding_cap.values, i3.ordinary_wanted.values)[1:] - i3.ordinary_authorized.values[1:]).max(), LV, "決裁額=min(資金枠, 希望額)")
ok("I11h", "独立", np.abs(i3.ordinary_finance.values[1:] - CAP * Y[:-1]).max(), LV, "通常投資枠=0.2576219×前年実質GDP（枠係数の維持）")
ok("I11i", "独立", np.abs(i3.technology.values - 1).max(), IX, "供給技術指数が全年で1（B12-2仕様の維持）")
# 介入が通常投資希望式だけであること: 他の設定がB12-2と一致
cj3, cj2 = json.load(open(P("T", "Cases.json"))), json.load(open(P("T2", "Cases.json")))
chk("I12a", "独立", "PASS" if cj3 == cj2 else "FAIL", "ケース7定数（Cases.json）がB12-2と同一")
chk("I12b", "独立", "PASS" if json.load(open(P("T", "Native_Dependencies.json"))) == json.load(open(P("T2", "Native_Dependencies.json"))) and json.load(open(P("T", "Native_Schedule.json"))) == json.load(open(P("T2", "Native_Schedule.json"))) else "FAIL", "実行スケジュール・固定依存（案7・更新優先・F1・追加発行OFF等）がB12-2と同一")
for c, nm in (("legacy_demand_core", "旧需要コア"), ("labor_index", "労働指数")):
    pass
ex2 = n3(EXT2)
ok("I12c", "独立", max(np.abs(EX[c].values - ex2[c2].values).max() for c, c2 in (("nonlabor_factor", "nonlabor_factor"), ("population", "population"), ("labor_native", "native_labor"), ("labor_anchor", "labor_anchor"), ("old_core_native", "old_core"))), 1e-6, "外生トレース（非労働因子・人口・未補正労働・旧コア）がB12-2固定外生トレースと一致（旧需要外生経路・人口・労働の維持）")
core_own = Y0 * EX.nonlabor_factor * (EX.labor_native / EX.labor_anchor) ** (1 - ALPHA)
ok("I12d", "独立", np.abs(core_own - EX.old_core_native).max() / Y0, IX, "旧コア=580×非労働因子×(未補正労働/アンカー)^0.65（独立再現）")
ok("I12e", "独立", np.abs(i3.legacy_demand_core.values / core_own.values - 1).max(), 0.02, "台帳の旧需要コアはトレースの旧コアにB6補正(≤2%)が乗った値", f"最大乖離比{np.abs(i3.legacy_demand_core.values / core_own.values - 1).max():.4f}")
# I13 供給式・GDP=min・拘束
cap_own = Y0 * i3.technology * i3.disruption * ((i3.capital_open - i3.damage) / K0) ** ALPHA * i3.labor_index ** (1 - ALPHA)
ok("I13a", "独立", np.abs(cap_own - i3.capacity).max(), LV, "供給能力=580×技術×攪乱×((K−損傷)/K0)^0.35×労働指数^0.65（独立再現）")
ok("I13b", "独立", np.abs(np.minimum(D, C)[1:] - Y[1:]).max(), LV, "実質GDP=min(希望需要, 供給能力)")
ind = np.where(Y[1:] < C[1:] - 1e-9, "DEMAND", "SUPPLY"); first = 2027 + int(np.argmax(ind == "DEMAND"))
chk("I13c", "独立", "PASS" if (a3.binding.values[1:] == ind).all() and first == 2035 and (ind == "SUPPLY").sum() == 8 and (ind[first - 2027:] == "DEMAND").all() else "FAIL", "拘束区分の独立判定: 最初の需要拘束2035年、供給拘束8年、以後継続", f"first={first} supply={int((ind=='SUPPLY').sum())}")
# 労働指数
lag = np.maximum(0, i3.desired.values - Y) / np.maximum(i3.desired.values, 1e-12); b6 = 1 - np.minimum(.01, .1 * np.concatenate([[0], lag[:-1]]))
sk = 1 - np.minimum(SKCAP, SKR * i3.prevailing_weakness.values); nat_l = (EX.labor_native / EX.labor_anchor).values
ok("I13d", "独立", np.abs(i3.labor_index.values - nat_l * b6 * sk).max(), IX, "労働指数=未補正労働指数×B6(前年未充足連動, 上限1%)×技能(1−min(0.5%,0.10×持続的弱さ))")
# 資本恒等式・形成・納入・配分
kc = i3.capital_open - i3.depreciation - i3.damage + i3.formation + i3.repair
ok("I14a", "独立", np.abs(kc - i3.capital_close).max(), LV, "期末資本=期首−減耗−損傷+形成+修復")
ok("I14b", "独立", np.abs(i3.capital_open.values[1:] - i3.capital_close.values[:-1]).max(), LV, "翌期首資本=当期末資本")
ok("I14c", "独立", np.abs(i3.depreciation.values[1:] - DELTA * i3.capital_open.values[1:]).max(), LV, "減耗=7.7902%×期首資本")
ok("I14d", "独立", np.abs((i3.uniform_formation + i3.allocation_transfer - i3.formation).values).max(), LV, "形成=一律納入形成+消費からの振替")
fill = np.minimum(1, Y / D)
ok("I14e", "独立", np.abs(i3.delivery_ratio.values[1:] - fill[1:]).max(), IX, "納入率=min(1, 実質GDP/希望需要)")
ok("I14f", "独立", np.abs((i3.available_orders * i3.delivery_ratio - i3.uniform_formation).values[1:]).max(), LV, "一律納入形成=受注可能額×納入率")
al = AL3.set_index("year")
ok("I14g", "独立", max(np.abs(al.consumption_debit.values - i3.allocation_transfer.values).max(), np.abs(al.consumption_debit.values - i3.allocation_consumption_debit.values).max()), LV, "配分台帳の消費差引=振替額=投資台帳の差引額")
chk("I14h", "独立", "PASS" if (i3.allocation_transfer >= -LV).all() and (al.consumption_debit <= al.mobilizable_consumption_before + LV).all() and (al.unmet_ordinary >= -LV).all() else "FAIL", "更新優先の資源制約（振替≥0、振替≤動員可能消費、未充足≥0）")
ok("I14i", "独立", np.abs((a3.native_consumption_proxy_before_allocation - a3.allocation_transfer - a3.consumption_real_trn).values).max(), LV, "配分後消費=配分前消費−振替")
# 価格・名目・財政
ok("I15a", "独立", np.abs(a3.nominal_gdp_trn / a3.real_gdp_trn - a3.implicit_gdp_deflator).max(), IX, "名目=実質×デフレーター")
ok("I15b", "独立", np.abs(np.diff(np.log(a3.implicit_gdp_deflator.values)) - N3n.b5_b7_log_inflation.values[1:]).max(), IX, "デフレーター対数変化=B7対数インフレ")
ok("I15c", "独立", np.abs(N3n.b5_b7_domestic_log_inflation.values + N3n.b5_b7_shock_log_inflation.values - N3n.b5_b7_log_inflation.values).max(), IX, "対数インフレ=国内+ショック（平時0）")
g = F3[F3.scope == "GENERAL_GOVERNMENT"].set_index("year"); parts = F3[F3.scope != "GENERAL_GOVERNMENT"].groupby("year")[["pb", "balance", "interest_paid", "tax", "debt_close", "assets_close"]].sum()
ok("I16a", "独立", max((g[c] - parts[c]).abs().max() for c in parts.columns), 1e-8, "一般政府=中央+地方+社会保障（PB・収支・利払・税・債務・資産）")
ok("I16b", "独立", (F3.primary_revenue - F3.primary_expenditure - F3.pb).abs().max(), 1e-8, "各主体のPB=基礎的収入−基礎的支出")
cc = F3[F3.scope.isin(["CENTRAL", "LOCAL", "SOCIAL_SECURITY"])]
ok("I16c", "独立", (cc.debt_close - cc.debt_open - cc.net_issuance + cc.net_redemption).abs().max(), 1e-8, "債務期末=期首+純発行−純償還")
cen = F3[F3.scope == "CENTRAL"].set_index("year")
ok("I16d", "独立", max((a3.gg_pb - g.pb).abs().max(), (a3.tax_revenue_trn - g.tax).abs().max(), (a3.central_debt - cen.debt_close).abs().max(), (a3.central_uncovered_need - cen.uncovered_need).abs().max()), 1e-8, "年次台帳のPB・税収・中央債務・未充当が財政台帳と一致")
b105 = pd.read_csv(P("B105", "Annual_C_NEGATIVE_M05_OFF.csv")); b105 = b105[(b105.risk_case == "BACKGROUND") & (b105.policy == "N3")].sort_values("year")
d_rate = np.abs(N3n.policy_vat_standard_rate.values - b105.vat_standard_rate.values).max()
chk("I16e", "独立", "PASS" if d_rate < IX else "FAIL", "N3の標準VAT率の年次経路が固定B10-5と一致（N3税率の維持）", f"max={d_rate:.3g}")

# ================= 三者比較 =================
V = {"B115": (a5, i5), "B122": (a2, i2), "B123": (a3, i3)}
def g_(v, c): return V[v][0][c]
t3 = {}
t3["gdp55"] = [g_(v, "real_gdp_trn")[2055] for v in V]; t3["cum"] = [g_(v, "real_gdp_trn").sum() for v in V]
t3["des55"] = [g_(v, "desired_real_trn")[2055] for v in V]; t3["cap55"] = [g_(v, "supply_potential_real_trn")[2055] for v in V]
t3["form55"] = [V[v][1].formation[2055] for v in V]; t3["kc55"] = [V[v][1].capital_close[2055] for v in V]
t3["cons55"] = [g_(v, "consumption_real_trn")[2055] for v in V]; t3["res55"] = [g_(v, "household_real_resources")[2055] for v in V]
t3["tax55"] = [g_(v, "tax_revenue_trn")[2055] for v in V]; t3["pb55"] = [g_(v, "gg_pb")[2055] for v in V]; t3["nom55"] = [g_(v, "nominal_gdp_trn")[2055] for v in V]
t3["defl55"] = [g_(v, "implicit_gdp_deflator")[2055] for v in V]
exp = dict(gdp55=10.80, cum=166.24, form55=14.66, kc55=107.25, cons55=-2.25, res55=2.45, tax55=1.44, pb55=2.37, nom55=13.68)
dd = {k: t3[k][2] - t3[k][1] for k in exp}
chk("I20a", "独立", "PASS" if all(abs(round(dd[k], 2) - exp[k]) < 0.0051 for k in exp) else "FAIL", "B12-3−B12-2の2055年差・累積差を独立再集計（報告値と丸め内一致）", "; ".join(f"{k}:{dd[k]:+.3f}" for k in exp))
chk("I20b", "独立", "PASS" if abs(t3["cap55"][2] - 495.98) < 0.005 and abs(t3["des55"][2] - 439.88) < 0.005 and abs(t3["cap55"][2] - t3["des55"][2] - 56.11) < 0.0051 else "FAIL", "2055年のB12-3供給能力495.98・希望需要439.88・差56.11を再集計", f"cap={t3['cap55'][2]:.4f} des={t3['des55'][2]:.4f}")
tech_arith = i5.capacity.values / 0.995 ** np.arange(30)
gap55 = tech_arith[-1] - a2.real_gdp_trn[2055]; cumref = tech_arith.sum() - a5.real_gdp_trn.sum()
chk("I20c", "独立", "PASS" if abs(tech_arith[-1] - 493.49) < 0.005 and abs(gap55 / (gap55) - 1) < 1 and abs((t3['gdp55'][2] - t3['gdp55'][1]) / gap55 - 0.168) < 0.0006 else "FAIL", "技術項のみを算術的に外した会計参照（B11-5供給能力/0.995^t）。2055年493.49、B12-2の不足64.42、回復率16.8%を再集計", f"ref={tech_arith[-1]:.3f} 不足(B12-2)={gap55:.3f} 回復率={(t3['gdp55'][2]-t3['gdp55'][1])/gap55:.4f}")
cum_gap = tech_arith.sum() - a2.real_gdp_trn.sum()
chk("I20d", "独立", "PASS" if abs((t3["cum"][2] - t3["cum"][1]) / cum_gap - 0.161) < 0.001 else "FAIL", "累積の回復率16.1%（+166.24／+1,033.41）を再集計（会計参照との差であり因果的上限ではない）", f"累積不足={cum_gap:.2f} 回復率={(t3['cum'][2]-t3['cum'][1])/cum_gap:.4f}")
chk("I20e", "独立", "PASS" if abs(t3["kc55"][2] - t3["kc55"][0] - 6.87) < 0.005 and (i3.capital_close.values >= i5.capital_close.values - 1e-9).all() else "FAIL", "B12-3の期末資本はB11-5を全期間で下回らず、2055年は+6.87", f"2055差={t3['kc55'][2]-t3['kc55'][0]:+.3f} 最小差={(i3.capital_close.values-i5.capital_close.values).min():+.3f}")
lowf = [2026 + k for k in range(30) if i3.formation.values[k] < i5.formation.values[k] - 1e-9]
chk("I20f", "INFO", "INFO", "実現形成がB11-5を下回る年（B12-3）", f"{lowf}")
# 2033/34/38/55 の時間順序
tmo = {y: dict(dE=E5[y - 2026] - nat[y - 2026], dgdp=a3.real_gdp_trn[y] - a2.real_gdp_trn[y], dform=i3.formation[y] - i2.formation[y], dK=i3.capital_close[y] - i2.capital_close[y], bind3=a3.binding[y], bind2=a2.binding[y]) for y in (2033, 2034, 2035, 2038, 2055)}
chk("I21a", "独立", "PASS" if abs(tmo[2033]["dgdp"]) < LV and tmo[2033]["dform"] > 0 and tmo[2033]["dE"] > 0.05 and tmo[2034]["dgdp"] > 10 and tmo[2034]["bind2"] == "DEMAND" and tmo[2034]["bind3"] == "SUPPLY" and tmo[2035]["bind3"] == "DEMAND" else "FAIL",
    "時間順序: 2033年はGDP差0で形成差が正（Eの差が現れ資本が積み増し）→2034年にB12-2は需要拘束、B12-3は供給拘束でGDP差+10→2035年にB12-3も需要拘束", "; ".join(f"{y}: dE={v['dE']:+.4f} dGDP={v['dgdp']:+.2f} d形成={v['dform']:+.2f} d期末資本={v['dK']:+.2f} {v['bind2']}/{v['bind3']}" for y, v in tmo.items()))
# 希望額差の分解（B12-2→B12-3）
f2, f3 = i2.ordinary_finance, i3.ordinary_finance
ww2 = np.minimum(MAXSLOW, 2 * i2.prevailing_weakness); ww3 = np.minimum(MAXSLOW, 2 * i3.prevailing_weakness)
e2 = np.minimum(RES, 2 * i2.prevailing_expansion); e3 = pd.Series(E5, index=i3.index)
dfn, dEe, dW = f3 - f2, e3 - e2, ww3 - ww2
dec = pd.DataFrame(dict(finance=dfn * (1 - RES - ww2 + e2), E=f2 * dEe, weakness=-f2 * dW, cross=dfn * (dEe - dW)))
tot = dec.sum(axis=1)
ok("I22a", "独立", np.abs(tot.values[1:] - (i3.ordinary_wanted - i2.ordinary_wanted).values[1:]).max(), 1e-9, "希望額差=枠差×旧率+旧枠×(E差−弱さ差)+交差項（恒等式、再構成誤差）")
chk("I22b", "独立", "PASS" if all(abs(dec.loc[2055, k] - v) < 0.0006 for k, v in dict(finance=2.442, E=11.117, weakness=0.808, cross=0.298).items()) else "FAIL", "2055年の希望額差14.665の内訳（枠2.442／E 11.117／弱さ控除0.808／交差0.298）を独立再分解", f"{dec.loc[2055].round(3).to_dict()} 計={tot[2055]:.3f}")

# ================= N3需要・消費構造精査 =================
d3 = N3n.b5_b7_adjusted_deflator; d2n = N2.b5_b7_adjusted_deflator
# S1 家計賃金式（B10-3 Income.py）の独立再現: 総賃金(ギャップ前)=0.6×580×生産性^0.5×労働指数×デフレーター×賃金リセット、生産性=供給能力/580/労働指数
def wage_parts(N, cap):
    L = N.b5_effective_labor_index; prod = cap / Y0 / L; gb = 0.6 * Y0 * prod ** 0.5 * L * N.b5_b7_adjusted_deflator * N.b5_b7_wage_reset_factor
    return prod, gb, gb - 0.6 * cap * N.b5_b7_adjusted_deflator
for nm, N, ii in (("B12-3", N3n, i3), ("B12-2", N2, i2)):
    prod, gb, adj = wage_parts(N, ii.capacity)
    ok(f"S1a-{nm}", "独立", np.abs(prod - N.b5_productivity_index).max(), IX, f"{nm}: 賃金式の生産性指数=供給能力/580/労働指数（コアは旧需要コアでなく供給能力）")
    ok(f"S1b-{nm}", "独立", np.abs(gb - N.b5_wage_bill_before_gap).max(), 1e-9, f"{nm}: ギャップ前賃金総額=0.6×580×生産性^0.5×労働指数×デフレーター×賃金リセット（賃金弾力性0.5）")
    ok(f"S1c-{nm}", "独立", np.abs(adj - N.b5_wage_resource_adjustment).max(), 1e-9, f"{nm}: 賃金資源調整=ギャップ前賃金総額−0.6×供給能力×デフレーター")
    ok(f"S1d-{nm}", "独立", np.abs(N.b5_inherited_lagged_income - FB * N.b5_lagged_gap * N.b5_b7_adjusted_deflator).max(), 1e-9, f"{nm}: 持ち越し所得=0.08×前年ギャップ×デフレーター")
    gap_own = (ii.capacity.values[:-1] - 0) * 0
    gp = (a3 if nm == "B12-3" else a2).real_gdp_trn.values[:-1] - ii.capacity.values[:-1]
    ok(f"S1e-{nm}", "独立", np.abs(N.b5_lagged_gap.values[1:] - gp).max(), 1e-9, f"{nm}: 前年ギャップ=前年実質GDP−前年供給能力（供給拘束では0、需要拘束では負）")
# S2 家計資源の接続: 名目資源の差=0.6×デフレーター×供給能力差+b4現金差（B11-5→B12-2の2027年）
res_n = lambda a, nm: a.household_real_resources
y = 2027; d_ = d2n[y]; rs = N2.b5_b7_wage_reset_factor[y]; pen = N2.b5_pension_real_delta[y]
share = (N2.b5_household_contribution_real_delta / N2.b5_real_contribution_delta).loc[2027:]
chk("S2a", "独立", "PASS" if share.max() - share.min() < 1e-9 else "FAIL", "家計の保険料負担割合は年によらず一定（B10-3の動的保険料）", f"{share.iloc[0]:.6f}")
sh = float(share.iloc[0])
def b4cash(cap, L, d, rs_, pen_, lagged=0.0):
    gb = 0.6 * Y0 * (cap / Y0 / L) ** 0.5 * L * d * rs_; adj = gb - 0.6 * cap * d
    contrib = CON26 / (0.6 * 600.) * (gb + lagged); real = (contrib / (d / (600. / 580.)) - CON26) / (600. / 580.)
    return adj + (pen_ - real * sh) * d, adj
c2_, adj2_ = b4cash(i2.capacity[y], i2.labor_index[y], d_, rs, pen); c5_, adj5_ = b4cash(i5.capacity[y], i5.labor_index[y], d_, rs, pen)
ok("S2b", "独立", abs(c2_ - (N2.b5_cash_adjustment[y] + N2.b5_wage_resource_adjustment[y])), 1e-9, "B12-2・2027年: b4現金=家計現金調整+賃金資源調整を独立再構成（動的保険料式）")
dres = (a2.household_real_resources[y] - a5.household_real_resources[y]) * d_
inc = (dres - (c2_ - c5_)) / ((i2.capacity[y] - i5.capacity[y]) * d_)
chk("S2c", "独立", "PASS" if abs(inc - INC) < 1e-5 else "FAIL", "B11-5→B12-2・2027年の家計名目資源差=0.6×デフレーター×供給能力差+b4現金差（暗黙の所得シェア=固定0.6）", f"暗黙シェア={inc:.7f} Δ資源={dres:.4f} 0.6dΔcap={0.6*d_*(i2.capacity[y]-i5.capacity[y]):.4f} Δb4現金={c2_-c5_:.4f}")
# S3 消費の増分目標（旧N3モデル）: consumption_increment = C−基準C、増分目標 = (増分−0.4×前年増分)/0.6
def inc_target(I):
    x = I.consumption_increment.values; t = np.zeros(30)
    for k in range(1, 30): t[k] = (x[k] - (1 - LAMC) * x[k - 1]) / LAMC
    return pd.Series(t, index=I.index)
T5, T2, T3 = inc_target(i5), inc_target(i2), inc_target(i3)
chk("S3a", "INFO", "INFO", "消費の部分調整係数0.6・限界消費性向0.72・国内比率0.8・所得フィードバック0.08・家計所得シェア0.6は旧N3モデルの固定ソースから転記（本検算での独立導出なし）", "")
nat3 = a3.native_consumption_proxy_before_allocation; nat2 = a2.native_consumption_proxy_before_allocation; nat5 = a5.native_consumption_proxy_before_allocation
bd = {v: (V[v][0].native_consumption_proxy_before_allocation - V[v][1].consumption_increment) for v in V}
chk("S3b", "INFO", "INFO", "基準消費（配分前消費−消費増分）は版間で完全には一致しない（初回検算では同一と仮定してFAIL: 検算側の仕様誤り）。B12-2とB12-3は全年同一、B11-5との差は物価・配分の影響を含む未分解項", f"B12-3−B12-2最大差={float(np.abs(bd['B123']-bd['B122']).max()):.3g}; B12-2−B11-5: 2033={float((bd['B122']-bd['B115'])[2033]):+.3f} 2040={float((bd['B122']-bd['B115'])[2040]):+.3f} 2055={float((bd['B122']-bd['B115'])[2055]):+.3f}")
# 増分目標の経路別分解（B12-2とB12-3は完全、B11-5は賃金リセット係数をB12-2と同じと仮定した近似）
fb_ch = lambda N: MPC * DOM * FB * N.b5_lagged_gap
def chan(N, I, d, cap_s=None):
    ks = [k for k in I.index if k >= 2027]
    b = np.array([b4cash(I.capacity[k], I.labor_index[k], d[k], N.b5_b7_wage_reset_factor[k], N.b5_pension_real_delta[k], N.b5_inherited_lagged_income[k])[0] for k in ks])
    return pd.Series(MPC * DOM * b / d.loc[ks].values, index=ks).reindex(I.index).fillna(0.0)
ch2, ch3 = chan(N2, i2, d2n), chan(N3n, i3, d3)
ok("S3c", "独立", max(np.abs(ch3.loc[2027:] - MPC * DOM * (N3n.b5_cash_adjustment + N3n.b5_wage_resource_adjustment).loc[2027:] / d3.loc[2027:]).max(), np.abs(ch2.loc[2027:] - MPC * DOM * (N2.b5_cash_adjustment + N2.b5_wage_resource_adjustment).loc[2027:] / d2n.loc[2027:]).max()), 1e-9, "b4現金（動的保険料式＋賃金資源調整）の独立再構成がネイティブの現金調整列と全年一致（B12-2・B12-3）")
d5 = a5.implicit_gdp_deflator
ch5 = chan(N2, i5, d5)       # 近似: B11-5のネイティブb5列が無いため、賃金リセット係数・年金差・持ち越し所得はB12-2の同年値で代用（持ち越し所得は0に置換）
ch5 = pd.Series([MPC * DOM * b4cash(i5.capacity[k], i5.labor_index[k], d5[k], N2.b5_b7_wage_reset_factor[k], N2.b5_pension_real_delta[k], 0.0)[0] / d5[k] if k >= 2027 else 0.0 for k in i5.index], index=i5.index)
dT25 = (T2 - T5).loc[2027:]; pred25 = (ch2 - ch5).loc[2027:]
chk("S3d", "独立", "PASS" if abs(dT25[2027] - pred25[2027]) < 1e-9 else "FAIL", "B11-5→B12-2・2027年: 消費の増分目標差の100%が『b4現金（賃金資源調整＋保険料）』経路で説明される（物価差0・ギャップ0・外の項なし）", f"目標差={dT25[2027]:.6f} 予測={pred25[2027]:.6f}")
r_pre = (dT25.loc[2028:2033] - pred25.loc[2028:2033])
chk("S3e", "INFO", "INFO", "B11-5→B12-2・2028–2033年: 目標差のうちb4現金経路の近似で説明される割合（B11-5のb5列が無いため賃金リセット係数をB12-2で代用した近似）", f"説明割合={float((pred25.loc[2028:2033]/dT25.loc[2028:2033]).min()):.3f}〜{float((pred25.loc[2028:2033]/dT25.loc[2028:2033]).max()):.3f}、未説明の目標差={r_pre.round(3).to_dict()}")
dT32 = (T3 - T2).loc[2027:]; pred32 = (ch3 - ch2).loc[2027:] + (fb_ch(N3n) - fb_ch(N2)).loc[2027:]
rem32 = dT32 - pred32
chk("S3f", "INFO", "INFO", "B12-2→B12-3の消費増分目標差の分解（b4現金＋ギャップ帰還）と未説明残差（基準名目項/物価の項。基準側の名目目標水準が台帳に無く分解不能）", f"2040: 目標差{dT32[2040]:+.3f} = b4現金{(ch3-ch2)[2040]:+.3f} + ギャップ帰還{(fb_ch(N3n)-fb_ch(N2))[2040]:+.3f} + 残差{rem32[2040]:+.3f}; 2055: {dT32[2055]:+.3f} = {(ch3-ch2)[2055]:+.3f} + {(fb_ch(N3n)-fb_ch(N2))[2055]:+.3f} + {rem32[2055]:+.3f}")
# S4 希望需要の勘定: 希望=旧コア+需要シフト+未分解残差U、U=配分前消費−基準消費(版共通)+小さい項
U = {v: V[v][0].desired_real_trn - V[v][1].legacy_demand_core - V[v][1].demand_shift for v in V}
ok("S4a", "独立", max(np.abs(U["B123"] - RC.unattributed_desired_B123).max(), np.abs(U["B122"] - RC.unattributed_desired_B122).max(), np.abs(U["B115"] - RC.unattributed_desired_B115).max()), 1e-6, "未分解残差U=希望需要−旧需要コア−需要シフト（納品Reaction_Chainの定義を独立再計算）")
Cref = {v: V[v][0].native_consumption_proxy_before_allocation - U[v] for v in V}
chk("S4b", "INFO", "INFO", "U≈配分前消費−基準消費（Cref）の版間差の大きさ（初回検算では許容0.05の一致を期待してFAIL: 恒等式でない近似を恒等式として検査した検算側の仕様誤り。許容は緩めず、判定でなく測定値として記録）", f"最大版間差 B12-3/B12-2={np.abs(Cref['B123']-Cref['B122']).max():.4f} B12-2/B11-5={np.abs(Cref['B122']-Cref['B115']).max():.4f}（2055年: {(Cref['B122']-Cref['B115'])[2055]:+.4f}）")
chk("S4c", "INFO", "INFO", "B12-2→B12-3: Uの差と配分前消費の差の最大乖離（希望需要の消費成分は配分前消費に概ね等しいが、0.05を超える年がある。希望需要の消費以外の小項が未分解）", f"最大乖離={np.abs((U['B123']-U['B122'])-(nat3-nat2)).max():.4f}（{int(np.abs((U['B123']-U['B122'])-(nat3-nat2)).idxmax())}年）")
chk("S4d", "INFO", "INFO", "B11-5→B12-2: Uの差と配分前消費差の乖離（納品の『未分解残差』のうち消費以外の項。容量吸収・民間投資等の旧N3モデルの項を含むが台帳に列が無く未分解）", f"2040={((U['B122']-U['B115'])-(nat2-nat5))[2040]:+.3f} 2055={((U['B122']-U['B115'])-(nat2-nat5))[2055]:+.3f}")
# 需要拘束の原因（2055年）: 供給能力−希望需要=供給能力−旧コア−シフト−U
gapd = {v: V[v][0].supply_potential_real_trn[2055] - V[v][0].desired_real_trn[2055] for v in V}
chk("S5a", "独立", "PASS" if abs(gapd["B123"] - 56.11) < 0.006 and abs(V["B123"][0].supply_potential_real_trn[2055] - V["B123"][1].legacy_demand_core[2055] - V["B123"][1].demand_shift[2055] - U["B123"][2055] - gapd["B123"]) < LV else "FAIL", "2055年B12-3の需要超過不足=供給能力−(旧コア+シフト+U)=56.11を独立再構成", f"供給能力{V['B123'][0].supply_potential_real_trn[2055]:.2f} − 旧コア{V['B123'][1].legacy_demand_core[2055]:.2f} − シフト{V['B123'][1].demand_shift[2055]:.2f} − U{U['B123'][2055]:+.2f}")
# SQ/F との対比（B12-2−B11-5、内部評価でなく固定成果の台帳）
for pnm in ("SQ", "F", "N3"):
    p2, p5 = pol(A2, pnm), pol(A5, pnm)
    ci, c5i = pol(I2, pnm), pol(I5, pnm)
    chk(f"S6-{pnm}", "INFO", "INFO", f"{pnm}: B12-2−B11-5（2055年）", f"Δ消費={p2.consumption_real_trn[2055]-p5.consumption_real_trn[2055]:+.2f} Δ配分前消費={p2.native_consumption_proxy_before_allocation[2055]-p5.native_consumption_proxy_before_allocation[2055]:+.2f} Δ振替={p2.allocation_transfer[2055]-p5.allocation_transfer[2055]:+.2f} Δ家計資源={p2.household_real_resources[2055]-p5.household_real_resources[2055]:+.2f} Δデフレーター={p2.implicit_gdp_deflator[2055]-p5.implicit_gdp_deflator[2055]:+.4f} Δ希望={p2.desired_real_trn[2055]-p5.desired_real_trn[2055]:+.2f} 消費が負になる最初の年={next((y for y in p2.index if p2.consumption_real_trn[y]<p5.consumption_real_trn[y]-1e-9), None)}")
# 更新優先の消費振替
tr = {v: V[v][0].allocation_transfer for v in V}
chk("S7", "INFO", "INFO", "更新優先方式による消費振替（N3）: 振替額（2040/2055）と、消費差に占める振替差の寄与", f"B11-5 {tr['B115'][2040]:.2f}/{tr['B115'][2055]:.2f}、B12-2 {tr['B122'][2040]:.2f}/{tr['B122'][2055]:.2f}、B12-3 {tr['B123'][2040]:.2f}/{tr['B123'][2055]:.2f}。B12-2−B11-5の2055年消費差{(a2.consumption_real_trn-a5.consumption_real_trn)[2055]:+.2f}＝配分前消費差{(nat2-nat5)[2055]:+.2f}−振替差{(tr['B122']-tr['B115'])[2055]:+.2f}")
ok("S7b", "独立", np.abs(((a2.consumption_real_trn - a5.consumption_real_trn) - ((nat2 - nat5) - (tr["B122"] - tr["B115"]))).values).max(), LV, "消費差＝配分前消費差−振替差の恒等式（B12-2対B11-5、全年）")

# ---- 消費差の経路別累積（部分調整フィルタを線形に適用: Δincr_t = 0.4Δincr_{t-1} + 0.6ΔT_t） ----
def accumulate(x):
    out = np.zeros(30)
    for k in range(1, 30): out[k] = (1 - LAMC) * out[k - 1] + LAMC * x[k]
    return out
def chan_table(name, dT, b4, fb):
    res = dT - b4 - fb
    t = pd.DataFrame(dict(year=range(2026, 2056), d_target=dT.values, b4cash=b4.values, gap_feedback=fb.values, residual=res.values))
    for c in ("d_target", "b4cash", "gap_feedback", "residual"): t["cum_" + c] = accumulate(t[c].values)
    t["recon_err"] = t.cum_d_target - t.cum_b4cash - t.cum_gap_feedback - t.cum_residual
    t.insert(0, "pair", name); return t
t1 = chan_table("B12-2_minus_B11-5", (T2 - T5), (ch2 - ch5), fb_ch(N2))
t2 = chan_table("B12-3_minus_B12-2", (T3 - T2), (ch3 - ch2), (fb_ch(N3n) - fb_ch(N2)))
cc_ = pd.concat([t1, t2]); cc_.to_csv(os.path.join(OUT, "Consumption_Channel_Accumulation.csv"), index=False)
ok("S8a", "独立", max(cc_.recon_err.abs().max(), np.abs(t1.cum_d_target.values - (i2.consumption_increment - i5.consumption_increment).values).max(), np.abs(t2.cum_d_target.values - (i3.consumption_increment - i2.consumption_increment).values).max()), 1e-9, "増分目標差を部分調整フィルタ（0.6）で累積すると台帳の消費増分差に一致（経路別累積の閉合）")
def line(t, y): r = t[t.year == y].iloc[0]; return f"{y}: 増分差{r.cum_d_target:+.2f}=b4現金{r.cum_b4cash:+.2f}+ギャップ帰還{r.cum_gap_feedback:+.2f}+残差{r.cum_residual:+.2f}"
chk("S8b", "INFO", "INFO", "N3: B12-2−B11-5 の消費増分差の経路別累積（B11-5はb5列が無く近似）", "; ".join(line(t1, y) for y in (2027, 2033, 2034, 2040, 2055)))
chk("S8c", "INFO", "INFO", "N3: B12-3−B12-2 の消費増分差の経路別累積", "; ".join(line(t2, y) for y in (2034, 2040, 2055)))
bd2 = (bd["B122"] - bd["B115"])
chk("S8d", "INFO", "INFO", "N3 2055年 B12-2−B11-5の消費差の勘定: 最終消費差 = 増分差 + 基準消費差 − 振替差", f"最終{(a2.consumption_real_trn-a5.consumption_real_trn)[2055]:+.2f} = 増分{(i2.consumption_increment-i5.consumption_increment)[2055]:+.2f} + 基準{bd2[2055]:+.2f} − 振替差{(a2.allocation_transfer-a5.allocation_transfer)[2055]:+.2f}")

chk("S3g", "INFO", "INFO", "基準消費（配分前消費−消費増分）の版間差とデフレーター差の相関（式は未特定。物価に連動する基準項があるが台帳の列からは分解不能）", f"B12-2−B11-5の基準消費差 vs ln(デフレーター比) 相関={float(np.corrcoef((bd['B122']-bd['B115']).loc[2028:], np.log(a2.implicit_gdp_deflator/a5.implicit_gdp_deflator).loc[2028:])[0,1]):.4f}（2028–2055）")
# 家計名目資源の差の分解（B12-3−B12-2）: 0.6×デフレーター×供給能力＋b4現金＋持ち越し所得＋残差(旧N3モデルの政策現金等・台帳に無い項)
def res_parts(N, I, a_):
    nom = N.household_resource_nominal_trn; capt = INC * I.capacity * N.b5_b7_adjusted_deflator
    b4 = N.b5_cash_adjustment + N.b5_wage_resource_adjustment; fbk = N.b5_inherited_lagged_income
    return nom, capt, b4, fbk, nom - capt - b4 - fbk
p3, p2 = res_parts(N3n, i3, a3), res_parts(N2, i2, a2)
dres32 = [(x - y) for x, y in zip(p3, p2)]
chk("S2d", "INFO", "INFO", "B12-3−B12-2の家計名目資源の差の分解（2055年・名目）: 0.6×デフレーター×供給能力の項／b4現金／持ち越し所得／残差（旧N3モデルの政策現金等で台帳に列が無い項）", f"資源差{dres32[0][2055]:+.3f} = 0.6dΔcap {dres32[1][2055]:+.3f} + b4現金 {dres32[2][2055]:+.3f} + 持ち越し所得 {dres32[3][2055]:+.3f} + 残差 {dres32[4][2055]:+.3f}（実質資源差{(a3.household_real_resources-a2.household_real_resources)[2055]:+.3f}）")
chk("S2e", "INFO", "INFO", "B12-3の家計実質資源が増える一方で実質消費が減る構造: 資源は0.6×供給能力×デフレーターを含むが、消費の増分目標はb4現金（賃金資源調整＋保険料）と負のギャップ帰還だけを受け、0.6×供給能力の項を受けない（コード上の接続）", f"2055年 Δ資源(名目)の0.6×供給能力項={dres32[1][2055]:+.2f}に対し、消費目標へ入るb4現金差={dres32[2][2055]:+.2f}")
ratio = {v: (V[v][0].desired_real_trn / V[v][0].supply_potential_real_trn) for v in V}
chk("S5b", "INFO", "INFO", "N3の希望需要/供給能力比（2034, 2035, 2040, 2055）", "; ".join(f"{v}: " + "/".join(f"{ratio[v][y]:.3f}" for y in (2034, 2035, 2040, 2055)) for v in V))
cmps = {v: (V[v][1].legacy_demand_core[2055], V[v][1].demand_shift[2055], U[v][2055], V[v][0].desired_real_trn[2055], V[v][0].supply_potential_real_trn[2055]) for v in V}
chk("S5c", "INFO", "INFO", "N3 2055年の希望需要の構成（旧コア／需要シフト／U／希望／供給能力）", "; ".join(f"{v}: {c[0]:.2f}/{c[1]:.2f}/{c[2]:+.2f}/{c[3]:.2f}/{c[4]:.2f}" for v, c in cmps.items()))
sqf = {p_: (pol(A2, p_).desired_real_trn[2055] - pol(A2, p_).supply_potential_real_trn[2055], pol(I2, p_).legacy_demand_core[2055], pol(I2, p_).demand_shift[2055]) for p_ in ("SQ", "F", "N3")}
chk("S5d", "INFO", "INFO", "2055年B12-2の希望需要−供給能力（SQ/F/N3）と旧コア・シフト（SQ・Fは需要超過で供給拘束／需要拘束の境界が異なる）", "; ".join(f"{k}: 希望−供給={v[0]:+.2f} 旧コア{v[1]:.2f} シフト{v[2]:.2f}" for k, v in sqf.items()))
chk("S9", "INFO", "INFO", "B12-3−B12-2（2055年）の財政: 条件付き中央債務差・未充当差（中央債務は両版同一）", f"債務差={(a3.central_debt-a2.central_debt)[2055]:+.4f} 未充当差={(a3.central_uncovered_need-a2.central_uncovered_need)[2055]:+.4f} 税収差={(a3.tax_revenue_trn-a2.tax_revenue_trn)[2055]:+.3f} PB差={(a3.gg_pb-a2.gg_pb)[2055]:+.3f} 名目GDP差={(a3.nominal_gdp_trn-a2.nominal_gdp_trn)[2055]:+.3f} デフレーター差={(a3.implicit_gdp_deflator-a2.implicit_gdp_deflator)[2055]:+.5f}")

pd.DataFrame(rows).to_csv(os.path.join(OUT, "Checks.csv"), index=False)

# ================= 出力: 年次追跡・消費需要分解 =================
trk = []
for y in range(2026, 2056):
    r = dict(year=y)
    for v in V:
        a_, i_ = V[v]
        for c in ("real_gdp_trn", "supply_potential_real_trn", "desired_real_trn", "consumption_real_trn", "native_consumption_proxy_before_allocation", "allocation_transfer", "household_real_resources", "implicit_gdp_deflator", "nominal_gdp_trn", "tax_revenue_trn", "gg_pb", "binding"):
            r[f"{c}_{v}"] = a_[c][y]
        for c in ("capital_close", "formation", "capacity", "ordinary_finance", "ordinary_wanted", "ordinary_authorized", "legacy_demand_core", "demand_shift"):
            r[f"{c}_{v}"] = i_[c][y]
    r["desired_over_capacity_B123"] = r["desired_real_trn_B123"] / r["supply_potential_real_trn_B123"]
    r["natural_E_B123"] = nat[y - 2026]; r["applied_E_B123"] = E5[y - 2026]
    for c in ("real_gdp_trn", "capital_close", "formation", "consumption_real_trn", "household_real_resources", "desired_real_trn", "tax_revenue_trn", "gg_pb"):
        key = c if c in ("real_gdp_trn", "consumption_real_trn", "household_real_resources", "desired_real_trn", "tax_revenue_trn", "gg_pb") else c
        r[f"d_{c}_B123_B122"] = r[f"{c}_B123"] - r[f"{c}_B122"]; r[f"d_{c}_B122_B115"] = r[f"{c}_B122"] - r[f"{c}_B115"]; r[f"d_{c}_B123_B115"] = r[f"{c}_B123"] - r[f"{c}_B115"]
    for c in ("finance", "E", "weakness", "cross"): r[f"wanted_diff_{c}_B123_B122"] = dec.loc[y, c] if y > 2026 else 0.0
    trk.append(r)
pd.DataFrame(trk).to_csv(os.path.join(OUT, "Annual_Trace.csv"), index=False)
dc = pd.DataFrame(dict(year=range(2026, 2056)))
for v in V:
    a_, i_ = V[v]
    dc[f"core_{v}"] = i_.legacy_demand_core.values; dc[f"shift_{v}"] = i_.demand_shift.values; dc[f"U_{v}"] = U[v].values
    dc[f"desired_{v}"] = a_.desired_real_trn.values; dc[f"capacity_{v}"] = a_.supply_potential_real_trn.values
    dc[f"native_consumption_{v}"] = a_.native_consumption_proxy_before_allocation.values; dc[f"transfer_{v}"] = a_.allocation_transfer.values; dc[f"consumption_{v}"] = a_.consumption_real_trn.values
    dc[f"resources_{v}"] = a_.household_real_resources.values; dc[f"deflator_{v}"] = a_.implicit_gdp_deflator.values
for nm, T_ in (("B115", T5), ("B122", T2), ("B123", T3)): dc[f"incr_target_{nm}"] = T_.values
dc["b4cash_channel_B122"] = ch2.values; dc["b4cash_channel_B123"] = ch3.values; dc["b4cash_channel_B115_approx"] = ch5.values
dc["gap_feedback_B122"] = fb_ch(N2).values; dc["gap_feedback_B123"] = fb_ch(N3n).values
dc["dtarget_B122_B115"] = (T2 - T5).values; dc["dtarget_b4cash_B122_B115_approx"] = (ch2 - ch5).values; dc["dtarget_gapfb_B122_B115"] = fb_ch(N2).values
dc["dtarget_B123_B122"] = (T3 - T2).values; dc["dtarget_b4cash_B123_B122"] = (ch3 - ch2).values; dc["dtarget_gapfb_B123_B122"] = (fb_ch(N3n) - fb_ch(N2)).values
dc["dtarget_residual_B123_B122"] = dc["dtarget_B123_B122"] - dc["dtarget_b4cash_B123_B122"] - dc["dtarget_gapfb_B123_B122"]
dc["resource_0p6_capacity_term_B123"] = (INC * N3n.b5_b10_capacity * d3).values; dc["wage_resource_adjustment_B123"] = N3n.b5_wage_resource_adjustment.values; dc["b5_wage_bill_B123"] = N3n.b5_wage_bill.values
dc.to_csv(os.path.join(OUT, "Demand_Consumption_Decomposition.csv"), index=False)
t3df = pd.DataFrame({"item": list(t3), "B11-5": [t3[k][0] for k in t3], "B12-2": [t3[k][1] for k in t3], "B12-3": [t3[k][2] for k in t3]})
t3df["B12-3_minus_B12-2"] = t3df["B12-3"] - t3df["B12-2"]; t3df["B12-3_minus_B11-5"] = t3df["B12-3"] - t3df["B11-5"]; t3df["B12-2_minus_B11-5"] = t3df["B12-2"] - t3df["B11-5"]
t3df.to_csv(os.path.join(OUT, "Three_Way_Summary.csv"), index=False)
df = pd.DataFrame(rows)
print(df.groupby(["kind", "status"]).size()); print(df.status.value_counts().to_dict())
for r in rows:
    if r["status"] in ("FAIL",): print("FAIL", r["id"], r["desc"][:80], r["detail"][:150])
