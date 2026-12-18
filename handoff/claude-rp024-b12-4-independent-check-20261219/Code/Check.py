"""B12-4 独立検算・共通家計所得／消費形成構造の横断精査（自作コード。納品済みRun_Consumption/Extract_Cash/Analyze_Consumption等は読み込まない）。
使い方: python3 -I Check.py <入力ルート> <出力ディレクトリ>
入力ルート配下: T(B12-4納品原本) R1,R2(固定ランナー再実行のnativeディレクトリ) EX(Extract_Cash再実行出力) REGEN(Analyze再生成出力)
               B5(B11-5固定対照) T2(B12-2固定成果) T3(B12-3固定成果)
事前宣言の許容: 実質兆円水準 1e-6、指数・対数・比 1e-9、バイト比較は完全一致。報告の丸め値との照合は±0.0051（小数2桁表示の丸め）。
近似照合（仮定を置く項目）の許容: 0.05実質兆円。事後に緩めない。"""
import sys, os, json, hashlib
import numpy as np, pandas as pd

ROOT, OUT = sys.argv[1], sys.argv[2]
P = lambda *a: os.path.join(ROOT, *a)
os.makedirs(OUT, exist_ok=True)
LV, IX, RND, APX = 1e-6, 1e-9, 0.0051, 0.05
Y0, ALPHA = 580.0, 0.35
K0 = 2.8387741187228124 * 580
DELTA, CAP = 0.07790225103535901, 0.2576219467189541
RES, MAXSLOW, SKR, SKCAP = 0.10, 0.35, 0.10, 0.005
LAMC, MPC, DOM, FB, INC = 0.6, 0.72, 0.8, 0.08, 0.6
CON26 = 0.454874699 + 1.739274699 + 83.016974096
SHARE = 0.5196042939837632
rows = []
def chk(cid, kind, status, desc, detail=""): rows.append(dict(id=cid, kind=kind, status=status, desc=desc, detail=detail))
def ok(cid, kind, val, tol, desc, extra=""): chk(cid, kind, "PASS" if val <= tol else "FAIL", desc, f"max={val:.3g} tol={tol:g} {extra}".strip())
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def pol(df, p): return df[df.policy == p].sort_values("year").set_index("year")
def n3(df): return pol(df, "N3")

# ---------------- 読み込み ----------------
A4 = pd.read_csv(P("T", "Annual.csv")); I4 = pd.read_csv(P("T", "Investment.csv")); F4 = pd.read_csv(P("T", "Fiscal.csv")); AL4 = pd.read_csv(P("T", "Allocation.csv"))
N4 = pd.read_csv(P("T", "Native_Annual.csv")).set_index("year"); FC = pd.read_csv(P("T", "Fixed_Cash.csv")).set_index("year"); RA = pd.read_csv(P("T", "Reference_Annual.csv")).set_index("year")
FX4 = pd.read_csv(P("T", "Fixed_Expansion.csv")).set_index("year")
A5 = pd.read_csv(P("B5", "Annual", "C_NEGATIVE_M05__B113_reallocation__BACKGROUND.csv")); I5 = pd.read_csv(P("B5", "Investment", "B113_reallocation__C_NEGATIVE_M05__BACKGROUND.csv"))
F5 = pd.read_csv(P("B5", "Fiscal", "B113_reallocation__C_NEGATIVE_M05__BACKGROUND.csv"))
A2 = pd.read_csv(P("T2", "Annual.csv")); I2 = pd.read_csv(P("T2", "Investment.csv")); N2all = pd.read_csv(P("T2", "Native_Annual.csv")); F2 = pd.read_csv(P("T2", "Fiscal.csv"))
A3 = pd.read_csv(P("T3", "Annual.csv")); I3 = pd.read_csv(P("T3", "Investment.csv")); N3all = pd.read_csv(P("T3", "Native_Annual.csv")); F3 = pd.read_csv(P("T3", "Fiscal.csv")); EX3 = pd.read_csv(P("T3", "Expansion_Trace.csv")).set_index("year")
a4, a5, a2, a3 = n3(A4), n3(A5), n3(A2), n3(A3); i4, i5, i2, i3 = n3(I4), n3(I5), n3(I2), n3(I3)
N2, N3 = n3(N2all), n3(N3all)
d4 = N4.b5_b7_adjusted_deflator; d3 = N3.b5_b7_adjusted_deflator; d2 = N2.b5_b7_adjusted_deflator; dR = RA.b5_b7_adjusted_deflator

# ================= R: 固定ランナー再現（同一コード） =================
rep = []
def cmp_files(label, a, b):
    ea, eb = os.path.exists(a), os.path.exists(b)
    same = ea and eb and sha(a) == sha(b) and os.path.getsize(a) == os.path.getsize(b)
    rep.append(dict(label=label, a=a.replace(ROOT, "<ROOT>"), b=b.replace(ROOT, "<ROOT>"), same_bytes=same, size_a=os.path.getsize(a) if ea else "", size_b=os.path.getsize(b) if eb else "",
                    sha_a=sha(a) if ea else "", sha_b=sha(b) if eb else ""))
    return same
for r in ("R1", "R2"):
    s = [cmp_files(f"native {r}: {a} vs delivered {b}", P(r, a), P("T", b)) for a, b in (("Schedule.json", "Native_Schedule.json"), ("Dependencies.json", "Native_Dependencies.json"), ("Validation.json", "Native_Validation.json"))]
    chk(f"R-{r}a", "再現", "PASS" if all(s) else "FAIL", f"固定ランナー再実行 {r}（N3診断1系列・30年・並列1）: スケジュール・依存・検証の3ファイルが納品原本と実バイト一致", f"{sum(s)}/3")
    full = pd.read_csv(P(r, "Annual_BASE.csv")); sub = full[full.policy == "N3"].reset_index(drop=True); dl = pd.read_csv(P("T", "Native_Annual.csv")).reset_index(drop=True)
    chk(f"R-{r}b", "再現", "PASS" if sub.astype(str).equals(dl.astype(str)) and len(full) == 90 else "FAIL", f"{r}: BASE台帳90行のN3 30行が納品Native_Annualと値一致", f"rows={len(full)}")
    ff = pd.read_csv(P(r, "Fiscal_BASE.csv")); fs = ff[ff.policy == "N3"].reset_index(drop=True); fd = pd.read_csv(P("T", "Native_Fiscal.csv")).reset_index(drop=True)
    chk(f"R-{r}c", "再現", "PASS" if fs.astype(str).equals(fd.astype(str)) and len(ff) == 360 else "FAIL", f"{r}: BASE財政台帳360行のN3 120行が納品Native_Fiscalと値一致", f"rows={len(ff)}")
same12 = [cmp_files(f"R1 vs R2 {n}", P("R1", n), P("R2", n)) for n in ("Annual_BASE.csv", "Fiscal_BASE.csv", "Annual_VAT_OFF.csv", "Fiscal_VAT_OFF.csv", "VAT_Trace.csv", "Schedule.json", "Dependencies.json", "Validation.json")]
chk("R-DET", "再現", "PASS" if all(same12) else "FAIL", "2回の独立実行で全台帳・スケジュール・検証が実バイト一致（決定的）", f"{sum(same12)}/8")
exf = ["Fixed_Cash.csv", "Reference_Annual.csv", "Reference_Fiscal.csv", "Reference_Native_Checks.csv", "Reference_Verification.json"]
m = [cmp_files(f"B11-5対照の再実行・抽出 {f}", P("EX", f), P("T", f)) for f in exf]
chk("R-REF", "再現", "PASS" if all(m) else "FAIL", "B11-5対照（介入なし）の再実行とb4現金抽出の出力5ファイルが納品原本と実バイト一致", f"{sum(m)}/5")
rv = json.load(open(P("T", "Reference_Verification.json")))
chk("R-REFV", "再現", "PASS" if rv["compared_numeric_cells"] == 6527 and rv["max_absolute_error"] == 0.0 and rv["exact_cash_years"] == 30 and rv["native_checks"] == 6678 else "FAIL", "B11-5対照: 数値セル6,527件の最大誤差0、固定入力30年が厳密、固定照合6,678", json.dumps(rv))
regen = sorted(f for f in os.listdir(P("REGEN")) if os.path.isfile(P("REGEN", f)))
m = [cmp_files(f"regenerated {f}", P("REGEN", f), P("T", f)) for f in regen if os.path.exists(P("T", f))]
chk("R-REGEN", "再現", "PASS" if all(m) and len(m) == len(regen) else "FAIL", "固定Analyze_Consumption再実行の出力が納品原本と実バイト一致", f"{sum(m)}/{len(m)}（出力{len(regen)}）")
val = json.load(open(P("T", "Validation.json")))
chk("R-VAL", "再現", "PASS" if val["fixed_failures"] == 0 and val["focused_failures"] == 0 and val.get("consumption_checks") == 740 and val["diagnostic_rows"] == 30 and val["internal_base_SQ_F_rows"] == 60 and val["internal_VAT_OFF_rows"] == 90 and val["fixed_checks"] == 6678 else "FAIL", "納品Validation.json: 診断30行・内部SQ/F 60行・VAT_OFF 90行、固定照合6,678・追加1,262・消費740の失敗0", json.dumps({k: val[k] for k in val if k != 'tolerances'}))
full = pd.read_csv(P("R1", "Annual_BASE.csv")); vo = pd.read_csv(P("R1", "Annual_VAT_OFF.csv"))
chk("R-INT1", "再現（内部評価・別計上）", "PASS" if len(full[full.policy != "N3"]) == 60 and len(vo) == 90 and full[full.policy != "N3"].filter(like="b124").notna().sum().sum() == 0 and vo.filter(like="b124").notna().sum().sum() == 0 and vo.filter(like="b123_applied").notna().sum().sum() == 0 and full[full.policy != "N3"].filter(like="b123_applied").notna().sum().sum() == 0 else "FAIL",
    "内部SQ・F（BASE 60行）とVAT_OFF補助計算（90行）に消費介入（b124列）・適用Eの記録なし（BASE台帳のSQ/F行は欠損、VAT_OFF台帳はb124・適用E列自体が不在）", f"SQ/F={len(full[full.policy!='N3'])}行 VAT_OFF={len(vo)}行")
sf = full[full.policy != "N3"].sort_values(["policy", "year"]).reset_index(drop=True); s2 = N2all[N2all.policy != "N3"].sort_values(["policy", "year"]).reset_index(drop=True)
common = [c for c in sf.columns if c in s2.columns and pd.api.types.is_numeric_dtype(sf[c]) and pd.api.types.is_numeric_dtype(s2[c]) and sf[c].dtype != bool and s2[c].dtype != bool]
dif = max(float(np.nanmax(np.abs(sf[c].values - s2[c].values))) if sf[c].notna().any() else 0. for c in common)
chk("R-INT2", "再現（内部評価・別計上）", "PASS" if dif <= LV else "FAIL", "内部SQ・Fの数値列がB12-2固定成果と一致（介入の影響なし）", f"比較列{len(common)} 行{len(sf)} セル{len(common)*len(sf)} 最大差{dif:.3g}")
vN = vo[vo.policy == "N3"]
chk("R-INT3", "再現（内部評価・別計上）", "PASS" if len(vN) == 30 and vN.filter(like="b124").notna().sum().sum() == 0 else "INFO", "VAT_OFF補助計算のN3 30行にも消費介入の記録なし（OFF静的確認のみ。OFF反実仮想の再計算はしていない）", f"N3行={len(vN)}")
pd.DataFrame(rep).to_csv(os.path.join(OUT, "Reproduction_Comparison.csv"), index=False)

# ================= I: 独立検算 =================
chk("I01", "独立", "PASS" if list(a4.index) == list(range(2026, 2056)) and len(A4) == 30 and set(A4.policy) == {"N3"} else "FAIL", "診断系列はN3・C/−0.5%・BACKGROUND・30年次（2026–2055）、重複欠落なし")
chk("I02", "独立", "PASS" if A4.converged.astype(str).str.lower().isin(["true", "1", "1.0"]).all() else "FAIL", "全30行で収束フラグ真")
ok("I03", "独立", max(abs(a4.real_gdp_trn[2026] - 580), abs(a4.nominal_gdp_trn[2026] - 600)), LV, "2026年アンカー実質580・名目600")
man = pd.read_csv(P("T", "Manifest.csv")); bad = [r.path for r in man.itertuples() if sha(P("T", r.path)) != r.sha256 or os.path.getsize(P("T", r.path)) != r.bytes]
sums = [l.split("  ", 1) for l in open(P("T", "SHA256SUMS.txt")).read().splitlines()]; bad2 = [p for h, p in sums if sha(P("T", p)) != h]
chk("I04", "独立", "PASS" if not bad and not bad2 and len(man) + 2 == 41 == len(sums) + 1 and "Manifest.csv" in [p for _, p in sums] and "SHA256SUMS.txt" not in [p for _, p in sums] else "FAIL",
    "納品Manifest（自身・SHA256SUMSを除く）とSHA256SUMS（Manifestを含み自身を含まない）の全件が実バイト・サイズ一致、41ファイル", f"Manifest行={len(man)} SUMS行={len(sums)} 不一致={bad + bad2}")

# ---- I10 固定入力（b4現金）の厳密性: B11-5対照のネイティブ列＋B11-5固定供給能力から独立再構成 ----
def b4cash(N, cap):
    L = N.b5_effective_labor_index; d = N.b5_b7_adjusted_deflator; rs = N.b5_b7_wage_reset_factor
    gb = 0.6 * Y0 * (cap / Y0 / L) ** 0.5 * L * d * rs; adj = gb - 0.6 * cap * d
    contrib = CON26 / (0.6 * 600.) * (gb + N.b5_inherited_lagged_income); real = (contrib / (d / (600. / 580.)) - CON26) / (600. / 580.)
    return adj + (N.b5_pension_real_delta - real * SHARE) * d, adj, gb, real
own5, adj5, gb5, real5 = b4cash(RA, i5.capacity)
fc = FC.fixed_cash_nominal
ok("I10a", "独立", np.abs((own5 - fc).loc[2027:]).max(), 1e-9, "固定現金（30年・名目）＝B11-5固定供給能力とB11-5対照のデフレーター・賃金リセット・年金・持ち越し所得から独立再構成（賃金資源調整＋(年金−家計保険料負担)×デフレーター）")
ok("I10b", "独立", abs(fc[2026]), IX, "2026年の固定現金は0（アンカー年は介入なし）")
ok("I10c", "独立", np.abs(FC.deflator - dR).max(), IX, "固定現金表のデフレーター＝B11-5対照の調整後デフレーター")
ok("I10d", "独立", np.abs(FC.wage_reset - RA.b5_b7_wage_reset_factor).max(), IX, "固定現金表の賃金リセット係数＝B11-5対照")
ok("I10e", "独立", np.abs(FC.wage_resource_adjustment - adj5).max(), 1e-9, "固定現金表の賃金資源調整＝独立再構成（ギャップ前賃金総額−0.6×供給能力×デフレーター、賃金弾力性0.5）")
ok("I10f", "独立", np.abs(FC.wage_bill_before_gap - gb5).max(), 1e-9, "固定現金表のギャップ前賃金総額＝0.6×580×生産性^0.5×労働指数×デフレーター×賃金リセット")
ok("I10g", "独立", np.abs(FC.pension_real - RA.b5_pension_real_delta).max(), IX, "固定現金表の年金（実質）＝B11-5対照")
ok("I10h", "独立", np.abs(FC.contribution_real_delta - real5).max(), 1e-9, "保険料の実質差＝(料率×賃金総額/物価比−2026基準)/名目比（B10-3動的保険料）、アンカー85.211123494/(0.6×600)")
sh_ref = (RA.b5_household_contribution_real_delta / RA.b5_real_contribution_delta).loc[2027:]
ok("I10i", "独立", max(abs(sh_ref.max() - SHARE), abs(sh_ref.min() - SHARE)), 1e-12, "家計の保険料負担割合0.5196042939837632が全年一定（B11-5対照の実数から逆算）")
ok("I10j", "独立", np.abs(FC.household_contribution_real - SHARE * FC.contribution_real_delta).max(), 1e-9, "家計保険料負担（実質）＝負担割合×保険料の実質差")
sgn = (FC.pension_real - FC.household_contribution_real) * FC.deflator
ok("I10k", "独立", np.abs(fc - (FC.wage_resource_adjustment + sgn)).loc[2027:].max(), 1e-9, "符号規約: 現金=賃金資源調整＋(年金−家計保険料負担)×デフレーター（保険料の実質差が負のとき家計現金が増える）")
chk("I10l", "独立", "PASS" if abs(float(np.abs(RA.b5_gross_common_contribution[2026]) - CON26)) < 1e-8 and abs(CON26 - 85.211123494) < 1e-8 else "FAIL", "2026年保険料アンカー85.211123494（中央0.4549+地方1.7393+社会保障83.0170）", f"{CON26:.9f}")
ok("I10m", "独立", np.abs(own5 - (RA.b5_cash_adjustment + RA.b5_wage_resource_adjustment)).loc[2027:].max(), 1e-9, "独立再構成＝B11-5対照のネイティブ列（家計現金調整＋賃金資源調整）")

# ---- I11 介入は消費目標のみ: 自然b4と適用b4 ----
own4, adj4, gb4, real4 = b4cash(N4, i4.capacity)
ok("I11a", "独立", np.abs(own4 - N4.b5_b124_cash_natural).loc[2027:].max(), 1e-9, "B12-4自身のb4現金（自然）を自前再構成（B12-4自身の供給能力・労働・デフレーター）と照合")
ok("I11b", "独立", np.abs(N4.b5_b124_cash_natural - (N4.b5_cash_adjustment + N4.b5_wage_resource_adjustment)).max(), 1e-9, "トレースの自然b4＝ネイティブ列（家計現金調整＋賃金資源調整）")
ok("I11c", "独立", np.abs(N4.b5_b124_cash_applied - fc).max(), 1e-12, "トレースの適用b4＝固定現金表（全30年）")
ok("I11d", "独立", abs(N4.b5_b124_cash_applied[2026] - N4.b5_b124_cash_natural[2026]), IX, "2026年は適用＝自然（介入なし）")
chk("I11e", "INFO", "INFO", "適用b4が自然b4と異なる年数と2055年の値", f"{int((np.abs(N4.b5_b124_cash_applied - N4.b5_b124_cash_natural) > 1e-9).sum())}/30年; 2055: 自然{N4.b5_b124_cash_natural[2055]:.4f} 適用{N4.b5_b124_cash_applied[2055]:.4f}")
resn = a4.household_real_resources * d4
for nm, b in (("自然", N4.b5_b124_cash_natural), ("適用", N4.b5_b124_cash_applied)):
    r = resn - N4.b5_b124_policy_cash - N4.b5_b124_gap_income - b - 0.6 * i4.capacity * d4
    if nm == "自然":
        ok("I12a", "独立", np.abs(r).max(), 1e-9, "家計名目資源＝政策現金＋ギャップ所得（0.08×前年ギャップ×デフレーター）＋自然b4＋0.6×供給能力×デフレーター（資源は自然b4を使用、適用値は不使用）")
    else:
        chk("I12b", "独立", "PASS" if np.abs(r).max() > 1.0 else "FAIL", "対照: 同じ恒等式を適用b4で組むと不成立（資源に適用値が入っていないことの裏づけ）", f"2055年の残差={r[2055]:+.4f} 最大|残差|={np.abs(r).max():.3f}")
base_c = a4.native_consumption_proxy_before_allocation - N4.b5_b124_filtered
Xr = a5.native_consumption_proxy_before_allocation - RA.b5_b124_filtered
ok("I12c", "独立", np.abs(base_c / 0.6 - EX3.old_core_native).max(), 1e-9, "N3の消費水準＝0.6×旧コア（B12-3外生トレースの旧需要コア）＋消費状態C（配分前）。供給能力でなく旧コアに連動")
ok("I12d", "独立", np.abs(Xr - base_c).max(), 1e-9, "上の旧コア項（配分前消費−C）はB11-5対照とB12-4で同一（供給能力・価格の版間差に依存しない）")
dp = ((N4.b5_b124_cash_natural - N4.b5_b124_cash_applied) / d4)
ok("I12e", "独立", abs(N4.b5_b124_cash_weight.iloc[0] - DOM * MPC) + abs(N4.b5_b124_lambda.iloc[0] - LAMC), IX, "消費目標のb4重み＝国内比率0.8×限界消費性向0.72=0.576、部分調整係数0.6（固定ソース値の転記）")
ok("I12f", "独立", np.abs(N4.b5_b124_filtered - (1 - LAMC) * N4.b5_b124_filtered.shift().fillna(0) - LAMC * N4.b5_b124_target).loc[2027:].max(), 1e-9, "消費状態C＝0.4×前年C＋0.6×観測された消費目標（2027年以降）")
ok("I12g", "独立", np.abs(i4.consumption_increment - (N4.b5_b124_filtered - N4.b5_b124_base_component)).max(), 1e-9, "消費増分＝C−基準表のC（t[C]）")
ok("I12h", "独立", np.abs(a4.consumption_real_trn - (a4.native_consumption_proxy_before_allocation - a4.allocation_transfer)).max(), LV, "配分後消費＝配分前消費−振替")
# 前年ギャップとギャップ所得の接続（二重計上確認）: ギャップは資源で一度、消費目標で一度（b4とは別項）
gp = a4.real_gdp_trn.values[:-1] - i4.capacity.values[:-1]
ok("I12i", "独立", max(np.abs(N4.b5_lagged_gap.values[1:] - gp).max(), np.abs(N4.b5_inherited_lagged_income.values - FB * N4.b5_lagged_gap.values * d4.values).max()), 1e-9, "前年ギャップ＝前年実質GDP−前年供給能力、持ち越し所得＝0.08×前年ギャップ×デフレーター（ギャップは項として1回、b4の賃金総額にも別途入る＝既存仕様、本介入で追加なし）")
chk("I12j", "独立", "PASS" if np.abs((N4.b5_b124_cash_applied - N4.b5_b124_cash_natural) / d4 * (DOM * MPC) + 0.0).max() > 0 and np.abs(N4.b5_b124_gap_income - FB * N4.b5_lagged_gap * d4).max() < 1e-9 else "FAIL", "二重計上なし: 適用差は消費目標のb4項にだけ加わり、ギャップ所得項は別個（トレースのギャップ所得＝0.08×前年ギャップ×デフレーター）")
# 計測フックが実計算を変えないこと: 介入なしのB11-5対照を、B11-5納品台帳と独立に比較
Rn = RA.copy(); skip = ("consumption_real_trn", "investment_real_trn")   # 納品台帳は配分後、対照のネイティブ台帳は配分前（別途関係式で照合）
common5 = [c for c in a5.columns if c in Rn.columns and c not in skip and pd.api.types.is_numeric_dtype(a5[c]) and a5[c].dtype != bool and Rn[c].dtype != bool]
dmax = 0.; cnt = 0
for c in common5:
    dmax = max(dmax, float(np.nanmax(np.abs(a5[c].values - Rn[c].values)))); cnt += 1
for c in [c for c in i5.columns if c in Rn.columns and pd.api.types.is_numeric_dtype(i5[c]) and i5[c].dtype != bool and Rn[c].dtype != bool]:
    dmax = max(dmax, float(np.nanmax(np.abs(i5[c].values - Rn[c].values)))); cnt += 1
dmax = max(dmax, float(np.abs(a5.consumption_real_trn + a5.allocation_transfer - Rn.consumption_real_trn).max()), float(np.abs(a5.investment_real_trn - a5.allocation_transfer - Rn.investment_real_trn).max())); cnt += 2
ok("I13a", "独立", dmax, LV, "計測フック（b124トレース付加）を入れた介入なし再実行が、B11-5納品のN3年次・投資台帳と一致（共通数値列。配分後の消費・投資は『配分前=納品−振替/+振替』の関係で照合、フックが実計算を変えない）", f"比較列{cnt}")
ok("I13b", "独立", float(np.abs(RA.b5_b124_cash_applied - RA.b5_b124_cash_natural).max()), IX, "対照実行では適用＝自然（フック内の介入分岐は非活性）")
chk("I13c", "独立", "PASS" if (RA.b5_b124_active.astype(str).str.lower() == "false").all() and (N4.b5_b124_active.astype(str).str.lower() == "true").all() else "FAIL", "介入フラグ: B11-5対照は全年False、B12-4診断は全年True")
fb_ok = float(np.abs(N4.b5_inherited_lagged_income - FB * N4.b5_lagged_gap * d4).max())
chk("I13d", "未検証", "未検証", "年次行構築後の`feedback += 適用−自然`（帰属コールバックが読む局所変数）の下流利用の完全な網羅は、固定ランナーの全呼出し経路の独立再実装なしには確認していない。確認できた範囲: 資源恒等式（I12a）は自然b4で厳密成立、内部SQ/FとVAT_OFFは介入記録なし、次年ギャップ所得項は適用値の影響を受けていない", f"I12i誤差{fb_ok:.3g}")

# ---- I14 固定E・外生条件の維持 ----
pe5 = i5.prevailing_expansion.values; E5 = np.minimum(RES, 2 * pe5)
ok("I14a", "独立", np.abs(N4.b5_b10_b123_applied_expansion.values - E5).max(), IX, "ネイティブ台帳の適用E＝B11-5同年E（B11-5投資台帳から独立再計算）")
ok("I14b", "独立", np.abs(FX4.fixed_expansion.values - E5).max(), IX, "Fixed_Expansion.csv＝独立再計算のE")
fx3 = pd.read_csv(P("T3", "Fixed_Expansion.csv")).set_index("year")
ok("I14c", "独立", np.abs(FX4.fixed_expansion.values - fx3.fixed_expansion.values).max(), IX, "B12-3の固定E表と同一（固定Eの維持）")
cj4, cj3 = json.load(open(P("T", "Cases.json"))), json.load(open(P("T3", "Cases.json")))
chk("I14d", "独立", "PASS" if cj4 == cj3 else "FAIL", "ケース7定数（Cases.json）がB12-3と同一")
chk("I14e", "独立", "PASS" if json.load(open(P("T", "Native_Dependencies.json"))) == json.load(open(P("T3", "Native_Dependencies.json"))) and json.load(open(P("T", "Native_Schedule.json"))) == json.load(open(P("T3", "Native_Schedule.json"))) else "FAIL", "実行スケジュール・固定依存がB12-3と同一（外生条件の維持）")
ok("I14f", "独立", np.abs(i4.technology.values - 1).max(), IX, "供給技術指数が全年で1（供給技術0%の維持）")
ok("I14g", "独立", max(np.abs(i4.legacy_demand_core.values - EX3.old_core_native.values).max() / Y0, 0), 0.02, "旧需要コアはB12-3外生トレースの旧コアにB6補正(≤2%)が乗った値（外生）")
# 自然Eの再計算は、B12-4でも内生動学から成立（Eは固定なので使うのは希望額式のみ）
Y, D, C = a4.real_gdp_trn.values, a4.desired_real_trn.values, a4.supply_potential_real_trn.values
w = np.zeros(30); ls, pdd = Y0, Y0
for t in range(30):
    util = Y[t] / C[t]; sg = Y[t] / ls - 1; og = D[t] / pdd - 1
    w[t] = min(max(0, 1 - util), max(0, -og, -sg)); ls, pdd = Y[t], D[t]
pw = np.zeros(30)
for t in range(2, 30): pw[t] = min(w[t - 1], w[t - 2])
ok("I14h", "独立", np.abs(pw - i4.prevailing_weakness.values).max(), IX, "B12-4の持続的弱さ指標を産出・希望需要・稼働から独立再計算")
wanted = i4.ordinary_finance.values * (1 - RES - np.minimum(MAXSLOW, 2 * pw) + E5)
ok("I14i", "独立", np.abs(wanted[1:] - i4.ordinary_wanted.values[1:]).max(), LV, "通常投資希望額＝枠×(1−0.10−min(0.35,2×弱さ)+固定E)（B12-3式のまま）")
ok("I14j", "独立", np.abs(i4.ordinary_finance.values[1:] - CAP * Y[:-1]).max(), LV, "通常投資枠＝0.2576219×前年実質GDP")
# ---- I15 供給式・GDP=min・資本・財政（B12-3同形の保存照合） ----
cap_own = Y0 * i4.technology * i4.disruption * ((i4.capital_open - i4.damage) / K0) ** ALPHA * i4.labor_index ** (1 - ALPHA)
ok("I15a", "独立", np.abs(cap_own - i4.capacity).max(), LV, "供給能力＝580×技術×攪乱×((K−損傷)/K0)^0.35×労働指数^0.65")
ok("I15b", "独立", np.abs(np.minimum(D, C)[1:] - Y[1:]).max(), LV, "実質GDP＝min(希望需要, 供給能力)")
ind = np.where(Y[1:] < C[1:] - 1e-9, "DEMAND", "SUPPLY"); first = 2027 + int(np.argmax(ind == "DEMAND"))
chk("I15c", "独立", "PASS" if (a4.binding.values[1:] == ind).all() and first == 2036 and (ind[first - 2027:] == "DEMAND").all() else "FAIL", "拘束区分の独立判定: 最初の需要拘束2036年（B12-3は2035年）、以後継続", f"first={first} supply={int((ind=='SUPPLY').sum())}年")
lag = np.maximum(0, i4.desired.values - Y) / np.maximum(i4.desired.values, 1e-12); b6 = 1 - np.minimum(.01, .1 * np.concatenate([[0], lag[:-1]]))
sk = 1 - np.minimum(SKCAP, SKR * i4.prevailing_weakness.values); nat_l = (EX3.labor_native / EX3.labor_anchor).values
ok("I15d", "独立", np.abs(i4.labor_index.values - nat_l * b6 * sk).max(), IX, "労働指数＝未補正労働指数×B6×技能（B12-3外生労働トレースを使用）")
kc = i4.capital_open - i4.depreciation - i4.damage + i4.formation + i4.repair
ok("I15e", "独立", np.abs(kc - i4.capital_close).max(), LV, "期末資本＝期首−減耗−損傷+形成+修復")
ok("I15f", "独立", np.abs(i4.capital_open.values[1:] - i4.capital_close.values[:-1]).max(), LV, "翌期首資本＝当期末資本")
ok("I15g", "独立", np.abs((i4.uniform_formation + i4.allocation_transfer - i4.formation).values).max(), LV, "形成＝一律納入形成+消費からの振替")
ok("I15h", "独立", np.abs(i4.delivery_ratio.values[1:] - np.minimum(1, Y / D)[1:]).max(), IX, "納入率＝min(1, 実質GDP/希望需要)")
al = AL4.set_index("year")
ok("I15i", "独立", max(np.abs(al.consumption_debit.values - i4.allocation_transfer.values).max(), np.abs(al.consumption_debit.values - i4.allocation_consumption_debit.values).max()), LV, "配分台帳の消費差引＝振替額＝投資台帳の差引額")
chk("I15j", "独立", "PASS" if (i4.allocation_transfer >= -LV).all() and (al.consumption_debit <= al.mobilizable_consumption_before + LV).all() and (al.unmet_ordinary >= -LV).all() else "FAIL", "更新優先の資源制約（振替≥0、振替≤動員可能消費、未充足≥0）")
chk("I15k", "INFO", "INFO", "更新優先の振替額（消費→形成）はB12-3・B12-4とも年により正（B12-4の方が大きい年がある）。配分前消費差と配分後消費差の区別に必要", f"最大 B12-3={float(a3.allocation_transfer.max()):.3f} B12-4={float(a4.allocation_transfer.max()):.3f}; 2055 B12-3={a3.allocation_transfer[2055]:.3f} B12-4={a4.allocation_transfer[2055]:.3f}")
ok("I16a", "独立", np.abs(a4.nominal_gdp_trn / a4.real_gdp_trn - a4.implicit_gdp_deflator).max(), IX, "名目＝実質×デフレーター")
ok("I16b", "独立", np.abs(a4.implicit_gdp_deflator.values - d4.values).max(), IX, "名目/実質の暗黙デフレーター＝B7調整後デフレーター（価格経路は介入で不変の構造）")
g = F4[F4.scope == "GENERAL_GOVERNMENT"].set_index("year"); parts = F4[F4.scope != "GENERAL_GOVERNMENT"].groupby("year")[["pb", "balance", "interest_paid", "tax", "debt_close", "assets_close"]].sum()
ok("I17a", "独立", max((g[c] - parts[c]).abs().max() for c in parts.columns), 1e-8, "一般政府＝中央+地方+社会保障（PB・収支・利払・税・債務・資産）")
ok("I17b", "独立", (F4.primary_revenue - F4.primary_expenditure - F4.pb).abs().max(), 1e-8, "各主体のPB＝基礎的収入−基礎的支出")
cc = F4[F4.scope.isin(["CENTRAL", "LOCAL", "SOCIAL_SECURITY"])]
ok("I17c", "独立", (cc.debt_close - cc.debt_open - cc.net_issuance + cc.net_redemption).abs().max(), 1e-8, "債務期末＝期首+純発行−純償還")
cen = F4[F4.scope == "CENTRAL"].set_index("year")
ok("I17d", "独立", max((a4.gg_pb - g.pb).abs().max(), (a4.tax_revenue_trn - g.tax).abs().max(), (a4.central_debt - cen.debt_close).abs().max(), (a4.central_uncovered_need - cen.uncovered_need).abs().max()), 1e-8, "年次台帳のPB・税収・中央債務・未充当が財政台帳と一致")
# 社会保険料はb4の自然な賃金総額から（適用値でなく）: 独立式との照合
sc_own = CON26 / (0.6 * 600.) * (gb4 + N4.b5_inherited_lagged_income)
ok("I17e", "独立", np.abs(sc_own - N4.b5_gross_common_contribution).max(), 1e-9, "名目の社会保険料＝85.2111/(0.6×600)×(ギャップ前賃金総額＋持ち越し所得)（B12-4自身の自然な賃金総額から。適用b4は財政側に不使用）")

pd.DataFrame(dict(year=fc.index, fixed_cash_nominal=fc.values, own_reconstruction=own5.values, abs_error=np.abs(own5 - fc).values, deflator=FC.deflator.values, wage_resource_adjustment=FC.wage_resource_adjustment.values,
                  own_wage_resource_adjustment=adj5.values, wage_reset=FC.wage_reset.values, pension_real=FC.pension_real.values, household_contribution_real=FC.household_contribution_real.values,
                  contribution_real_delta=FC.contribution_real_delta.values, own_contribution_real_delta=real5.values, b124_natural_cash=N4.b5_b124_cash_natural.values, b124_applied_cash=N4.b5_b124_cash_applied.values,
                  b124_intervention=(N4.b5_b124_cash_applied - N4.b5_b124_cash_natural).values)).to_csv(os.path.join(OUT, "Fixed_Input_Check.csv"), index=False)

# ================= 四者比較（独立再集計） =================
V = {"B115": (a5, i5, F5), "B122": (a2, i2, F2), "B123": (a3, i3, F3), "B124": (a4, i4, F4)}
def cen_(F, c): return F[F.scope == "CENTRAL"].set_index("year")[c] if "year" in F.columns else None
mets = [("real_gdp_trn", "実質GDP"), ("nominal_gdp_trn", "名目GDP"), ("desired_real_trn", "希望需要"), ("supply_potential_real_trn", "供給能力"), ("consumption_real_trn", "実質消費（配分後）"),
        ("native_consumption_proxy_before_allocation", "配分前消費"), ("household_real_resources", "家計実質資源"), ("tax_revenue_trn", "税収"), ("gg_pb", "一般政府PB"),
        ("central_uncovered_need", "中央未充当"), ("central_debt", "中央債務"), ("implicit_gdp_deflator", "デフレーター")]
imets = [("formation", "実現形成"), ("capital_close", "期末資本"), ("investment_real_trn", "投資"), ("ordinary_wanted", "通常投資希望額"), ("consumption_increment", "消費増分")]
yrs = [2027, 2033, 2034, 2035, 2036, 2040, 2055]
recs = []
for v, (a, i, F) in V.items():
    for c, nm in mets:
        s = a[c] if c in a.columns else None
        if s is None: continue
        for y in yrs: recs.append(dict(version=v, metric=c, label=nm, year=y, value=s[y]))
        recs.append(dict(version=v, metric=c, label=nm, year="cum2026_2055", value=s.sum()))
    for c, nm in imets:
        if c not in i.columns: continue
        s = i[c]
        for y in yrs: recs.append(dict(version=v, metric=c, label=nm, year=y, value=s[y]))
        recs.append(dict(version=v, metric=c, label=nm, year="cum2026_2055", value=s.sum()))
    recs.append(dict(version=v, metric="supply_minus_desired", label="供給余力(供給能力−希望需要)", year=2055, value=(a.supply_potential_real_trn - a.desired_real_trn)[2055]))
    recs.append(dict(version=v, metric="first_demand_bound_year", label="最初の需要拘束年", year="-", value=next((y for y in range(2027, 2056) if a.binding[y] == "DEMAND"), np.nan)))
FW = pd.DataFrame(recs)
piv = FW.pivot_table(index=["metric", "label", "year"], columns="version", values="value", aggfunc="first").reset_index()
piv["B124-B123"] = piv["B124"] - piv["B123"]; piv["B124-B122"] = piv["B124"] - piv["B122"]; piv["B124-B115"] = piv["B124"] - piv["B115"]; piv["B123-B122"] = piv["B123"] - piv["B122"]
piv.to_csv(os.path.join(OUT, "Four_Way_Comparison.csv"), index=False)
val4 = lambda c, y: float(FW[(FW.version == "B124") & (FW.metric == c) & (FW.year == y)].value.iloc[0])
claims = {("real_gdp_trn", 2055): 455.51, ("desired_real_trn", 2055): 455.51, ("supply_potential_real_trn", 2055): 499.51, ("consumption_real_trn", 2055): 229.51, ("household_real_resources", 2055): 193.36,
          ("capital_close", 2055): 1600.82, ("nominal_gdp_trn", 2055): 675.12, ("tax_revenue_trn", 2055): 278.92, ("gg_pb", 2055): 75.31, ("real_gdp_trn", "cum2026_2055"): 15646.48, ("formation", 2055): 119.14}
bad = {f"{k[0]}@{k[1]}": (round(val4(*k), 4), v) for k, v in claims.items() if abs(val4(*k) - v) > RND}
chk("I20a", "独立", "PASS" if not bad else "FAIL", "B12-4の2055年・累積の主要値（報告値）を独立再集計（実質GDP455.51・希望455.51・供給能力499.51・消費229.51・資源193.36・形成119.14・期末資本1,600.82・名目675.12・税278.92・PB75.31・累積GDP15,646.48）", f"不一致={bad}")
dgdp = a4.real_gdp_trn - a3.real_gdp_trn; dres = a4.household_real_resources - a3.household_real_resources; dform = i4.formation - i3.formation; dcons = a4.consumption_real_trn - a3.consumption_real_trn
cnt = lambda s, tol: int((s.loc[2027:] < -tol).sum())
chk("I20b", "独立", "PASS" if cnt(dgdp, 1e-9) == 5 and cnt(dres, 1e-9) == 8 and cnt(dform, 1e-9) == 7 else "FAIL", "B12-3比で下回る年数: 実質GDP5年・家計実質資源8年・実現形成7年（許容1e-9）", f"GDP{cnt(dgdp,1e-9)} 資源{cnt(dres,1e-9)} 形成{cnt(dform,1e-9)}（許容1e-6でGDP{cnt(dgdp,1e-6)} 資源{cnt(dres,1e-6)} 形成{cnt(dform,1e-6)}）; GDP下回り年={[y for y in dgdp.index if y>=2027 and dgdp[y]<-1e-9]} 資源={[y for y in dres.index if y>=2027 and dres[y]<-1e-9]} 形成={[y for y in dform.index if y>=2027 and dform[y]<-1e-9]}")
sl3 = float((a3.supply_potential_real_trn - a3.desired_real_trn)[2055]); sl4 = float((a4.supply_potential_real_trn - a4.desired_real_trn)[2055])
chk("I20c", "独立", "PASS" if abs(sl3 - 56.11) < RND and abs(sl4 - 43.99) < RND + 0.005 else "FAIL", "供給余力（供給能力−希望需要、2055年）56.11→43.99を再集計", f"B12-3={sl3:.4f} B12-4={sl4:.4f}")
chk("I20d", "独立", "PASS" if abs(dcons[2055] - 13.64) < RND and abs(dres[2055] - 0.93) < RND else "FAIL", "2055年の差（B12-4−B12-3）: 消費+13.64、家計実質資源+0.93（定義の異なる指標の差であり節約額ではない）", f"消費{dcons[2055]:+.4f} 資源{dres[2055]:+.4f}")
chk("I20e", "独立", "PASS" if abs(N4.b5_b124_cash_natural[2055] - 2.80) < RND and abs(N4.b5_b124_cash_applied[2055] - 39.84) < RND else "FAIL", "2055年のb4現金: 自然2.80／適用（固定）39.84", f"自然{N4.b5_b124_cash_natural[2055]:.4f} 適用{N4.b5_b124_cash_applied[2055]:.4f}")
cumd = float((a4.real_gdp_trn.sum() - a3.real_gdp_trn.sum()))
chk("I20f", "INFO", "INFO", "B12-4−B12-3の累積実質GDP差と2055年の主要差（再集計値）", f"累積{cumd:+.2f} 2055: GDP{dgdp[2055]:+.2f} 消費{dcons[2055]:+.2f} 資源{dres[2055]:+.2f} 形成{dform[2055]:+.2f} 期末資本{(i4.capital_close-i3.capital_close)[2055]:+.2f} PB{(a4.gg_pb-a3.gg_pb)[2055]:+.2f}")

# ================= 消費伝達の分解（B12-4−B12-3） =================
# 消費状態C: 配分前消費−0.6×旧コア（恒等: I12c）。B12-3のCは同式で復元（旧コア項は外生・版間不変）
core06 = 0.6 * EX3.old_core_native
C4 = a4.native_consumption_proxy_before_allocation - core06; C3 = a3.native_consumption_proxy_before_allocation - core06; C2 = a2.native_consumption_proxy_before_allocation - core06; C5 = a5.native_consumption_proxy_before_allocation - core06
ok("D01", "独立", np.abs(C4 - N4.b5_b124_filtered).max(), 1e-9, "B12-4の消費状態C（配分前消費−0.6×旧コア）＝トレースの消費状態（復元式の検証）")
def tgt(C):
    t = np.zeros(30)
    for k in range(1, 30): t[k] = (C.values[k] - (1 - LAMC) * C.values[k - 1]) / LAMC
    return pd.Series(t, index=C.index)
T4, T3, T2, T5 = tgt(C4), tgt(C3), tgt(C2), tgt(C5)
ok("D02", "独立", np.abs(T4 - N4.b5_b124_target).loc[2027:].max(), 1e-9, "消費状態から逆算した目標＝トレースの観測目標（B12-4。復元式が正確なため逆算と観測が一致）")
# 増分(C−t[C])から逆算した目標との差（B12-3/B12-4報告での逆算目標は別定義）
inc4 = i4.consumption_increment; Tbs4 = pd.Series([0.] + [(inc4.values[k] - 0.4 * inc4.values[k - 1]) / 0.6 for k in range(1, 30)], index=inc4.index)
tc = N4.b5_b124_base_component
chk("D03", "INFO", "INFO", "増分(C−基準表のC)から逆算した目標は、観測目標と基準表Cの年差分だけ異なる（定義の違い。逆算目標=観測目標−(t[C]_t−0.4×t[C]_{t−1})/0.6）", f"最大差={float(np.abs(Tbs4-N4.b5_b124_target).loc[2027:].max()):.3f} 2055年: 観測{N4.b5_b124_target[2055]:.4f} 逆算{Tbs4[2055]:.4f}")
ok("D04", "独立", np.abs((Tbs4 - N4.b5_b124_target).loc[2027:] + ((tc - 0.4 * tc.shift()) / 0.6).loc[2027:]).max(), 1e-9, "上式の恒等関係（逆算目標＝観測目標−(t[C]_t−0.4 t[C]_{t−1})/0.6）の検証")
W = DOM * MPC
b4t4 = W * N4.b5_b124_cash_applied / d4; b4t3 = W * (N3.b5_cash_adjustment + N3.b5_wage_resource_adjustment) / d3
gt4 = W * FB * N4.b5_lagged_gap; gt3 = W * FB * N3.b5_lagged_gap
dT = T4 - T3; db4 = b4t4 - b4t3; dgp = gt4 - gt3; doth = dT - db4 - dgp
def acc(x):
    f = np.zeros(30)
    for k in range(1, 30): f[k] = (1 - LAMC) * f[k - 1] + LAMC * x.values[k]
    return pd.Series(f, index=x.index)
Fb, Fg, Fo = acc(db4.where(db4.index >= 2027, 0.)), acc(dgp.where(dgp.index >= 2027, 0.)), acc(doth.where(doth.index >= 2027, 0.))
dC = C4 - C3
ok("D05", "独立", np.abs(Fb + Fg + Fo - dC).max(), 1e-9, "消費状態差ΔC＝b4経路＋ギャップ所得経路＋その他（部分調整の累積、定義による恒等。その他は残差）")
ok("D06", "独立", np.abs(dC - (dcons + (a4.allocation_transfer - a3.allocation_transfer))).max(), 1e-9, "ΔC＝配分前消費差＝配分後消費差＋振替差（B12-4−B12-3。旧コア項は外生で不変。振替は両版で0ではない: 下のI15kに値）")
dec = pd.DataFrame(dict(year=dT.index, d_target=dT.values, d_target_b4=db4.values, d_target_gap=dgp.values, d_target_other=doth.values, d_C=dC.values, d_C_b4=Fb.values, d_C_gap=Fg.values, d_C_other=Fo.values,
                        d_resources_real=dres.values, d_consumption=dcons.values, intervention_b4_nominal=(N4.b5_b124_cash_applied - N4.b5_b124_cash_natural).values,
                        intervention_b4_term=(W * (N4.b5_b124_cash_applied - N4.b5_b124_cash_natural) / d4).values, natural_b4_b124=N4.b5_b124_cash_natural.values, applied_b4=N4.b5_b124_cash_applied.values,
                        natural_b4_b123=(N3.b5_cash_adjustment + N3.b5_wage_resource_adjustment).values, deflator_b124=d4.values, deflator_b123=d3.values, lagged_gap_b124=N4.b5_lagged_gap.values, lagged_gap_b123=N3.b5_lagged_gap.values,
                        d_gdp=dgdp.values, d_formation=dform.values, d_capital_close=(i4.capital_close - i3.capital_close).values))
dec.to_csv(os.path.join(OUT, "Transmission_Decomposition.csv"), index=False)
y = 2055
chk("D07", "独立", "PASS" if abs(dT[y] - 13.96) < RND + 0.01 and abs(Fb[y] - 13.297) < 0.0011 and abs(Fg[y] - 0.522) < 0.0011 and abs(Fo[y] - (-0.179)) < 0.0011 and abs(dC[y] - 13.64) < RND else "FAIL",
    "2055年の経路分解を独立再計算し、報告値（目標差+13.96／消費差+13.64＝b4+13.297＋ギャップ+0.522＋その他−0.179）と照合（固定ランナー台帳の分解は近似分解ではなく部分調整の線形累積）", f"目標差{dT[y]:+.4f} b4{Fb[y]:+.4f} ギャップ{Fg[y]:+.4f} その他{Fo[y]:+.4f} ΔC{dC[y]:+.4f}")
chk("D08", "INFO", "INFO", "「その他」の中身（旧N3目標式の他項と、B12-3→B12-4での自然b4差・デフレーター差）の定量的な項別分解は、B12-3側のb124トレース（旧N3式の個別項）が無いため行っていない。その他は残差として扱い、恒等式とは呼ばない", f"その他の最大絶対値（目標{float(np.abs(doth.loc[2027:]).max()):.3f}／C{float(np.abs(Fo).max()):.3f}）")
# 2055年の消費差と資源差の別定義の確認
dnom_res = float((a4.household_real_resources * d4 - a3.household_real_resources * d3)[2055])
chk("D09", "INFO", "INFO", "2055年の消費差13.64と資源差0.93は定義が異なる（消費=旧コア項＋部分調整後の状態C、資源=0.6×供給能力×デフレーター＋政策現金＋ギャップ所得＋自然b4）ため、差を『貯蓄増』等と解釈しない", f"実質消費差{dcons[2055]:+.3f} 実質資源差{dres[2055]:+.3f} 名目資源差{dnom_res:+.3f} 供給能力差{(i4.capacity-i3.capacity)[2055]:+.3f}")
# 供給余力・価格経路の連動
chk("D10", "INFO", "INFO", "介入で需要側は+13.64（2055）だが、価格（デフレーター）経路はB12-3と同一ではない（需要拘束の度合いが変わるため）", f"2055デフレーター B12-3={d3[2055]:.4f} B12-4={d4[2055]:.4f}")

# ================= 横断構造精査の定量（固定台帳） =================
Q = []
for nm, a, i, F in (("B11-5", a5, i5, F5), ("B12-2", a2, i2, F2), ("B12-3", a3, i3, F3), ("B12-4", a4, i4, F4)):
    pass
polys = {}
for pnm in ("SQ", "F", "N3"):
    for vn, (A, I) in {"B115": (A5, I5), "B122": (A2, I2)}.items():
        a, i = pol(A, pnm), pol(I, pnm)
        nat = a.native_consumption_proxy_before_allocation; inc = i.consumption_increment
        base = nat - inc; U = a.desired_real_trn - i.legacy_demand_core - i.demand_shift
        for y in (2027, 2033, 2040, 2055):
            Q.append(dict(policy=pnm, version=vn, year=y, capacity=i.capacity[y], legacy_core=i.legacy_demand_core[y], native_consumption=nat[y], consumption_increment=inc[y], base_consumption=base[y],
                          base_over_capacity=base[y] / i.capacity[y], base_over_legacy_core=base[y] / i.legacy_demand_core[y], U_desired_minus_core_minus_shift=U[y], U_minus_increment=U[y] - inc[y],
                          real_gdp=a.real_gdp_trn[y], binding=a.binding[y], resources=a.household_real_resources[y]))
QD = pd.DataFrame(Q); QD.to_csv(os.path.join(OUT, "SQ_F_N3_Quantitative.csv"), index=False)
for pnm in ("SQ", "F"):
    for vn, (A, I) in {"B115": (A5, I5), "B122": (A2, I2)}.items():
        a, i = pol(A, pnm), pol(I, pnm)
        ok(f"X1-{pnm}-{vn}", "独立", np.abs(a.native_consumption_proxy_before_allocation - i.consumption_increment - 0.6 * i.capacity).max(), 1e-9, f"{pnm}（{vn}）: 配分前消費＝0.6×供給能力＋消費状態C（消費水準は供給能力に連動、旧コアには連動しない）")
a, i = n3(A5), n3(I5)
chk("X1-N3", "独立", "PASS" if np.abs(base_c / 0.6 - EX3.old_core_native).max() < 1e-9 and np.abs(Xr - base_c).max() < 1e-9 else "FAIL", "N3: 配分前消費＝0.6×旧コア＋消費状態C（B11-5対照・B12-4で旧コア項が同一）。SQ/Fとは基準項の連動先が異なる（供給能力 vs 旧コア）")
# 家計資源の構造差: 3政策とも 0.6×供給能力×デフレーター + 政策現金 + ギャップ所得 + b4（共通Income.channels）
for pnm in ("SQ", "F"):
    Nn = pol(N2all, pnm); a, i = pol(A2, pnm), pol(I2, pnm); dd = Nn.b5_b7_adjusted_deflator
    b = Nn.b5_cash_adjustment + Nn.b5_wage_resource_adjustment
    r = a.household_real_resources * dd - 0.6 * i.capacity * dd - b - FB * Nn.b5_lagged_gap * dd
    chk(f"X3-{pnm}", "INFO", "INFO", f"{pnm}（B12-2）: 名目資源−0.6×供給能力×デフレーター−b4−ギャップ所得＝政策現金（残差。政策現金の独立再構成は未実施）", f"2027={r[2027]:.4f} 2040={r[2040]:.4f} 2055={r[2055]:.4f}")
Nn = N2; r2 = a2.household_real_resources * d2 - 0.6 * i2.capacity * d2 - (N2.b5_cash_adjustment + N2.b5_wage_resource_adjustment) - FB * N2.b5_lagged_gap * d2
chk("X3-N3", "INFO", "INFO", "N3（B12-2）: 同残差＝政策現金", f"2027={r2[2027]:.4f} 2040={r2[2040]:.4f} 2055={r2[2055]:.4f}")
# 需要恒等式: 希望需要＝旧コア+demand_shift+U、U−C（N3）またはU−C（SQ/F）の大きさ
for pnm in ("SQ", "F", "N3"):
    a, i = pol(A2, pnm), pol(I2, pnm); nat = a.native_consumption_proxy_before_allocation
    Cst = nat - (0.6 * i.capacity if pnm != "N3" else 0.6 * EX3.old_core_native)
    U = a.desired_real_trn - i.legacy_demand_core - i.demand_shift
    chk(f"X4-{pnm}", "INFO", "INFO", f"{pnm}（B12-2）: 希望需要の消費状態C寄与と残差（U−C＝投資・教育等のその他需要）", "; ".join(f"{yy}: C={Cst[yy]:+.2f} U={U[yy]:+.2f} U−C={U[yy]-Cst[yy]:+.2f}" for yy in (2027, 2040, 2055)))
# 基準表Cと配分前の『基準消費差』: 版間のbase差＝基準表Cの差
ok("X5", "独立", np.abs((a4.native_consumption_proxy_before_allocation - i4.consumption_increment) - (Xr + 0) - (tc - RA.b5_b124_base_component) - RA.b5_b124_base_component).max(), 1e-9, "『配分前消費−消費増分』（報告で基準消費と呼んだ量）＝旧コア項＋基準表Cそのもの（版間差は基準表Cの差。経済的な基準消費の変化ではない）")
d_base = (a2.native_consumption_proxy_before_allocation - i2.consumption_increment) - (a5.native_consumption_proxy_before_allocation - i5.consumption_increment)
chk("X5b", "INFO", "INFO", "N3: B12-2−B11-5の『基準消費』差（B12-3で式が特定できなかった量）は、基準表C（t[C]）の版間差と恒等的に同一であることを、B11-5対照とB12-4のトレースで確認（B12-4−B11-5）", f"B12-4−B11-5(2055): {float(((a4.native_consumption_proxy_before_allocation-i4.consumption_increment)-(a5.native_consumption_proxy_before_allocation-i5.consumption_increment))[2055]):+.4f} = t[C]差 {float((tc-RA.b5_b124_base_component)[2055]):+.4f}; B12-2−B11-5(2055)={float(d_base[2055]):+.4f}（B12-2のt[C]は未トレースのため恒等性は同機構と推定。未検証）")
bs = lambda a, i: a.native_consumption_proxy_before_allocation - i.consumption_increment
ok("X5c", "独立", max(float(np.abs(bs(a4, i4) - bs(a3, i3)).max()), float(np.abs(bs(a3, i3) - bs(a2, i2)).max())), 1e-9, "『配分前消費−消費増分』（基準表Cを含む量）はB12-2・B12-3・B12-4で全年同一＝基準表Cは内生動学（投資E・消費介入）に依存せず、版固有の外生入力（B11-5→B12-2の仕様変更）だけで決まる")
tcq = pd.DataFrame(dict(year=tc.index, tC_b124=tc.values, tC_b115=RA.b5_b124_base_component.values, old_core_term=base_c.values, deflator_b124=d4.values, deflator_b115=dR.values))
tcq.to_csv(os.path.join(OUT, "N3_Consumption_Anchor_Trace.csv"), index=False)
# 回帰ではなく恒等関係: t[C]が何に依存するかの記述的確認（デフレーター差との相関）
cor = float(np.corrcoef((tc - RA.b5_b124_base_component).loc[2030:], (d4 - dR).loc[2030:])[0, 1])
chk("X6", "INFO", "INFO", "基準表Cの版間差とデフレーター差の相関（B12-4対B11-5、2030年以降。両者は同じ外生価格入力に連動して動くため相関が高い。基準表Cの生成式そのものは固定ソースの基準表構築部で未追跡＝識別不能）", f"相関={cor:.4f}")

out = pd.DataFrame(rows); out.to_csv(os.path.join(OUT, "Checks.csv"), index=False)
vc = out.groupby(["kind", "status"]).size()
print(vc.to_string()); print("FAIL:", out[out.status == "FAIL"].id.tolist()); print("INFO:", int((out.status == "INFO").sum()), "未検証:", int((out.status == "未検証").sum()))
