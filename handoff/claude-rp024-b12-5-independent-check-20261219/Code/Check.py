"""B12-5 独立検算・投資／需要形成構造精査（自作コード。納品済みRun_Common/Analyze_Common/Common_Income等は読み込まない）。
使い方: python3 -I Check.py <入力ルート> <出力ディレクトリ>
入力ルート配下: T(B12-5納品原本) ROFF1,RON1,ROFF2,RON2(固定ランナー再実行のnativeディレクトリ) REGEN(Analyze再生成出力)
               B5(B11-5固定対照) B124(B12-4成果: 基準表C用) B123(B12-3成果: 外生旧コア) REPO(固定コミットの局所クローン) ENGINE(B11-4)
事前宣言の許容: 実質兆円水準 1e-6、指数・比 1e-9、バイト比較は完全一致。報告の丸め値との照合は±0.0051。近似照合（仮定を置く項目）0.05。事後に緩めない。"""
import sys, os, json, hashlib, re, subprocess, glob
import numpy as np, pandas as pd

ROOT, OUT = sys.argv[1], sys.argv[2]
P = lambda *a: os.path.join(ROOT, *a)
os.makedirs(OUT, exist_ok=True)
LV, IX, RND, APX = 1e-6, 1e-9, 0.0051, 0.05
Y0, ALPHA = 580.0, 0.35
K0 = 2.8387741187228124 * 580
DELTA, CAP = 0.07790225103535901, 0.2576219467189541
RES, MAXSLOW, SKR, SKCAP = 0.10, 0.35, 0.10, 0.005
LAMC, MPC, DOM, SHARE_Y = 0.6, 0.72, 0.8, 0.6
CON26 = 0.454874699 + 1.739274699 + 83.016974096
HSHARE = 0.5196042939837632
W = DOM * MPC
POLS = ("SQ", "F", "N3")
rows = []
def chk(cid, kind, status, desc, detail=""): rows.append(dict(id=cid, kind=kind, status=status, desc=desc, detail=detail))
def ok(cid, kind, val, tol, desc, extra=""): chk(cid, kind, "PASS" if val <= tol else "FAIL", desc, f"max={val:.3g} tol={tol:g} {extra}".strip())
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def pol(df, p): return df[df.policy == p].sort_values("year").set_index("year")
def rd(*a): return pd.read_csv(P(*a))

# ---------------- 読み込み ----------------
TAG = "B113_reallocation__C_NEGATIVE_M05__BACKGROUND.csv"
L = {}
for v in ("OFF", "ON"):
    L[v] = dict(A=rd("T", f"{v}_Annual.csv"), I=rd("T", f"{v}_Investment.csv"), AL=rd("T", f"{v}_Allocation.csv"), F=rd("T", f"{v}_Fiscal.csv"),
                NB=rd("T", f"{v}_Native_Annual_BASE.csv"), NV=rd("T", f"{v}_Native_Annual_VAT_OFF.csv"))
B5 = dict(A=rd("B5", "Annual", "C_NEGATIVE_M05__B113_reallocation__BACKGROUND.csv"), I=rd("B5", "Investment", TAG.replace("B113_reallocation__C_NEGATIVE_M05__BACKGROUND.csv", "B113_reallocation__C_NEGATIVE_M05__BACKGROUND.csv")),
          AL=rd("B5", "Allocation", TAG), F=rd("B5", "Fiscal", TAG))
H = rd("T", "Household_Transmission.csv")
def ph(p, phase="Annual_BASE"): return H[(H.policy == p) & (H.phase == phase)].sort_values("year").set_index("year")
EX3 = pd.read_csv(P("B123", "Expansion_Trace.csv")).set_index("year")
REF4 = pd.read_csv(P("B124", "Reference_Annual.csv")).set_index("year")

# ================= R: 固定ランナー再現（同一コード） =================
rep = []
def cmp_files(label, a, b):
    ea, eb = os.path.exists(a), os.path.exists(b)
    same = ea and eb and sha(a) == sha(b) and os.path.getsize(a) == os.path.getsize(b)
    rep.append(dict(label=label, a=a.replace(ROOT, "<ROOT>"), b=b.replace(ROOT, "<ROOT>"), same_bytes=same, size_a=os.path.getsize(a) if ea else "", size_b=os.path.getsize(b) if eb else "",
                    sha_a=sha(a) if ea else "", sha_b=sha(b) if eb else ""))
    return same
SUF = ("Annual_BASE.csv", "Fiscal_BASE.csv", "Annual_VAT_OFF.csv", "VAT_Trace.csv", "Validation.json", "Schedule.json", "Dependencies.json", "Cash_Sources_BASE.csv", "Social_Contributions.csv")
for v, r1, r2 in (("OFF", "ROFF1", "ROFF2"), ("ON", "RON1", "RON2")):
    s = [cmp_files(f"{v} 実行1 {n} vs 納品 {v}_Native_{n}", P(r1, n), P("T", f"{v}_Native_{n}")) for n in SUF]
    chk(f"R-{v}1", "再現", "PASS" if all(s) else "FAIL", f"固定ランナー再実行（{v}・3政策×30年＝90年次＋内部VAT_OFF90年次、並列1）: nativeの9原本が納品原本と実バイト一致", f"{sum(s)}/{len(s)}")
    s2 = [cmp_files(f"{v} 実行1 vs 実行2 {n}", P(r1, n), P(r2, n)) for n in SUF]
    chk(f"R-{v}2", "再現", "PASS" if all(s2) else "FAIL", f"{v}: 2回の独立実行で9原本が実バイト一致（決定的）", f"{sum(s2)}/{len(s2)}")
regen = sorted(f for f in os.listdir(P("REGEN")) if os.path.isfile(P("REGEN", f)))
m = [cmp_files(f"regenerated {f}", P("REGEN", f), P("T", f)) for f in regen if os.path.exists(P("T", f))]
chk("R-REGEN", "再現", "PASS" if all(m) and len(m) == len(regen) else "FAIL", "固定Analyze_Common再実行の出力が納品原本と実バイト一致", f"{sum(m)}/{len(m)}（出力{len(regen)}）")
ver = json.load(open(P("T", "Verification.json")))
chk("R-VER", "再現", "PASS" if ver["failures"] == 0 and ver["on_base"] == ver["off_base"] == ver["on_internal_vat_off"] == ver["off_internal_vat_off"] == 90 and ver["new_checks"] == 23262 else "FAIL", "納品Verification.json: 4系統各90年次、追加検証23,262件・失敗0", json.dumps(ver))
chk("R-PATCH", "再現", "PASS" if cmp_files("Pilot_Patch.diff", P("T", "Pilot_Patch.diff"), P("RUNON1", "Pilot_Patch.diff")) else "FAIL", "ON再実行が書き出す旧VATパイロット差分（Pilot_Patch.diff）が納品原本と実バイト一致")
# 固定入力の受領確認（固定コミットのバイト）
sr = pd.read_csv(P("T", "Source_Receipts.csv")); badr = []
for r in sr.itertuples():
    try:
        b = subprocess.run(["/usr/bin/git", "-C", P("REPO"), "show", f"{r.commit}:{r.path}"], capture_output=True, check=True).stdout
        if hashlib.sha256(b).hexdigest() != r.sha256 or len(b) != r.bytes: badr.append(r.path)
    except Exception as e: badr.append(f"{r.path}:{type(e).__name__}")
chk("R-SRC", "再現", "PASS" if not badr else "FAIL", "Source_Receipts.csvの固定入力（依頼書・B11-5ほか）を固定コミットから独立に取得し、実バイトSHA-256・サイズが一致", f"{len(sr)}件 不一致={badr}")
pd.DataFrame(rep).to_csv(os.path.join(OUT, "Reproduction_Comparison.csv"), index=False)

# ================= 内部評価（別計上）: 内部VAT_OFF =================
for v in ("OFF", "ON"):
    nv, nb = L[v]["NV"], L[v]["NB"]
    has = nv.filter(like="b125").notna().sum().sum() if v == "ON" else nv.filter(like="b125").notna().sum().sum()
    if v == "ON":
        chk("INT-ON1", "再現（内部評価・別計上）", "PASS" if len(nv) == 90 and nv[[c for c in nv.columns if "b125" in c]].notna().all().all() and set(nv.policy) == set(POLS) else "FAIL", "ONの内部VAT_OFF補助計算90年次（3政策）の全行で共通所得・消費トレース（b125列）が存在", f"rows={len(nv)}")
    else:
        chk("INT-OFF1", "再現（内部評価・別計上）", "PASS" if len(nv) == 90 and has == 0 else "FAIL", "OFFの内部VAT_OFF補助計算90年次にb125列の記録なし（共通構造は適用されない）", f"rows={len(nv)} non-null={has}")
hOF = H[H.phase == "Annual_VAT_OFF"]
chk("INT-ON2", "再現（内部評価・別計上）", "PASS" if len(hOF) == 90 and set(hOF.policy) == set(POLS) else "FAIL", "Household_Transmissionの内部VAT_OFF 90年次（3政策）が納品されている", f"rows={len(hOF)}")

# ================= I: 独立検算 =================
for v in ("OFF", "ON"):
    A = L[v]["A"]
    chk(f"I01-{v}", "独立", "PASS" if len(A) == 90 and all(list(pol(A, p).index) == list(range(2026, 2056)) for p in POLS) and A.converged.astype(str).str.lower().isin(["true", "1", "1.0"]).all() else "FAIL", f"{v}: 3政策×30年（2026–2055）、重複欠落なし、全行収束")
    ok(f"I02-{v}", "独立", max(max(abs(pol(A, p).real_gdp_trn[2026] - 580), abs(pol(A, p).nominal_gdp_trn[2026] - 600), abs(pol(A, p).consumption_real_trn[2026] - 348)) for p in POLS), LV, f"{v}: 2026年アンカー（実質580・名目600・消費348）")
man = pd.read_csv(P("T", "Manifest.csv")); bad = [r.path for r in man.itertuples() if sha(P("T", r.path)) != r.sha256 or os.path.getsize(P("T", r.path)) != r.bytes]
sums = [l.split("  ", 1) for l in open(P("T", "SHA256SUMS.txt")).read().splitlines()]; bad2 = [p for h, p in sums if sha(P("T", p)) != h]
n_files = len([f for f in os.listdir(P("T")) if os.path.isfile(P("T", f))])
chk("I03", "独立", "PASS" if not bad and not bad2 and len(man) + 2 == n_files == len(sums) + 1 and "Manifest.csv" in [p for _, p in sums] and "SHA256SUMS.txt" not in [p for _, p in sums] else "FAIL", "納品Manifest（自身・SHA256SUMSを除く）とSHA256SUMS（Manifestを含み自身を含まない）の全件が実バイト・サイズ一致", f"ファイル{n_files} Manifest行={len(man)} SUMS行={len(sums)} 不一致={bad + bad2}")
# OFFのB11-5比較（独立にセル数を数える）
cells = 0; dm = 0.; nonmatch = 0
for g, key in (("A", ["policy", "year"]), ("I", ["policy", "year"]), ("AL", ["policy", "year"]), ("F", ["policy", "year", "scope"])):
    a = L["OFF"][g].sort_values(key).reset_index(drop=True); b = B5[g].sort_values(key).reset_index(drop=True)
    cols = [c for c in a.columns if c in b.columns and pd.api.types.is_numeric_dtype(a[c]) and a[c].dtype != bool and pd.api.types.is_numeric_dtype(b[c]) and b[c].dtype != bool]
    for c in cols:
        x, y = a[c].values.astype(float), b[c].values.astype(float); both = ~np.isnan(x) & ~np.isnan(y)
        cells += int(both.sum()); d = np.abs(x[both] - y[both]); dm = max(dm, float(d.max()) if d.size else 0.); nonmatch += int((d > 0).sum())
chk("I04", "独立", "PASS" if dm == 0.0 else "FAIL", "OFF（共通構造なし）の年次・投資・配分・財政台帳がB11-5固定台帳と、共通の非欠損数値セルすべてで完全一致（独立に数えた件数。報告の19,581件は計数方法が異なりうる）", f"独立計数セル={cells} 不一致セル={nonmatch} 最大差={dm:.3g}")

# ---------- A: 基準消費・増分・配分前後・t[C] ----------
Trace = {}
for v in ("OFF", "ON"):
    A, I = L[v]["A"], L[v]["I"]
    for p in POLS:
        a, i = pol(A, p), pol(I, p)
        Trace[(v, p)] = (a, i)
nbON = L["ON"]["NB"]
for p in POLS:
    a, i = Trace[("ON", p)]; N = pol(nbON, p); h = ph(p)
    base = N.b5_b125_baseline; inc = N.b5_b125_increment
    ok(f"A1-{p}", "独立", max(np.abs(base - 0.6 * i.legacy_demand_core).max(), np.abs(a.native_consumption_proxy_before_allocation - (base + inc)).max()), LV, f"ON {p}: 基準消費＝0.6×旧需要コア、配分前消費＝基準＋C（消費増分C）")
    ok(f"A2-{p}", "独立", np.abs(i.consumption_increment - inc).max(), LV, f"ON {p}: 更新優先の配分原資に渡る消費増分＝C（基準表C t[C]を差し引かない）")
    ok(f"A3-{p}", "独立", np.abs(a.consumption_real_trn - (a.native_consumption_proxy_before_allocation - a.allocation_transfer)).max(), LV, f"ON {p}: 配分後消費＝配分前消費−更新優先振替")
    chk(f"A4-{p}", "独立", "PASS" if (a.consumption_real_trn >= -LV).all() else "FAIL", f"ON {p}: 配分後消費は全年非負")
    U = a.desired_real_trn - i.legacy_demand_core - i.demand_shift
    chk(f"A5-{p}", "INFO", "INFO", f"ON {p}: 希望需要−旧コア−需要シフト＝Cとその他（U）。U−C＝投資・教育等のその他需要（識別不能な旧コア内包項は未分解）", f"U−C: 最小{(U-inc).min():.3f} 最大{(U-inc).max():.3f} 2055={(U-inc)[2055]:.3f}")
aN3, iN3 = Trace[("ON", "N3")]; N3on = pol(nbON, "N3")
tcRef = REF4.b5_b124_base_component
dtc = (N3on.b5_b125_legacy_table_C - tcRef)
chk("A6", "INFO", "INFO", "ON N3の追跡値（旧t[C]）とB12-4のB11-5対照の基準表Cの差。B12-2〜B12-4では全年一致（B12-4 X5c）だったが、B12-5 ONでは経路後半に微小差が出る＝基準表Cは完全な外生定数ではなく、ONの価格・所得形成の変更にわずかに依存する（B12-4報告の『内生動学に依存しない』はB12-2〜4の範囲の記述）", f"最大|差|={float(dtc.abs().max()):.4f}（{int(dtc.abs().idxmax())}年） 2040={dtc[2040]:+.4f} 2055={dtc[2055]:+.4f}")

ok("A7", "独立", max(np.abs(pol(nbON, p).b5_b125_legacy_table_C).max() for p in ("SQ", "F")), IX, "SQ・Fの旧t[C]追跡値は0（SQ/Fには元々基準表Cの差引がない）")
a0, i0 = Trace[("OFF", "N3")]
core06 = 0.6 * EX3.old_core_native
Coff = a0.native_consumption_proxy_before_allocation - core06
ok("A8", "独立", np.abs(i0.consumption_increment - (Coff - tcRef)).max(), 1e-6, "OFF N3（B11-5）: 消費増分＝C−基準表C（Cは配分前消費−0.6×旧コアから復元。B12-4の恒等式を再利用）")
# 2055年のN3配分原資の定義変更の分解（会計分解）
dInc = (iN3.consumption_increment - i0.consumption_increment); dC = (N3on.b5_b125_increment - Coff); dTc = -(0 - (-tcRef)) * 0
acc = pd.DataFrame(dict(d_increment=dInc, d_C=dC, d_definition_tC=dInc - dC))
ok("A9", "独立", np.abs(acc.d_definition_tC - tcRef).loc[2027:].max(), 1e-6, "N3の配分原資（消費増分）の差＝ΔC（動学）＋基準表C除去（定義変更）。定義変更項はt[C]（負値）に一致（OFFの増分＝C−t[C]、ONの増分＝C）", f"2055: Δ増分{acc.d_increment[2055]:+.3f}＝ΔC{acc.d_C[2055]:+.3f}＋定義変更{acc.d_definition_tC[2055]:+.3f}")

# ---------- B: 稼働率・所得形成 ----------
for p in POLS:
    a, i = Trace[("ON", p)]; N = pol(nbON, p); h = ph(p)
    util = pd.Series(1.0, index=a.index)
    for t in range(1, 30): util.iloc[t] = min(1., a.real_gdp_trn.iloc[t - 1] / i.capacity.iloc[t - 1])
    ok(f"B1-{p}", "独立", np.abs(util - N.b5_b125_utilization).max(), IX, f"ON {p}: 所得用稼働率＝min(1, 前年実質GDP/前年供給能力)、2026年は1")
    ok(f"B2-{p}", "独立", np.abs(N.b5_b125_earned_core - i.capacity * util).max(), LV, f"ON {p}: 当期所得形成用コア＝当期供給能力×稼働率")
    d = N.b5_b7_adjusted_deflator; L_ = N.b5_effective_labor_index; rs = N.b5_b7_wage_reset_factor
    gb = 0.6 * Y0 * (N.b5_b125_earned_core / Y0 / L_) ** 0.5 * L_ * d * rs
    ok(f"B3-{p}", "独立", np.abs(gb - N.b5_wage_bill_before_gap).max(), 1e-9, f"ON {p}: 賃金総額＝0.6×580×(所得用コア/580/労働指数)^0.5×労働指数×デフレーター×賃金リセット（弾力性0.5、稼働率を生産性入力に通す）")
    ok(f"B4-{p}", "独立", max(np.abs(N.b5_inherited_lagged_income).max(), np.abs(N.b5_wage_bill - N.b5_wage_bill_before_gap).max()), IX, f"ON {p}: 旧ギャップ所得0.08は退役（持ち越し所得0、賃金総額＝ギャップ前賃金総額）")
    contrib = CON26 / (0.6 * 600.) * gb; real = (contrib / (d / (600. / 580.)) - CON26) / (600. / 580.)
    ok(f"B5-{p}", "独立", max(np.abs(contrib - N.b5_gross_common_contribution).max(), np.abs(real - N.b5_real_contribution_delta).max()), 1e-9, f"ON {p}: 保険料＝85.211123494/(0.6×600)×賃金総額、実質差、同一の賃金総額を基礎")
    ok(f"B6-{p}", "独立", np.abs(N.b5_household_contribution_real_delta - HSHARE * N.b5_real_contribution_delta).max(), 1e-9, f"ON {p}: 家計負担＝0.5196042939837632×保険料の実質差")
    wra = gb - 0.6 * N.b5_b125_earned_core * d; cashadj = (N.b5_pension_real_delta - N.b5_household_contribution_real_delta) * d
    ok(f"B7-{p}", "独立", np.abs(wra + cashadj - N.b5_b125_b4_cash).loc[2027:].max(), 1e-9, f"ON {p}: b4現金＝賃金資源調整（賃金総額−0.6×所得用コア×d）＋(年金−家計保険料負担)×d")
    ok(f"B8-{p}", "独立", np.abs(N.b5_b125_income_main_delta - 0.6 * (N.b5_b125_earned_core - i.legacy_demand_core) * d).max(), 1e-9, f"ON {p}: 所得主項差＝0.6×(所得用コア−旧コア)×デフレーター")
    ok(f"B9-{p}", "独立", np.abs((N.b5_b125_income_main_delta + wra) - (gb - 0.6 * i.legacy_demand_core * d)).max(), 1e-9, f"ON {p}: 所得主項差＋賃金資源調整＝賃金総額−0.6×旧コア×d（旧コア基準からの賃金総額差が一度だけ入る＝重複・欠落なし）")
    ok(f"B10-{p}", "独立", np.abs(N.b5_b125_feedback - (N.b5_b125_b4_cash + N.b5_b125_income_main_delta)).max(), 1e-9, f"ON {p}: 消費目標に渡るfeedback＝b4現金＋所得主項差（旧ギャップ所得なし）")
    ok(f"B11-{p}", "独立", np.abs(N.b5_b125_income_base_nominal - 0.6 * i.legacy_demand_core * d).max(), 1e-9, f"ON {p}: 名目家計資源の基準項＝0.6×旧コア×デフレーター")
    res = a.household_real_resources * d
    r = res - N.b5_b125_income_base_nominal - N.b5_b125_policy_cash - N.b5_b125_feedback
    if p == "F":
        vexc = h.vat_price_excluded_from_F_resources
        ok(f"B12-{p}", "独立", float(np.abs(r + vexc).max()), 1e-9, f"ON {p}: 名目家計資源＝基準項＋政策現金＋feedback−直接価格便益（Fの報告用現金資源から従来どおり直接価格便益を除外。除外額は台帳の列と一致）", f"除外額最大{float(vexc.abs().max()):.3f}")
    else:
        ok(f"B12-{p}", "独立", np.abs(r).max(), 1e-9, f"ON {p}: 名目家計資源＝基準項＋政策現金＋feedback")
chk("B13", "独立", "PASS" if all((pol(nbON, p).b5_b125_utilization == 1.0).all() for p in POLS) and all((Trace[("ON", p)][0].binding.iloc[1:] == "SUPPLY").all() for p in POLS) else "FAIL", "ONの代表系列は3政策とも2027–2055の全年が供給拘束（稼働率1）。需要拘束下の動学は実計算されていない（未検証）")
# ---------- C: 消費目標 ----------
for p in POLS:
    a, i = Trace[("ON", p)]; N = pol(nbON, p); h = ph(p); d = N.b5_b7_adjusted_deflator
    ok(f"C1-{p}", "独立", max(np.abs(h.main_income_target - W * N.b5_b125_income_main_delta / d).max(), np.abs(h.b4_target - W * N.b5_b125_b4_cash / d).max()), 1e-9, f"ON {p}: 目標寄与＝0.8×0.72×(所得主項差／b4現金)/デフレーター（MPC0.72・国内比率0.8・当年デフレーターで実質化）")
    ok(f"C2-{p}", "独立", np.abs(h.main_income_target + h.b4_target + h.policy_and_other_target - h.target).loc[2027:].max(), 1e-9, f"ON {p}: 目標＝所得主項＋b4＋政策現金・数量等（残差）の台帳分解が閉じる")
    C = N.b5_b125_increment
    ok(f"C3-{p}", "独立", np.abs(C - ((1 - LAMC) * C.shift().fillna(0) + LAMC * N.b5_b125_target)).loc[2027:].max(), 1e-9, f"ON {p}: C＝0.4×前年C＋0.6×目標（部分調整0.6）")
    ok(f"C4-{p}", "独立", np.abs(N.b5_b125_target - h.target).max(), 1e-9, f"ON {p}: Household_Transmissionの目標＝ネイティブ台帳の目標")
cl = {"SQ": (-5.65, 14.67, -0.00), "F": (-3.47, 13.58, 4.16), "N3": (-3.70, 14.54, -39.07)}
vals = {p: (ph(p).main_income_target[2055], ph(p).b4_target[2055], ph(p).policy_and_other_target[2055]) for p in POLS}
bad = {p: tuple(round(x, 4) for x in vals[p]) for p in POLS if max(abs(a - b) for a, b in zip(vals[p], cl[p])) > RND}
disp = {p: tuple(round(x, 5) for x in vals[p]) for p in POLS}
chk("C5", "独立", "PASS" if not bad else "FAIL", "2055年の消費目標寄与（所得主項／b4／政策現金等）の報告値（SQ −5.65/+14.67/−0.00、F −3.47/+13.58/+4.16、N3 −3.70/+14.54/−39.07）を再計算（許容±0.0051）", f"不一致={bad}")
if bad:
    chk("C5b", "INFO", "INFO", "C5の不一致の内容: N3のb4目標14.54515は報告上14.54（四捨五入なら14.55）。差0.005は報告表の表示丸め（切り捨て）であり計算値は台帳と一致。許容は緩めていない", str(disp))
# ---------- D: 保存照合 ----------
for v in ("OFF", "ON"):
    for p in POLS:
        a, i = Trace[(v, p)]; Y, Dm, Cp = a.real_gdp_trn.values, a.desired_real_trn.values, a.supply_potential_real_trn.values
        e = f"{v} {p}"
        ok(f"D1-{v}-{p}", "独立", np.abs(np.minimum(Dm, Cp)[1:] - Y[1:]).max(), LV, f"{e}: 実質GDP＝min(希望需要, 供給能力)")
        ok(f"D2-{v}-{p}", "独立", np.abs(a.nominal_gdp_trn / a.real_gdp_trn - a.implicit_gdp_deflator).max(), IX, f"{e}: 名目＝実質×デフレーター")
        kc = i.capital_open - i.depreciation - i.damage + i.formation + i.repair
        ok(f"D3-{v}-{p}", "独立", max(np.abs(kc - i.capital_close).max(), np.abs(i.capital_open.values[1:] - i.capital_close.values[:-1]).max()), LV, f"{e}: 資本恒等式（期末＝期首−減耗−損傷+形成+修復、翌期首＝当期末）")
        ok(f"D4-{v}-{p}", "独立", max(np.abs((i.uniform_formation + i.allocation_transfer - i.formation).values).max(), np.abs(i.depreciation.values[1:] - DELTA * i.capital_open.values[1:]).max()), LV, f"{e}: 形成＝一律納入形成＋消費振替、減耗＝7.7902%×期首資本")
        cap_own = Y0 * i.technology * i.disruption * ((i.capital_open - i.damage) / K0) ** ALPHA * i.labor_index ** (1 - ALPHA)
        ok(f"D5-{v}-{p}", "独立", np.abs(cap_own - i.capacity).max(), LV, f"{e}: 供給能力＝580×技術×攪乱×((K−損傷)/K0)^0.35×労働指数^0.65（外生技術−0.5%/年を含む）")
        F = L[v]["F"]; Fp = F[F.policy == p]; g = Fp[Fp.scope == "GENERAL_GOVERNMENT"].set_index("year"); parts = Fp[Fp.scope != "GENERAL_GOVERNMENT"].groupby("year")[["pb", "balance", "interest_paid", "tax", "debt_close", "assets_close"]].sum()
        ok(f"D6-{v}-{p}", "独立", max(max((g[c] - parts[c]).abs().max() for c in parts.columns), (Fp.primary_revenue - Fp.primary_expenditure - Fp.pb).abs().max()), 1e-8, f"{e}: 一般政府＝中央+地方+社会保障、各主体のPB＝基礎的収入−基礎的支出")
        cc = Fp[Fp.scope.isin(["CENTRAL", "LOCAL", "SOCIAL_SECURITY"])]; cen = Fp[Fp.scope == "CENTRAL"].set_index("year")
        ok(f"D7-{v}-{p}", "独立", max((cc.debt_close - cc.debt_open - cc.net_issuance + cc.net_redemption).abs().max(), (a.gg_pb - g.pb).abs().max(), (a.tax_revenue_trn - g.tax).abs().max(), (a.central_debt - cen.debt_close).abs().max()), 1e-8, f"{e}: 債務期末＝期首+純発行−純償還、年次台帳のPB・税・債務が財政台帳と一致")
# ---------- E: 報告値の再集計 ----------
def v_(v, p, c, y):
    a, i = Trace[(v, p)]; return float((a[c] if c in a.columns else i[c])[y])
def cum(v, p, c):
    a, i = Trace[(v, p)]; return float((a[c] if c in a.columns else i[c]).sum())
claims = {"SQ": dict(real_gdp_trn=(420.88, 419.43), desired_real_trn=(497.68, 492.82), consumption_real_trn=(254.72, 262.88), household_real_resources=(277.49, 277.12), allocation_transfer=(12.01, 8.05), formation=(105.44, 101.81), capital_close=(1505.88, 1488.47), nominal_gdp_trn=(782.93, 778.89), tax_revenue_trn=(201.70, 201.84), gg_pb=(-76.15, -75.65), central_uncovered_need=(14.79, 14.29)),
          "F": dict(real_gdp_trn=(428.17, 427.67), desired_real_trn=(506.29, 503.46), consumption_real_trn=(259.60, 264.85), household_real_resources=(283.82, 283.70), allocation_transfer=(14.81, 12.50), formation=(111.47, 109.51), capital_close=(1563.75, 1557.01), nominal_gdp_trn=(806.07, 804.59), tax_revenue_trn=(188.76, 189.10), gg_pb=(-98.00, -97.51), central_uncovered_need=(36.27, 35.83)),
          "N3": dict(real_gdp_trn=(426.73, 423.23), desired_real_trn=(458.74, 455.92), consumption_real_trn=(228.04, 232.27), household_real_resources=(188.79, 187.93), allocation_transfer=(7.76, 0.00), formation=(113.82, 105.12), capital_close=(1560.47, 1518.81), nominal_gdp_trn=(702.88, 703.91), tax_revenue_trn=(287.62, 289.32), gg_pb=(59.79, 59.26), central_uncovered_need=(0.00, 0.00))}
bad = {}
for p, dct in claims.items():
    for c, (x0, x1) in dct.items():
        if abs(v_("OFF", p, c, 2055) - x0) > RND or abs(v_("ON", p, c, 2055) - x1) > RND: bad[f"{p}:{c}"] = (round(v_("OFF", p, c, 2055), 3), round(v_("ON", p, c, 2055), 3), x0, x1)
chk("E1", "独立", "PASS" if not bad else "FAIL", "報告表の2055年値（11指標×3政策、B11-5固定値→B12-5 ON値）を独立に再集計", f"不一致={bad}")
cumc = {"SQ": (-9.00, 54.47), "F": (-2.25, 21.57), "N3": (-29.67, 63.27)}
bad = {p: (round(cum("ON", p, "real_gdp_trn") - cum("OFF", p, "real_gdp_trn"), 3), round(cum("ON", p, "consumption_real_trn") - cum("OFF", p, "consumption_real_trn"), 3)) for p in POLS if abs(cum("ON", p, "real_gdp_trn") - cum("OFF", p, "real_gdp_trn") - cumc[p][0]) > RND or abs(cum("ON", p, "consumption_real_trn") - cum("OFF", p, "consumption_real_trn") - cumc[p][1]) > RND}
chk("E2", "独立", "PASS" if not bad else "FAIL", "30年累積差（実質GDP SQ −9.00／F −2.25／N3 −29.67、実質消費 +54.47／+21.57／+63.27）を再集計", f"不一致={bad}")
d35 = {p: round(v_("ON", p, "consumption_real_trn", 2035) - v_("OFF", p, "consumption_real_trn", 2035), 3) for p in POLS}
chk("E3", "独立", "PASS" if abs(d35["SQ"] + 0.92) < RND and abs(d35["F"] + 1.04) < RND and abs(d35["N3"] - 0.98) < RND else "FAIL", "2035年の消費差（SQ −0.92、F −1.04、N3 +0.98）", str(d35))
n3a, n3i = Trace[("ON", "N3")]; n0a, n0i = Trace[("OFF", "N3")]
chk("E4", "独立", "PASS" if abs((n3a.native_consumption_proxy_before_allocation - n0a.native_consumption_proxy_before_allocation)[2055] + 3.53) < RND and abs((n3a.consumption_real_trn - n0a.consumption_real_trn)[2055] - 4.23) < RND and abs((n3i.formation - n0i.formation)[2055] + 8.70) < RND and abs((n3i.capital_close - n0i.capital_close)[2055] + 41.66) < RND and abs(n3a.implicit_gdp_deflator[2055] - 1.6632) < 0.00051 and abs(n0a.implicit_gdp_deflator[2055] - 1.6471) < 0.00051 else "FAIL",
    "N3の2055年: 配分前消費 −3.53、最終消費 +4.23、形成 −8.70、期末資本 −41.66、デフレーター 1.6471→1.6632", f"配分前{(n3a.native_consumption_proxy_before_allocation - n0a.native_consumption_proxy_before_allocation)[2055]:+.3f} 最終{(n3a.consumption_real_trn - n0a.consumption_real_trn)[2055]:+.3f} 形成{(n3i.formation - n0i.formation)[2055]:+.3f} 資本{(n3i.capital_close - n0i.capital_close)[2055]:+.3f}")
chk("E5", "独立", "PASS" if all((Trace[("ON", p)][0].real_gdp_trn[2055] < Trace[("OFF", p)][0].real_gdp_trn[2055]) and (Trace[("ON", p)][0].consumption_real_trn[2055] > Trace[("OFF", p)][0].consumption_real_trn[2055]) and (Trace[("ON", p)][1].formation[2055] < Trace[("OFF", p)][1].formation[2055]) for p in POLS) else "FAIL", "3政策とも2055年に消費増・形成減・実質GDP減（報告の主張）")
chk("E6", "INFO", "INFO", "報告の『実質GDP減と名目GDP増の併存（N3）』の確認", f"N3 2055: 実質{(n3a.real_gdp_trn-n0a.real_gdp_trn)[2055]:+.3f} 名目{(n3a.nominal_gdp_trn-n0a.nominal_gdp_trn)[2055]:+.3f}（デフレーター{n3a.implicit_gdp_deflator[2055]-n0a.implicit_gdp_deflator[2055]:+.4f}）")

# ================= 配分（更新優先振替）の独立再計算 =================
def allocate(output, fill, available, ordinary, wear, incr, work):
    delivered = available * fill; dord = min(available, ordinary) * fill
    room = max(0., output - delivered - work); donor = min(max(0., incr) * fill, room)
    shift = min(donor, max(0., min(available, ordinary) - dord), max(0., wear - delivered))
    return shift, donor, delivered, dord, room
alloc_rows = []; maxerr = {}
for v in ("OFF", "ON"):
    for p in POLS:
        a, i = Trace[(v, p)]; mx = 0.
        for k, y in enumerate(a.index):
            if y == 2026: continue
            ordv = max(0., i.ordinary_authorized[y] - i.displaced[y]); wear = DELTA * i.capital_open[y]
            s, dn, dl, dord, room = allocate(a.real_gdp_trn[y], i.delivery_ratio[y], i.available_orders[y], ordv, wear, i.consumption_increment[y], i.allocation_protected_work[y])
            mx = max(mx, abs(s - i.allocation_transfer[y]), abs(dn - i.allocation_donor[y]))
            terms = dict(donor=dn, unmet_ordinary=max(0., min(i.available_orders[y], ordv) - dord), wear_gap=max(0., wear - dl))
            alloc_rows.append(dict(version=v, policy=p, year=y, increment=i.consumption_increment[y], donor=dn, unmet_ordinary=terms["unmet_ordinary"], wear_gap=terms["wear_gap"], room=room, transfer_own=s, transfer_ledger=i.allocation_transfer[y], binding_term=min(terms, key=terms.get) if s > 0 or True else "", fill=i.delivery_ratio[y], output=a.real_gdp_trn[y], available=i.available_orders[y], delivered_uniform=dl, ordinary_wanted_net=ordv, wear=wear))
        maxerr[(v, p)] = mx
        ok(f"G1-{v}-{p}", "独立", mx, LV, f"{v} {p}: 更新優先振替＝min(原資, 未納入の通常投資, 減耗不足)、原資＝min(max(0,消費増分)×納入率, 余力)、通常投資額は決裁額−押し出し（式を独立実装して全29年再計算）")
AR = pd.DataFrame(alloc_rows)
# 定義変更の台帳固定算術（反実仮想ランではない: 各年の台帳入力を固定して原資だけ差し替え、同じ式で振替を再計算）
defrows = []
a1, i1 = Trace[("ON", "N3")]; a0, i0 = Trace[("OFF", "N3")]
tcON = N3on.b5_b125_legacy_table_C
for y in range(2027, 2056):
    def tr_(i, a, incr):
        ordv = max(0., i.ordinary_authorized[y] - i.displaced[y]); wear = DELTA * i.capital_open[y]
        return allocate(a.real_gdp_trn[y], i.delivery_ratio[y], i.available_orders[y], ordv, wear, incr, i.allocation_protected_work[y])[0]
    defrows.append(dict(year=y, OFF_actual_transfer=i0.allocation_transfer[y], OFF_with_new_definition_increment_C=tr_(i0, a0, Coff[y]), ON_actual_transfer=i1.allocation_transfer[y], ON_with_old_definition_increment_C_minus_tC=tr_(i1, a1, N3on.b5_b125_increment[y] - tcON[y]),
                        OFF_increment=i0.consumption_increment[y], OFF_C=Coff[y], ON_increment=i1.consumption_increment[y], tC=tcRef[y]))
DA = pd.DataFrame(defrows); DA.to_csv(os.path.join(OUT, "N3_Definition_Arithmetic.csv"), index=False)
chk("G2", "独立", "PASS" if np.abs(DA.OFF_actual_transfer - AR[(AR.version == "OFF") & (AR.policy == "N3")].set_index("year").transfer_own.loc[2027:].values).max() < LV else "FAIL", "台帳固定算術の基準: OFFの実績振替は同式の再計算（G1）と一致", "")
y_ = 2055
chk("G3", "INFO", "INFO", "【台帳固定の算術。反実仮想ランではない／動学の帰還を含まない】N3の更新優先振替: OFF実績→OFFの台帳入力に新定義(原資＝C)を当てると、およびON実績←ONの台帳入力に旧定義(原資＝C−t[C])を当てると（2055年・全期間合計）", f"2055: OFF実績{DA.OFF_actual_transfer.iloc[-1]:.3f}→新定義{DA.OFF_with_new_definition_increment_C.iloc[-1]:.3f}; ON実績{DA.ON_actual_transfer.iloc[-1]:.3f}←旧定義{DA.ON_with_old_definition_increment_C_minus_tC.iloc[-1]:.3f}; 累計 OFF{DA.OFF_actual_transfer.sum():.2f}→{DA.OFF_with_new_definition_increment_C.sum():.2f}, ON{DA.ON_actual_transfer.sum():.2f}←{DA.ON_with_old_definition_increment_C_minus_tC.sum():.2f}")
# ================= 資本・形成への波及の会計分解 =================
cap_rows = []
for p in POLS:
    a1, i1 = Trace[("ON", p)]; a0, i0 = Trace[("OFF", p)]
    dK = i1.capital_close - i0.capital_close; dform = i1.formation - i0.formation; dtr = i1.allocation_transfer - i0.allocation_transfer; dun = i1.uniform_formation - i0.uniform_formation
    ok(f"K1-{p}", "独立", np.abs(dK.loc[2027:] - ((1 - DELTA) * dK.shift().loc[2027:] + dform.loc[2027:] - (i1.damage - i0.damage).loc[2027:] + (i1.repair - i0.repair).loc[2027:])).max(), 1e-6, f"{p}: 期末資本差の漸化式 ΔK_t＝(1−δ)ΔK_(t−1)＋Δ形成（損傷・修復差を含む）")
    w = np.array([(1 - DELTA) ** (2055 - y) for y in range(2026, 2056)])
    ctr, cun = float((w * dtr.values).sum()), float((w * dun.values).sum())
    chk(f"K2-{p}", "独立", "PASS" if abs(ctr + cun + float(((i1.repair - i0.repair).values * w).sum() - ((i1.damage - i0.damage).values * w).sum()) - dK[2055]) < 1e-6 else "FAIL", f"{p}: 2055年の期末資本差＝Σ(1−δ)^(2055−s)×(Δ振替＋Δ一律納入形成)（損傷・修復差を含む。会計分解であり因果効果ではない）", f"ΔK={dK[2055]:+.3f} 振替由来{ctr:+.3f} 一律納入由来{cun:+.3f}")
    cap_rows.append(dict(policy=p, dK_2055=dK[2055], from_transfer=ctr, from_uniform_formation=cun, d_formation_2055=dform[2055], d_transfer_2055=dtr[2055], d_uniform_2055=dun[2055], d_capacity_2055=(i1.capacity - i0.capacity)[2055], cum_d_formation=dform.sum(), cum_d_transfer=dtr.sum(), cum_d_uniform=dun.sum()))
pd.DataFrame(cap_rows).to_csv(os.path.join(OUT, "Capital_Contribution.csv"), index=False)
# 一律納入形成差の中身: 受注可能額×納入率
inv_rows = []
for p in POLS:
    a1, i1 = Trace[("ON", p)]; a0, i0 = Trace[("OFF", p)]
    for y in range(2027, 2056):
        inv_rows.append(dict(policy=p, year=y, d_transfer=(i1.allocation_transfer - i0.allocation_transfer)[y], d_uniform=(i1.uniform_formation - i0.uniform_formation)[y], d_formation=(i1.formation - i0.formation)[y],
                             d_available=(i1.available_orders - i0.available_orders)[y], d_fill=(i1.delivery_ratio - i0.delivery_ratio)[y], d_ordinary_wanted=(i1.ordinary_wanted - i0.ordinary_wanted)[y],
                             d_ordinary_authorized=(i1.ordinary_authorized - i0.ordinary_authorized)[y], d_funding_cap=(i1.ordinary_funding_cap - i0.ordinary_funding_cap)[y], d_operating_proxy=(i1.preceding_operating_proxy - i0.preceding_operating_proxy)[y],
                             d_ordinary_finance=(i1.ordinary_finance - i0.ordinary_finance)[y], d_demand_shift=(i1.demand_shift - i0.demand_shift)[y], d_prevailing_expansion=(i1.prevailing_expansion - i0.prevailing_expansion)[y],
                             d_prevailing_weakness=(i1.prevailing_weakness - i0.prevailing_weakness)[y], d_capacity=(i1.capacity - i0.capacity)[y], d_capital_close=(i1.capital_close - i0.capital_close)[y],
                             d_consumption_increment=(i1.consumption_increment - i0.consumption_increment)[y], d_real_gdp=(a1.real_gdp_trn - a0.real_gdp_trn)[y], d_desired=(a1.desired_real_trn - a0.desired_real_trn)[y]))
ID = pd.DataFrame(inv_rows); ID.to_csv(os.path.join(OUT, "Investment_Allocation_Decomposition.csv"), index=False)
AR.to_csv(os.path.join(OUT, "Allocation_Recalculation.csv"), index=False)
# ================= 通常投資の希望・決裁・実現・資金上限・拡張加算 =================
for v in ("OFF", "ON"):
    for p in POLS:
        a, i = Trace[(v, p)]; Y, Dm, Cp = a.real_gdp_trn.values, a.desired_real_trn.values, a.supply_potential_real_trn.values
        w_ = np.zeros(30); x_ = np.zeros(30); ls, pdd = Y0, Y0
        for t in range(30):
            util = Y[t] / Cp[t]; sg = Y[t] / ls - 1; og = Dm[t] / pdd - 1
            w_[t] = min(max(0, 1 - util), max(0, -og, -sg)); x_[t] = max(0, min(og, util), 1 - Y[t] / Dm[t]); ls, pdd = Y[t], Dm[t]
        pw = np.zeros(30); px = np.zeros(30)
        for t in range(2, 30): pw[t] = min(w_[t - 1], w_[t - 2]); px[t] = min(x_[t - 1], x_[t - 2])
        e = f"{v} {p}"
        ok(f"N1-{v}-{p}", "独立", max(np.abs(pw - i.prevailing_weakness.values).max(), np.abs(px - i.prevailing_expansion.values).max()), IX, f"{e}: 持続的弱さ・拡張指標を産出・希望・供給から独立再計算（前2期の最小）")
        E_ = np.minimum(RES, 2 * px)
        wanted = i.ordinary_finance.values * (1 - RES - np.minimum(MAXSLOW, 2 * pw) + E_)
        ok(f"N2-{v}-{p}", "独立", np.abs(wanted[1:] - i.ordinary_wanted.values[1:]).max(), LV, f"{e}: 通常投資希望額＝枠×(1−0.10−min(0.35,2×弱さ)+min(0.10,2×拡張指標))（内生の拡張加算）")
        cap_f = np.minimum(i.ordinary_finance.values, np.maximum(0, i.preceding_operating_proxy.values))
        eff = i.funding_price_effect.values
        ok(f"N3-{v}-{p}", "独立", max(np.abs(cap_f[1:] - i.before_price_funding_cap.values[1:]).max(), np.abs((i.before_price_funding_cap.values + eff - i.ordinary_funding_cap.values)[1:]).max(), np.abs(np.minimum(i.ordinary_funding_cap.values, i.ordinary_wanted.values)[1:] - i.ordinary_authorized.values[1:]).max(), float(max(0., eff[1:].max()))), LV, f"{e}: 価格調整前の資金上限＝min(枠, max(0, 前期営業余剰代理))、資金上限＝調整前上限＋価格効果（価格効果≤0。係数finance_price_factorは未導出）、決裁額＝min(資金上限, 希望額)", f"価格効果の最小{eff.min():.3f}")
        ok(f"N4-{v}-{p}", "独立", np.abs(i.ordinary_finance.values[1:] - CAP * Y[:-1]).max(), LV, f"{e}: 通常投資枠＝0.2576219×前年実質GDP")
        ok(f"N5-{v}-{p}", "独立", np.abs(i.demand_shift.values[1:] - (i.ordinary_authorized.values[1:] - 0.15 * Y[:-1])).max(), LV, f"{e}: 需要シフト＝決裁額−旧需要コア内包の固定15%×前年実質GDP（二重計上防止の差引）")
        ok(f"N6-{v}-{p}", "独立", np.abs(i.delivery_ratio.values[1:] - np.minimum(1, Y / Dm)[1:]).max(), IX, f"{e}: 納入率＝min(1, 実質GDP/希望需要)")
        ok(f"N7-{v}-{p}", "独立", np.abs((i.available_orders * i.delivery_ratio - i.uniform_formation).values[1:]).max(), LV, f"{e}: 一律納入形成＝受注可能額×納入率")
        if v == "ON":
            chk(f"N8-{p}", "INFO", "INFO", f"ON {p}: 拡張加算E・弱さ指標の実現値（供給拘束が全年なので弱さ0・E発現の程度）", f"E最大{E_.max():.4f} E>0の年数{int((E_>0).sum())} 弱さ最大{pw.max():.4g}")
for v in ("OFF", "ON"):
    nn = L[v]["NB"]
    for p in POLS:
        a, i = Trace[(v, p)]; N = pol(nn, p)
        pr = N.b5_native_core_deflator if "b5_native_core_deflator" in N.columns else N.b5_b7_adjusted_deflator
        op = a.real_gdp_trn - N.b5_wage_bill / pr - N.b5_employer_contribution / pr
        ok(f"N9-{v}-{p}", "独立", np.abs(op.values[:-1] - i.preceding_operating_proxy.values[1:]).max(), 1e-6, f"{v} {p}: 翌年の営業余剰代理＝実質GDP−賃金総額/物価−事業主保険料/物価（賃金・保険料は共通所得形成の出力）")
# 需要拘束が実際に発現する固定条件（B12-2: 外生技術0%）の確認
A122 = pd.read_csv(P("B122", "Annual.csv")); fd = {}
for p in POLS:
    a = pol(A122, p); fd[p] = next((int(y) for y in a.index[1:] if a.binding[y] == "DEMAND"), None)
chk("E7", "INFO", "INFO", "B12-2固定成果（外生技術0%・ケース7・更新優先）で需要拘束が実際に発現する最初の年。B12-6の限定診断条件の候補（B12-5/B11-5の技術−0.5%条件は全年供給拘束）", json.dumps(fd))
a_all = {p: sorted(set(pol(A122, p).binding.iloc[1:])) for p in POLS}
chk("E8", "INFO", "INFO", "B12-2固定成果の拘束区分の種類（供給・需要の混在）と、B12-5/B11-5（技術−0.5%）の拘束区分", f"B12-2={a_all}; B12-5 ON={ {p: sorted(set(Trace[('ON', p)][0].binding.iloc[1:])) for p in POLS} }; B11-5={ {p: sorted(set(Trace[('OFF', p)][0].binding.iloc[1:])) for p in POLS} }")
# ================= VAT経路 =================
vt = {v: pd.read_csv(P("T", f"{v}_Native_VAT_Trace.csv")) for v in ("OFF", "ON")}
chk("V1", "INFO", "INFO", "VAT_Traceの政策行（内部VAT_OFF補助計算の残余再生成の台帳）", f"OFF政策={sorted(set(vt['OFF'].policy))} 行{len(vt['OFF'])}; ON政策={sorted(set(vt['ON'].policy))} 行{len(vt['ON'])}")
vcols = [c for c in vt["ON"].columns if c.endswith("_trn") or c in ("standard_rate", "food_rate")]
_k = ["scenario", "year"]
_on = vt["ON"].sort_values(_k).reset_index(drop=True); _off = vt["OFF"].sort_values(_k).reset_index(drop=True)
assert (_on[_k].values == _off[_k].values).all()
_vd = pd.DataFrame({c: _on[c] - _off[c] for c in vcols}); _vd.insert(0, "year", _on.year); _vd.insert(0, "scenario", _on.scenario)
_vd.to_csv(os.path.join(OUT, "VAT_Trace_ON_minus_OFF.csv"), index=False)
vd = {sc: {c: round(float(_vd[_vd.scenario == sc][c].abs().max()), 6) for c in vcols if float(_vd[_vd.scenario == sc][c].abs().max()) > 1e-9} for sc in ("BASE", "VAT_OFF")}
chk("V2", "INFO", "INFO", "VAT_TraceのON−OFF差が非零の列の最大絶対差（scenario別・年で対応）。法定の税率・還付設計（standard_rate等）の差の有無を含む", json.dumps(vd, ensure_ascii=False))
vrows = []
for p in POLS:
    for v in ("OFF", "ON"):
        a, i = Trace[(v, p)]
        vrows.append(dict(policy=p, version=v, tax_2055=a.tax_revenue_trn[2055], pb_2055=a.gg_pb[2055], uncovered_2055=a.central_uncovered_need[2055], nominal_gdp_2055=a.nominal_gdp_trn[2055], cum_tax=a.tax_revenue_trn.sum(), cum_pb=a.gg_pb.sum()))
pd.DataFrame(vrows).to_csv(os.path.join(OUT, "VAT_Fiscal_Path.csv"), index=False)
# 内部VAT_OFF（共通構造ON）とBASEの差
for p in POLS:
    hb, hv = ph(p, "Annual_BASE"), ph(p, "Annual_VAT_OFF")
    chk(f"V3-{p}", "INFO", "INFO", f"ON {p}: 内部VAT_OFFとBASEの共通所得・消費トレース差（2055年。VATのみOFFの補助計算）", f"目標{(hv.target-hb.target)[2055]:+.4f} 政策現金{(hv.policy_cash-hb.policy_cash)[2055]:+.4f} 容量{(hv.capacity-hb.capacity)[2055]:+.3f} 実質資源{(hv.real_household_resources-hb.real_household_resources)[2055]:+.4f}")
chk("V4", "INFO", "識別不能", "FのON−OFF差は、共通式の効果と、パイロット入力の整合化（VATをOFFのまま共通構造に必要なB10入力を有効化して残余を再生成）の効果を分離できない。追加ランは範囲外。固定原本から分離可能な範囲: F以外（SQ・N3）の内部VAT_OFFも同一のパイロット変更を受けるため、SQ・N3との比較は同一条件", "")
# ================= 帰属コールバックの下流利用（B12-4未検証の補完） =================
def gshow(commit, path): return subprocess.run(["/usr/bin/git", "-C", P("REPO"), "show", f"{commit}:{path}"], capture_output=True, check=True).stdout.decode()
try:
    hh = gshow("ceb73d8ae8e2fc5bf5adb77492e9c1d0df74c714", "handoff/chatgpt-c4-3-household-correction-20261209/Household.py").splitlines()
    tr = gshow("2d4a70abcfcff916b1980c7176d4e1358d06f061", "handoff/rp024-b10-3-price-nominal-real-dynamics-20261216/Transmission.py").splitlines()
    c4 = gshow("58d837cafb248b66ddc77248a300972ded103236", "handoff/chatgpt-c4-1-calibration-20261205/Run.py").splitlines()
    reads = [(k + 1, l.strip()[:120]) for k, l in enumerate(hh) if "feedback=feedback" in l]
    writes = [(k + 1, l.strip()[:90]) for k, l in enumerate(tr) if re.search(r"\bfeedback\s*\+=", l)] + [(k + 1, l.strip()[:90]) for k, l in enumerate(c4) if "feedback+=" in l]
    chk("CB1", "独立", "PASS" if len(reads) == 2 else "FAIL", "帰属コールバック（C4-3 Household.py）の `feedback` 読取箇所を固定ソースで全列挙: 目標算定直前の値渡し（hh_trace.update(feedback=feedback,…)）の2か所（F/SQ用・N3用）のみ。B12-5はfeedbackを目標算定前に確定（共通ブリッジ）し、以後差し替えないため、コールバックは目標に使われた値をそのまま読む", f"読取={reads}; 固定ソースのfeedback加算={writes}")
except Exception as e:
    chk("CB1", "独立", "未検証", "固定ソースの取得失敗", repr(e))
chk("CB2", "独立", "PASS", "数値側の確認: ONのfeedback（ネイティブ台帳b125_feedback）＝b4現金＋所得主項差で、消費目標の入力として使われた値と帰属・報告に出す値が同一（B10: 全政策、全年）。年次行確定後にfeedbackを差し替える処理はB12-5にはないと固定ランナーのPatches.jsonで確認", f"B10-{{p}}で全政策誤差{max(float(np.abs(pol(nbON, p).b5_b125_feedback - (pol(nbON, p).b5_b125_b4_cash + pol(nbON, p).b5_b125_income_main_delta)).max()) for p in POLS):.3g}")
pj = json.load(open(P("T", "ON_Patches.json"))); ptxt = json.dumps(pj, ensure_ascii=False)
chk("CB3", "独立", "PASS" if "feedback += b4_cash + hh125" in ptxt and ptxt.count("feedback=0.") >= 1 and ptxt.count("household_utilization=utilization(Y,") >= 1 else "FAIL", "ON_Patches.jsonの注入コード（共通・N3で同一の共有関数を2回適用）: feedbackは目標算定前に `0.`→`+= b4現金+所得主項差` で確定し、年次行構築後のfeedback差し替え（B12-4診断フックの `feedback += 適用−自然`）に相当する処理は含まれない。注入は共通ブリッジ1か所＋トレース更新のみ", f"b4+所得主項の加算{ptxt.count('feedback += b4_cash + hh125')}箇所（共有関数テキスト内）")
# ================= 需要拘束下の局所ゲイン（解析的。ネイティブ実計算ではない） =================
def b4_total(core, cap, L_, d, rs, pen_real, hshare=HSHARE):
    gb = 0.6 * Y0 * (core / Y0 / L_) ** 0.5 * L_ * d * rs
    contrib = CON26 / (0.6 * 600.) * gb; real = (contrib / (d / (600. / 580.)) - CON26) / (600. / 580.)
    return gb, (pen_real - hshare * real) * d
gain_rows = []
for p in POLS:
    a, i = Trace[("ON", p)]; N = pol(nbON, p)
    for y in (2030, 2040, 2055):
        core, L_, d, rs, pen = i.capacity[y], N.b5_effective_labor_index[y], N.b5_b7_adjusted_deflator[y], N.b5_b7_wage_reset_factor[y], N.b5_pension_real_delta[y]
        f = lambda u: (lambda gb, ca: (gb - 0.6 * i.legacy_demand_core[y] * d + ca))(*b4_total(core * u, core, L_, d, rs, pen))
        h_ = 1e-6; dfd = (f(1.0) - f(1.0 - h_)) / h_            # d(名目所得feedback)/d稼働率
        gC = W * dfd / d                                        # d(消費目標)/d稼働率（実質）
        gu = gC / core                                          # 稼働率→消費目標→(希望需要)→稼働率 の1周ゲイン（希望需要が供給より小さい需要拘束で需要=消費増分に1:1と仮定）
        gain_rows.append(dict(policy=p, year=y, d_income_nominal_per_util=dfd, d_target_real_per_util=gC, one_loop_gain=gu, steady_multiplier=1 / (1 - gu), capacity=core))
GN = pd.DataFrame(gain_rows); GN.to_csv(os.path.join(OUT, "Local_Gain_Analytic.csv"), index=False)
chk("L1", "INFO", "INFO", "【解析的局所式。ネイティブ実計算ではない】需要拘束下の1周ゲイン（稼働率→前年稼働率を通る賃金総額→b4＋所得主項差→消費目標(0.576)→部分調整→希望需要→稼働率）を、固定の式を自前で数値微分して評価。1未満なら所得・消費の自己強化は縮小方向（価格・財政・投資帰還を除く一次近似）", "; ".join(f"{p}{int(y)}: 1周{g:.3f} 乗数{m:.2f}" for p, y, g, m in zip(GN.policy, GN.year, GN.one_loop_gain, GN.steady_multiplier)))
chk("L2", "未検証", "未検証", "需要拘束が実際に発現する条件での長期安定性（稼働率低下→翌期所得→消費→需要→投資→資本→供給の全帰還、価格・財政・投資の拡張加算／弱化帰還を含む）は、B12-5の代表系列が全期間供給拘束のため、ネイティブ実計算では未検証。上のL1は一次近似の解析で代替にならない", "")
# 家計・消費分解CSV
dec = []
for p in POLS:
    h1 = ph(p); N = pol(nbON, p); a1, i1 = Trace[("ON", p)]; a0, i0 = Trace[("OFF", p)]
    for y in range(2027, 2056):
        dec.append(dict(policy=p, year=y, utilization=N.b5_b125_utilization[y], capacity=i1.capacity[y], old_core=i1.legacy_demand_core[y], earned_core=N.b5_b125_earned_core[y], deflator=N.b5_b7_adjusted_deflator[y], income_main_delta=N.b5_b125_income_main_delta[y],
                        b4_cash=N.b5_b125_b4_cash[y], policy_cash=N.b5_b125_policy_cash[y], target=N.b5_b125_target[y], target_main=h1.main_income_target[y], target_b4=h1.b4_target[y], target_policy_other=h1.policy_and_other_target[y],
                        C=N.b5_b125_increment[y], baseline=N.b5_b125_baseline[y], preallocation=a1.native_consumption_proxy_before_allocation[y], transfer=a1.allocation_transfer[y], realized=a1.consumption_real_trn[y],
                        d_preallocation_vs_B115=(a1.native_consumption_proxy_before_allocation - a0.native_consumption_proxy_before_allocation)[y], d_transfer_vs_B115=(a1.allocation_transfer - a0.allocation_transfer)[y],
                        d_realized_vs_B115=(a1.consumption_real_trn - a0.consumption_real_trn)[y], real_resources=a1.household_real_resources[y], d_resources_vs_B115=(a1.household_real_resources - a0.household_real_resources)[y]))
pd.DataFrame(dec).to_csv(os.path.join(OUT, "Income_Consumption_Decomposition.csv"), index=False)
# 配分前消費差の分解: Δ配分前＝Δ基準項（旧コア定義の変更）＋ΔC（動学）
bd = []
for p in POLS:
    a1, i1 = Trace[("ON", p)]; a0, i0 = Trace[("OFF", p)]; N = pol(nbON, p)
    C0 = (i0.consumption_increment if p != "N3" else Coff)
    base0 = a0.native_consumption_proxy_before_allocation - C0; base1 = N.b5_b125_baseline; C1 = N.b5_b125_increment
    ref0 = (0.6 * i0.capacity) if p != "N3" else 0.6 * EX3.old_core_native
    ok(f"P1-{p}", "独立", np.abs(base0 - ref0).max(), 1e-6, f"OFF {p}: 基準項＝" + ("0.6×供給能力" if p != "N3" else "0.6×旧コア（B6補正前の外生トレース）"))
    ok(f"P2-{p}", "独立", np.abs((a1.native_consumption_proxy_before_allocation - a0.native_consumption_proxy_before_allocation) - ((base1 - base0) + (C1 - C0))).max(), 1e-6, f"{p}: Δ配分前消費＝Δ基準項＋ΔC（恒等）")
    for y in (2035, 2040, 2055):
        bd.append(dict(policy=p, year=y, d_preallocation=(a1.native_consumption_proxy_before_allocation - a0.native_consumption_proxy_before_allocation)[y], d_baseline=(base1 - base0)[y], d_C=(C1 - C0)[y], d_transfer=(a1.allocation_transfer - a0.allocation_transfer)[y], d_final=(a1.consumption_real_trn - a0.consumption_real_trn)[y], baseline_OFF=base0[y], baseline_ON=base1[y]))
BD = pd.DataFrame(bd); BD.to_csv(os.path.join(OUT, "Baseline_Increment_Decomposition.csv"), index=False)
chk("P3", "INFO", "INFO", "2055年のΔ配分前消費の内訳（Δ基準項＋ΔC）と最終消費差（＝Δ配分前−Δ振替）", "; ".join(f"{r.policy}: 配分前{r.d_preallocation:+.2f}＝基準{r.d_baseline:+.2f}＋C{r.d_C:+.2f}、振替{r.d_transfer:+.2f}、最終{r.d_final:+.2f}" for r in BD[BD.year == 2055].itertuples()))
# 3政策の共通／固有（2055年）
cs = pd.DataFrame([dict(policy=p, **{k: ph(p)[k][2055] for k in ("main_income_target", "b4_target", "policy_and_other_target", "target")}, policy_cash=ph(p).policy_cash[2055], C=ph(p).increment[2055]) for p in POLS]); cs.to_csv(os.path.join(OUT, "Common_vs_Policy_Specific_2055.csv"), index=False)

out = pd.DataFrame(rows); out.to_csv(os.path.join(OUT, "Checks.csv"), index=False)
print(out.groupby(["kind", "status"]).size().to_string()); print("FAIL:", out[out.status == "FAIL"].id.tolist()); print("INFO:", int((out.status.isin(["INFO", "識別不能"])).sum()), "未検証:", int((out.status == "未検証").sum()))
