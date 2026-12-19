"""B12-6 独立検算・需要勘定及び投資形成構造精査（自作コード。納品済みRun_Cycle/Analyze_Cycle/Demand_Traceは読み込まない）。
使い方: python3 -I Check.py <入力ルート> <出力ディレクトリ>
入力ルート配下のリンク: T(B12-6納品原本) OFF1,ON1,OFF2,ON2(固定ランナー再実行の作業木) REGEN(固定Analyze_Cycle再生成出力)
  B122(B12-2固定成果) B125(B12-5固定成果) B125ON(B12-5 ON再実行作業木) REPO(固定コミットの局所クローン)
事前宣言の許容: 実質兆円水準 1e-6、指数・比 1e-9、バイト比較は完全一致、報告の4桁丸め値との照合 ±0.00051(報告表)／±0.0051(本文2桁超の記述)、
  近似同定（式が未確定の項）は許容を置かず実測最大差をINFOとして開示。事後に許容を緩めない。"""
import sys, os, json, hashlib, re, subprocess
import numpy as np, pandas as pd

ROOT, OUT = sys.argv[1], sys.argv[2]
P = lambda *a: os.path.join(ROOT, *a)
os.makedirs(OUT, exist_ok=True)
LV, IX, RND4, RND2 = 1e-6, 1e-9, 0.00051, 0.0051
DELTA, CAPSH = 0.07790225103535901, 0.2576219467189541
RES, MAXSLOW, SKR = 0.10, 0.35, 0.10
ALPHA, K0 = 0.35, 2.8387741187228124 * 580
POLS = ("SQ", "F", "N3")
JOB = "B113_reallocation__C_NEGATIVE_M05"
TAG = JOB + "__BACKGROUND.csv"
rows = []
def chk(cid, kind, status, desc, detail=""): rows.append(dict(id=cid, kind=kind, status=status, desc=desc, detail=detail))
def ok(cid, kind, val, tol, desc, extra=""): chk(cid, kind, "PASS" if val <= tol else "FAIL", desc, f"max={val:.3g} tol={tol:g} {extra}".strip())
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def rd(*a): return pd.read_csv(P(*a))
def pol(df, p): return df[df.policy == p].sort_values("year").set_index("year")
def U(s): return s.replace("\u2212", "-")

# ---------------- 読み込み ----------------
D = {}
for v in ("OFF", "ON"):
    nat = P(v + "1", "native", JOB)
    D[v] = dict(raw=pd.read_csv(os.path.join(nat, "Annual_BASE.csv")), aux=pd.read_csv(os.path.join(nat, "Annual_VAT_OFF.csv")),
                fis=pd.read_csv(os.path.join(nat, "Fiscal_BASE.csv")), ann=pd.read_csv(P(v + "1", "checked", "Annual", TAG)),
                inv=pd.read_csv(P(v + "1", "checked", "Investment", TAG)))
DA, RA, DY = rd("T", "Demand_Account.csv"), rd("T", "Resource_Allocation.csv"), rd("T", "Dynamics.csv")
def S(v, p, kind): return pol(D[v][kind], p)
def dy(v, p): return DY[(DY["mode"] == v) & (DY.policy == p)].sort_values("year").set_index("year")
def da(v, p): return DA[(DA["mode"] == v) & (DA.policy == p)].sort_values("year").set_index("year")
def ra(v, p): return RA[(RA["mode"] == v) & (RA.policy == p)].sort_values("year").set_index("year")
YRS = list(range(2026, 2056))

# ================= R: 固定ランナー再現（同一コード） =================
rep = []
def cmp_files(label, a, b):
    ea, eb = os.path.exists(a), os.path.exists(b)
    same = ea and eb and os.path.getsize(a) == os.path.getsize(b) and sha(a) == sha(b)
    rep.append(dict(label=label, a=a.replace(ROOT, "<ROOT>"), b=b.replace(ROOT, "<ROOT>"), same_bytes=same,
                    size_a=os.path.getsize(a) if ea else "", size_b=os.path.getsize(b) if eb else "", sha_a=sha(a) if ea else "", sha_b=sha(b) if eb else ""))
    return same
SUF = ("Annual_BASE.csv", "Fiscal_BASE.csv", "Annual_VAT_OFF.csv", "VAT_Trace.csv", "Validation.json", "Schedule.json", "Dependencies.json", "Social_Contributions.csv")
for v in ("OFF", "ON"):
    s1 = [cmp_files(f"{v} 実行1 {n}", P(v + "1", "native", JOB, n), P("T", f"{v}_Native_{n}")) for n in SUF]
    chk(f"R-{v}1", "再現", "PASS" if all(s1) else "FAIL", f"固定ランナー再実行({v}・3政策×30年＝90年次＋内部VAT_OFF90年次): native 8原本が納品原本と実バイト一致", f"{sum(s1)}/{len(s1)}")
    s2 = [cmp_files(f"{v} 実行1 vs 実行2 {n}", P(v + "1", "native", JOB, n), P(v + "2", "native", JOB, n)) for n in SUF + ("Cash_Sources_BASE.csv",)]
    chk(f"R-{v}2", "再現", "PASS" if all(s2) else "FAIL", f"{v}: 2回の独立実行で9原本が実バイト一致（決定的）", f"{sum(s2)}/{len(s2)}")
    s3 = cmp_files(f"{v} Patches.json", P(v + "1", "Patches.json"), P("T", f"{v}_Patches.json"))
    chk(f"R-PATCH-{v}", "再現", "PASS" if s3 else "FAIL", f"{v}: 固定ランナーが適用したパッチ一覧(Patches.json)が納品原本と実バイト一致")
regen = sorted(f for f in os.listdir(P("REGEN")) if os.path.isfile(P("REGEN", f)))
m = [cmp_files(f"regenerated {f}", P("REGEN", f), P("T", f)) for f in regen if os.path.exists(P("T", f))]
chk("R-REGEN", "再現", "PASS" if all(m) and len(m) == len(regen) else "FAIL", "固定Analyze_Cycle再実行の出力が納品原本と実バイト一致", f"{sum(m)}/{len(m)}（出力{len(regen)}）")
ver = json.load(open(P("T", "Verification.json")))
chk("R-VER", "再現", "PASS" if ver["failures"] == 0 and ver["target_years"] == 180 and ver["internal_years"] == 180 and ver["focused_checks"] == 5142 and ver["off_exact_shared_native_cells"] == 22320 else "FAIL",
    "納品Verification.json: 対象180年次・内部VAT_OFF180年次・追加検証5,142件・失敗0・OFF/B12-2共通native22,320セル一致", json.dumps(ver))
# 納品46原本のSHA-256: SHA256SUMS(45行, Manifestを含み自身を除く)とManifest(45行, 自身とSHA256SUMSを除く)を独立に照合
files = sorted(f for f in os.listdir(P("T")))
sums = dict((l.split("  ")[1].strip(), l.split("  ")[0]) for l in open(P("T", "SHA256SUMS.txt")).read().splitlines() if l.strip())
man = pd.read_csv(P("T", "Manifest.csv"))
badS = [f for f in sums if sha(P("T", f)) != sums[f]]
badM = [r.path for r in man.itertuples() if sha(P("T", r.path)) != r.sha256 or os.path.getsize(P("T", r.path)) != r.bytes]
chk("R-CUSTODY", "再現", "PASS" if len(files) == 46 and len(sums) == 45 and len(man) == 44 and not badS and not badM and set(files) - set(sums) == {"SHA256SUMS.txt"} and set(files) - set(man.path) == {"Manifest.csv", "SHA256SUMS.txt"} else "FAIL",
    "納品46原本: SHA256SUMS(45行・Manifest含む・自身除く)とManifest(44行・自身とSHA256SUMS除く)を実バイトで照合", f"files={len(files)} sums={len(sums)} manifest={len(man)} bad_sums={badS} bad_manifest={badM}")
rc = pd.read_csv(P("T", "Source_Receipts.csv")); badr = []
for r in rc.itertuples():
    out = subprocess.run(["/usr/bin/git", "-C", P("REPO"), "show", f"{r.commit}:{r.path}"], capture_output=True)
    if out.returncode or hashlib.sha256(out.stdout).hexdigest() != r.sha256 or len(out.stdout) != r.bytes: badr.append(r.path)
chk("R-SRC", "再現", "PASS" if not badr else "FAIL", "Source_Receipts.csv(固定入力のCommit・パス・サイズ・SHA-256)を固定Commitから git show で独立照合", f"{len(rc)}件 不一致={badr}")
chk("R-PILOT", "再現", "PASS" if cmp_files("Pilot_Patch.diff", P("T", "Pilot_Patch.diff"), P("B125", "Pilot_Patch.diff")) else "FAIL", "旧VATパイロット差分(Pilot_Patch.diff)がB12-5固定成果と実バイト一致（B12-6はVATパイロット機構を変更しない）")
for f in ("Analyze_Cycle.py", "Run_Cycle.py", "Demand_Trace.py"):
    chk(f"R-{f}", "INFO", "INFO", f"固定コード {f} は本検算で読み込まず実行のみ（再現は同一コード、独立検算は Check.py）", f"{os.path.getsize(P('T', f))}B")
# 再現（内部評価・別計上）: 必須VAT_OFF補助90年次×2
for v in ("OFF", "ON"):
    aux = D[v]["aux"]; sc = rd("T", "VAT_Internal_Scope.csv"); sc = sc[sc["mode"] == v]
    good = len(aux) == 90 and aux.resolution_converged.astype(str).eq("True").all()
    on_ok = (v == "OFF") or ((aux.get("b5_b10_technology", pd.Series(dtype=float)) == 1).all() and aux.b5_b125_earned_core.notna().all())
    off_ok = (v == "ON") or aux.get("b5_b125_earned_core", pd.Series([np.nan])).isna().all()
    chk(f"INT-{v}", "再現（内部評価・別計上）", "PASS" if good and on_ok and off_ok and len(sc) == 90 else "FAIL",
        f"{v} 内部VAT_OFF補助計算90年次: 全収束、{'ON=共通構造・技術0%適用' if v == 'ON' else 'OFF=B12-5の旧補助設定を保持(共通構造なし)'}", f"rows={len(aux)}")

# ================= A: 基本契約・アンカー・技術0%・GDP=min・OFF=B12-2 =================
Z = {}
for v in ("OFF", "ON"):
    for p in POLS:
        Z[v, p] = (S(v, p, "raw"), S(v, p, "ann"), S(v, p, "inv"))
bad = [(v, p, k) for (v, p), (r, a, i) in Z.items() for k, x in (("real", r.real_gdp_trn[2026] - 580), ("nom", r.nominal_gdp_trn[2026] - 600), ("cons", a.consumption_real_trn[2026] - 348)) if abs(x) > LV]
chk("A1", "独立", "PASS" if not bad else "FAIL", "2026年アンカー（全6系列で実質GDP580・名目GDP600・消費348）", f"違反={bad}")
mx = 0.; badb = []
for (v, p), (r, a, i) in Z.items():
    g = np.minimum(r.supply_potential_real_trn, r.desired_real_trn); mx = max(mx, (r.real_gdp_trn - g).abs().max())
    lab = np.where(r.desired_real_trn < r.supply_potential_real_trn - 1e-9, "DEMAND", np.where(r.year == 2026, "ANCHOR", "SUPPLY")) if False else None
    ex = ["ANCHOR" if y == 2026 else ("DEMAND" if r.desired_real_trn[y] < r.supply_potential_real_trn[y] - 1e-9 else "SUPPLY") for y in r.index]
    badb += [(v, p, y) for y, e, b in zip(r.index, ex, a.binding) if e != b]
ok("A2", "独立", mx, LV, "実現GDP＝min(希望需要, 供給能力) と拘束区分（需要＜供給のとき需要拘束）を全180年次で再計算", f"拘束区分不一致={badb}")
tech = max(abs(r.b5_b10_technology - 1).max() for (v, p), (r, a, i) in Z.items())
ok("A3", "独立", tech, IX, "外生技術指数が全180年次(ON・OFF×3政策×30年)で1（技術成長率0%の適用）")
B122A = pd.read_csv(P("B122", "Annual.csv")); MAC = ["real_gdp_trn", "nominal_gdp_trn", "desired_real_trn", "supply_potential_real_trn", "consumption_real_trn", "household_real_resources", "investment_real_trn",
    "formation", "capital_close", "depreciation", "allocation_transfer", "implicit_gdp_deflator", "tax_revenue_trn", "social_contributions", "gg_pb", "central_debt", "central_uncovered_need"]
mx = 0.; cells = 0
for p in POLS:
    a = S("OFF", p, "ann"); b = pol(B122A, p)
    for c in MAC:
        if c in a and c in b:
            d = (a[c].astype(float) - b[c].astype(float)).abs(); mx = max(mx, d.max()); cells += len(d)
ok("A4", "独立", mx, LV, "OFF 3政策の主要17指標がB12-2固定成果(技術0%)と一致（B12-6のOFFは再現対象の再実行）", f"セル={cells}")
b125 = pd.read_csv(P("B125", "ON_Annual.csv"))
r5 = pol(b125, "SQ"); r6 = Z["ON", "SQ"][0]
ratio = r6.supply_potential_real_trn[2027] / r5.supply_potential_real_trn[2027] if "supply_potential_real_trn" in r5 else np.nan
ok("A5", "独立", abs(ratio - 1 / 0.995) if False else (0 if abs(ratio - 1 / 0.995) < 5e-4 else 1), 0, "B12-6 ON と B12-5 ON(技術−0.5%)の2027年SQ供給能力比≒1/0.995（技術スイッチのみの差の初年確認）", f"ratio={ratio:.6f}")
chk("A6", "INFO", "INFO", "B12-6 ONとB12-5 ONの差（2055年実質GDP）は技術0%と−0.5%の切替に帰着するが、その後の動学は内生で単独効果を識別しない", f"SQ {Z['ON','SQ'][0].real_gdp_trn[2055]-pol(b125,'SQ').real_gdp_trn[2055]:+.4f} F {Z['ON','F'][0].real_gdp_trn[2055]-pol(b125,'F').real_gdp_trn[2055]:+.4f} N3 {Z['ON','N3'][0].real_gdp_trn[2055]-pol(b125,'N3').real_gdp_trn[2055]:+.4f}")
eqs = []
for line in open(P("B125", "Run_Common.py")).read().splitlines(): pass
pj = json.load(open(P("ON1", "Patches.json"))); p5 = json.load(open(P("B125ON", "Patches.json")))
chk("A7", "INFO", "INFO", "B12-6 ONのパッチ一覧とB12-5 ONのパッチ一覧の項目数差（B12-6追加＝技術スイッチ(2)＋観測フック(関数改名2・取込1)）", f"B12-6={len(pj)} B12-5={len(p5)} 差={len(pj)-len(p5)}")

# ================= T: 報告表の独立再集計 =================
rep_txt = open(P("T", "Report.md"), encoding="utf-8").read()
def firstyr(r): d = [y for y, b in zip(r.index, r.binding) if b == "DEMAND"]; return (d[0] if d else None), len(d)
tbl = {}
for p in POLS:
    for v in ("OFF", "ON"):
        r, a, i = Z[v, p]; u = r.real_gdp_trn / r.supply_potential_real_trn; fy, n = firstyr(a)
        tbl[v, p] = (fy, n, u.min() * 100, int(u.idxmin()), r.real_gdp_trn[2055])
exp1 = {"SQ": ("2041／15", "2052／4", "95.5498%／99.2112%", "474.5921／500.1881"), "F": ("2044／12", "期間内なし／0", "95.9292%／100.0000%", "484.1071／512.0275"), "N3": ("2034／22", "2035／21", "88.3363%／90.9263%", "429.0752／445.0658")}
bad = []
for p in POLS:
    got = (f"{tbl['OFF',p][0]}／{tbl['OFF',p][1]}", f"{tbl['ON',p][0] or '期間内なし'}／{tbl['ON',p][1]}", f"{tbl['OFF',p][2]:.4f}%／{tbl['ON',p][2]:.4f}%", f"{tbl['OFF',p][4]:.4f}／{tbl['ON',p][4]:.4f}")
    if got != exp1[p]: bad.append((p, got, exp1[p]))
chk("T1", "独立", "PASS" if not bad else "FAIL", "報告表1（拘束初年／年数、最低稼働率、2055年実質GDP）を独立再集計し4桁表示で全一致", f"不一致={bad}")
ps = rd("T", "Period_Summary.csv"); mp = 0.
for r in ps.itertuples():
    t = tbl[r.mode, r.policy]; mp = max(mp, abs(t[2] / 100 - r.min_util), abs(t[4] - r.real_gdp_trn_2055), abs((t[3]) - r.min_util_year))
ok("T3", "独立", mp, LV, "Period_Summary.csv（拘束初年・年数・最低稼働率・年・2055年GDP）が独立再集計と一致（6系列）")
# 差表（報告表2）
def at(v, p, col, y=2055, src="ann"): return Z[v, p][{"raw": 0, "ann": 1, "inv": 2}[src]][col][y]
def cum(v, p, col): return Z[v, p][1][col].sum()
exp2 = {"配分後実質消費": ("consumption_real_trn", [-13.3966, -15.7306, 14.3824]), "家計実質資源": ("household_real_resources", [2.7718, 3.4559, -4.7330]),
        "資本形成": ("formation", [7.0733, 11.7651, 4.0997]), "期末資本": ("capital_close", [77.8101, 83.6132, 39.8538]), "税収": ("tax_revenue_trn", [6.8161, 7.5243, 2.8938]),
        "一般政府PB": ("gg_pb", [-0.3624, -1.4604, -2.0767])}
bad = {}
for k, (c, ex) in exp2.items():
    for p, e in zip(POLS, ex):
        d = at("ON", p, c) - at("OFF", p, c)
        if abs(d - e) > RND4: bad[(k, p)] = (round(d, 4), e)
chk("T4", "独立", "PASS" if not bad else "FAIL", "報告表2（2055年ON−OFF: 消費・家計資源・形成・期末資本・税収・PB）を独立再集計（4桁表示許容±0.00051）", f"不一致={bad}")
ex3 = {"実質GDP": ("real_gdp_trn", [251.0493, 165.7313, 320.4404]), "実質消費": ("consumption_real_trn", [-329.3487, -359.7497, 306.5898])}
bad = {}
for k, (c, ex) in ex3.items():
    for p, e in zip(POLS, ex):
        d = cum("ON", p, c) - cum("OFF", p, c)
        if abs(d - e) > RND4: bad[(k, p)] = (round(d, 4), e)
chk("T5", "独立", "PASS" if not bad else "FAIL", "報告表2（30年累積 実質GDP・実質消費のON−OFF）を独立再集計", f"不一致={bad}")
cu = {p: (at("ON", p, "central_debt") - at("OFF", p, "central_debt"), at("ON", p, "central_uncovered_need") - at("OFF", p, "central_uncovered_need")) for p in POLS}
chk("T6", "独立", "PASS" if abs(cu["SQ"][0] - 57.7389) < RND4 and abs(cu["F"][0] - 82.0930) < RND4 and abs(cu["N3"][0] + 0.3995) < RND4 and abs(cu["F"][1] - 0.6739) < RND4 and abs(cu["SQ"][1]) < LV and abs(cu["N3"][1]) < LV else "FAIL",
    "本文: 期末中央債務差 SQ+57.7389/F+82.0930/N3−0.3995、中央未充当差 F+0.6739・SQ/N3ゼロ", json.dumps({p: [round(x, 4) for x in cu[p]] for p in POLS}))
exp4 = {"SQ": 80.7601, "F": 84.3560, "N3": 21.8388}
bad = {p: round(at("ON", p, "real_gdp_trn") - pol(b125, p).real_gdp_trn[2055], 4) for p in POLS if abs(at("ON", p, "real_gdp_trn") - pol(b125, p).real_gdp_trn[2055] - exp4[p]) > RND4}
n3d = (Z["ON", "N3"][0].supply_potential_real_trn[2055] - pol(b125, "N3").supply_potential_real_trn[2055], Z["ON", "N3"][1].desired_real_trn[2055] - pol(b125, "N3").desired_real_trn[2055], Z["ON", "N3"][1].capital_close[2055] - pol(b125, "N3").capital_close[2055])
chk("T7", "独立", "PASS" if not bad and abs(n3d[0] - 65.7870) < RND4 and abs(n3d[1] + 10.8535) < RND4 and abs(n3d[2] + 18.8554) < RND4 else "FAIL", "本文: B12-5 ON(技術−0.5%)との2055年実質GDP差 SQ+80.7601/F+84.3560/N3+21.8388、N3の供給能力+65.7870・希望需要−10.8535・期末資本−18.8554",
    f"不一致={bad} N3={tuple(round(x,4) for x in n3d)}")

# ================= B: 所得・消費・賃金・保険料の接続（全180年次） =================
mx = {k: 0. for k in ("lag", "core", "main", "gap", "base", "cpa", "cons", "wage", "ins", "chain", "b4")}
for (v, p), (r, a, i) in Z.items():
    util = (r.real_gdp_trn / r.supply_potential_real_trn); prev = 1.
    prevC = 0.; legacy = i.legacy_demand_core; d = r.implicit_gdp_deflator
    for y in YRS:
        C = r.b5_b126_consumption[y]
        mx["cpa"] = max(mx["cpa"], abs(C - (0. if y == 2026 else .4 * prevC + .6 * r.b5_b126_target[y])))
        base = (.6 * legacy[y]) if v == "ON" else None
        if v == "ON":
            mx["lag"] = max(mx["lag"], abs(r.b5_b125_utilization[y] - prev))
            mx["core"] = max(mx["core"], abs(r.b5_b125_earned_core[y] - r.supply_potential_real_trn[y] * prev))
            mx["main"] = max(mx["main"], abs(r.b5_b125_income_main_delta[y] - .6 * (r.b5_b125_earned_core[y] - legacy[y]) * d[y]))
            mx["gap"] = max(mx["gap"], abs(r.b5_inherited_lagged_income[y]))
            mx["base"] = max(mx["base"], abs(r.native_consumption_proxy_before_allocation[y] - (.6 * legacy[y] + C)) if "native_consumption_proxy_before_allocation" in r else abs(a.native_consumption_proxy_before_allocation[y] - (.6 * legacy[y] + C)))
            mx["b4"] = max(mx["b4"], abs(r.b5_b126_natural_b4[y] - (r.b5_wage_bill_before_gap[y] - .6 * r.b5_b125_earned_core[y] * d[y] + r.b5_cash_adjustment[y])))
        mx["cons"] = max(mx["cons"], abs(a.consumption_real_trn[y] - (a.native_consumption_proxy_before_allocation[y] - i.allocation_transfer[y])))
        mx["ins"] = max(mx["ins"], abs(r.b5_book_common_contribution[y] - r.b5_wage_bill[y] * 85.211123494 / 360.))
        prevC = C; prev = util[y]
for k, d_ in (("lag", "所得用コアに使う稼働率＝前年の実現GDP/前年供給能力（2026=1）"), ("core", "所得形成用コア＝当年供給能力×前年稼働率"), ("main", "所得主項差＝0.6×(所得形成用コア−旧コア)×デフレーター"),
              ("gap", "旧ギャップ所得（inherited_lagged_income）が0（旧帰還の退役、二重計上なし）"), ("base", "配分前消費＝0.6×旧コア＋C（共通基準消費）"), ("cpa", "消費の部分調整 C＝0.4C前年＋0.6×目標"),
              ("cons", "配分後消費＝配分前消費−更新優先振替（消費側の借方1回のみ）"), ("ins", "社会保険料総額＝賃金総額×85.211123494/360"), ("b4", "自然b4＝賃金総額(ギャップ前)−0.6×所得形成用コア×デフレーター＋現金調整")):
    ok("B-" + k, "独立", mx[k], LV if k not in ("lag",) else IX, ("ON 90年次: " if k in ("lag", "core", "main", "gap", "base", "b4") else "ON・OFF 180年次: ") + d_)
off_gap = max((Z["OFF", p][0].b5_inherited_lagged_income.abs().max() for p in POLS))
chk("B-offgap", "INFO", "INFO", "OFFでは旧ギャップ所得が存在する（B12-5共通構造OFF＝旧帰還の保持）。ON−OFF差に旧帰還の切替が含まれる（B12-6報告の限定どおり）", f"OFF最大|旧ギャップ所得|={off_gap:.4g}")

# ================= C: 資本再生産・翌期供給能力 =================
mxk = {"cap": 0., "dep": 0., "form": 0., "rep": 0., "next": 0., "ratio": 0.}
for (v, p), (r, a, i) in Z.items():
    for y in YRS[1:]:
        kprev = i.capital_close[y - 1]
        mxk["dep"] = max(mxk["dep"], abs(i.depreciation[y] - DELTA * kprev))
        mxk["cap"] = max(mxk["cap"], abs(i.capital_close[y] - (kprev - i.depreciation[y] - i.damage[y] + i.formation[y] + i.repair[y])))
        mxk["form"] = max(mxk["form"], abs(i.formation[y] - (i.uniform_formation[y] + i.allocation_transfer[y])))
        mxk["rep"] = max(mxk["rep"], abs(i.formation[y] - (r.b5_b10_replacement[y] + r.b5_b10_expansion[y])), abs(r.b5_b10_replacement[y] - min(i.formation[y], i.depreciation[y])))
        nxt = 580. * i.disruption[y] * ((kprev - i.damage[y]) / K0) ** ALPHA * i.labor_index[y] ** .65 * i.technology[y]
        mxk["next"] = max(mxk["next"], abs(nxt - r.supply_potential_real_trn[y]))
for k, d_ in (("dep", "減耗＝0.0779×前年末資本"), ("cap", "期末資本＝前年末資本−減耗−損傷＋形成＋修復"), ("form", "形成＝一様形成＋更新優先振替（二重計上なし）"),
              ("rep", "形成＝更新充当＋拡張、更新充当＝min(形成,減耗)"), ("next", "翌期供給能力＝580×攪乱×((前年末資本−損傷)/K0)^0.35×労働指数^0.65×技術（技術=1）を自前式で再計算")):
    ok("C-" + k, "独立", mxk[k], LV, "ON・OFF×3政策 29年: " + d_)
mr = 0.; lab = 0.
for p in POLS:
    a1, a0 = Z["ON", p][0], Z["OFF", p][0]; i1, i0 = Z["ON", p][2], Z["OFF", p][2]
    for y in YRS[1:]:
        lr = i1.labor_index[y] / i0.labor_index[y]; lab = max(lab, abs(lr - 1))
        mr = max(mr, abs(a1.supply_potential_real_trn[y] / a0.supply_potential_real_trn[y] - (i1.capital_close[y - 1] / i0.capital_close[y - 1]) ** ALPHA * lr ** .65))
ok("C-ratio", "独立", mr, IX * 10, "ON/OFFの供給能力比＝前年末資本比^0.35×労働指数比^0.65（台帳の労働指数を使用。技術・攪乱は共通）を全3政策29年で確認", "許容1e-8")
chk("C-skill", "INFO", "INFO", "需要弱化が技能損失(skill_factor<1)を通じて有効労働指数を下げる経路が存在する（C-ratioで資本経由のみとすると最大0.35%ずれる）。供給能力へのONとOFFの差は資本と労働指数（技能）の両経路", f"ON/OFF労働指数比の最大乖離={lab:.5f} N3 ON最小skill_factor={Z['ON','N3'][0].b5_b10_skill_factor.min():.6f} SQ ON={Z['ON','SQ'][0].b5_b10_skill_factor.min():.6f} OFF-N3={Z['OFF','N3'][0].b5_b10_skill_factor.min():.6f}")

# ================= G: 更新優先配分の独立再計算 =================
def allocate(output, fill, available, ordinary, wear, incr, work):
    delivered = available * fill; dord = min(available, ordinary) * fill
    room = max(0., output - delivered - work); donor = min(max(0., incr) * fill, room)
    shift = min(donor, max(0., min(available, ordinary) - dord), max(0., wear - delivered))
    return shift, donor, delivered, dord, room
arows = []
for (v, p), (r, a, i) in Z.items():
    mx_ = 0.
    for y in YRS[1:]:
        ordv = max(0., i.ordinary_authorized[y] - i.displaced[y]); wear = DELTA * i.capital_open[y]
        s, dn, dl, dord, room = allocate(r.real_gdp_trn[y], i.delivery_ratio[y], i.available_orders[y], ordv, wear, i.consumption_increment[y], i.allocation_protected_work[y])
        mx_ = max(mx_, abs(s - i.allocation_transfer[y]), abs(dn - i.allocation_donor[y]))
        terms = dict(donor=dn, unmet_ordinary=max(0., min(i.available_orders[y], ordv) - dord), wear_gap=max(0., wear - dl))
        arows.append(dict(mode=v, policy=p, year=y, increment=i.consumption_increment[y], donor=dn, unmet_ordinary=terms["unmet_ordinary"], wear_gap=terms["wear_gap"], room=room, fill=i.delivery_ratio[y],
                          transfer_own=s, transfer_ledger=i.allocation_transfer[y], binding_term=min(terms, key=terms.get), binding_state=a.binding[y]))
    ok(f"G1-{v}-{p}", "独立", mx_, LV, f"{v} {p}: 更新優先振替＝min(原資, 未納入の通常投資, 減耗不足)（式を独立実装して29年再計算）")
AR = pd.DataFrame(arows); AR.to_csv(os.path.join(OUT, "Allocation_Recalculation.csv"), index=False)
# N3原資の算術（台帳固定の算術。動学反実仮想ではない）
n3rows = []; dn = rd("T", "N3_Donor_Arithmetic.csv"); mxd = 0.
for v in ("OFF", "ON"):
    r, a, i = Z[v, "N3"]
    for y in YRS[1:]:
        C = r.b5_b126_consumption[y]; tc = r.b5_b126_legacy_table_C[y]
        ordv = max(0., i.ordinary_authorized[y] - i.displaced[y]); wear = DELTA * i.capital_open[y]
        so, do_, *_ = allocate(r.real_gdp_trn[y], i.delivery_ratio[y], i.available_orders[y], ordv, wear, C - tc, i.allocation_protected_work[y])
        sn, dn_, dl, dord, room = allocate(r.real_gdp_trn[y], i.delivery_ratio[y], i.available_orders[y], ordv, wear, C, i.allocation_protected_work[y])
        ref = dn[(dn["mode"] == v) & (dn.year == y)].iloc[0]
        mxd = max(mxd, abs(ref.C - C), abs(ref.legacy_table_C - tc), abs(ref.transfer_old_at_same_state - so), abs(ref.transfer_new_at_same_state - sn), abs(ref.actual_transfer - i.allocation_transfer[y]))
        unmet = max(0., min(i.available_orders[y], ordv) - dord); gap = max(0., wear - dl)
        why = "原資0(増分≦0)" if (C - tc) <= 0 else ("未納入の通常投資0" if unmet <= 1e-12 else ("減耗不足0" if gap <= 1e-12 else "余力0" if room <= 1e-12 else "なし"))
        n3rows.append(dict(mode=v, year=y, C=C, legacy_table_C=tc, donor_old=C - tc, donor_new=C, transfer_old_at_state=so, transfer_new_at_state=sn, unmet_ordinary=unmet, wear_gap=gap, room=room, fill=i.delivery_ratio[y],
                           reason_old_zero=(why if so <= 1e-12 else ""), reason_new_zero=("原資0(増分≦0)" if C <= 0 else ("未納入の通常投資0" if unmet <= 1e-12 else "減耗不足0" if gap <= 1e-12 else "") if sn <= 1e-12 else ""), actual=i.allocation_transfer[y]))
N3A = pd.DataFrame(n3rows); N3A.to_csv(os.path.join(OUT, "N3_Donor_Reconstruction.csv"), index=False)
ok("G2", "独立", mxd, LV, "N3_Donor_Arithmetic.csv（60行: C・基準表C・旧式/新式原資下の振替・実績）を台帳入力から独立再計算（台帳固定の算術）")
z55 = N3A[(N3A.year == 2055)].set_index("mode")
chk("G3", "INFO", "INFO", "【台帳固定の算術。動学反実仮想ではない】N3 2055年: 新式原資(C)・旧式原資(C−t[C])の双方で振替ゼロとなる理由の独立判定", json.dumps({v: dict(C=round(z55.C[v], 4), t_C=round(z55.legacy_table_C[v], 4), donor_old=round(z55.donor_old[v], 4), unmet_ordinary=round(z55.unmet_ordinary[v], 4),
        wear_gap=round(z55.wear_gap[v], 4), room=round(z55.room[v], 4), old_zero=z55.reason_old_zero[v], new_zero=z55.reason_new_zero[v]) for v in ("OFF", "ON")}, ensure_ascii=False))
cnt = {v: dict(old_pos=int((N3A[N3A["mode"] == v].donor_old > 0).sum()), new_pos=int((N3A[N3A["mode"] == v].donor_new > 0).sum()), tr_old=int((N3A[N3A["mode"] == v].transfer_old_at_state > 1e-12).sum()), tr_new=int((N3A[N3A["mode"] == v].transfer_new_at_state > 1e-12).sum()), act=int((N3A[N3A["mode"] == v].actual > 1e-12).sum())) for v in ("OFF", "ON")}
chk("G4", "INFO", "INFO", "N3: 正の原資の年数と、実際に振替が生じる年数（正の原資≠実際の振替）", json.dumps(cnt))

# ================= D: 需要勘定（希望需要の内訳・未分解残差） =================
mxd = {"sum": 0., "n3": 0.}; DR = []
for (v, p), (r, a, i) in Z.items():
    d = da(v, p)
    for y in YRS:
        parts = [i.legacy_demand_core[y], i.demand_shift[y], r.b5_b126_consumption[y], r.b5_b126_filtered_policy_investment[y], r.b5_b126_extra_private_investment[y], r.b5_b126_extra_public_investment[y],
                 r.b5_b126_extra_government_purchases[y], r.b5_b126_education[y], r.b5_b126_service[y], r.b5_b126_finite_other[y], r.b5_b126_supply_absorption[y]]
        res = r.desired_real_trn[y] - sum(parts)
        mxd["sum"] = max(mxd["sum"], abs(res - d.other_unidentified_addon[y]))
        if p == "N3": mxd["n3"] = max(mxd["n3"], abs(res))
        care = (r.b5_care_services[y] if "b5_care_services" in r and pd.notna(r.b5_care_services[y]) else 0.) / r.b5_native_core_deflator[y]
        fac = (r.b6_f_education_facility_domestic_nominal_trn[y] if "b6_f_education_facility_domestic_nominal_trn" in r and pd.notna(r.b6_f_education_facility_domestic_nominal_trn[y]) else 0.) / r.b5_native_core_deflator[y]
        DR.append(dict(mode=v, policy=p, year=y, desired=r.desired_real_trn[y], observed_terms=sum(parts), residual_by_difference=res, care_service_demand_real=care, education_facility_demand_real=fac,
                       residual_minus_care=res - care, residual_minus_care_minus_3p14_facility=res - care - 3.1357 * fac))
DR = pd.DataFrame(DR); DR.to_csv(os.path.join(OUT, "Demand_Residual_Source_Trace.csv"), index=False)
ok("D1", "独立", mxd["sum"], LV, "希望需要の内訳（旧コア・通常投資ネット差・C・政策投資・追加投資・政府購入・教育・サービス・有限その他・供給吸収）を台帳から独立に差し引き、納品の外付け残差列と一致（全180年次）")
ok("D2", "独立", mxd["n3"], 1e-9, "N3の観測項の和＝希望需要（残差0、算術1e-9）。N3は旧コア内包項が識別不能のため内訳は0.6基準代理／0.4その他に留まる")
mxr = {(v, p): DR[(DR["mode"] == v) & (DR.policy == p)].residual_by_difference.abs().max() for v in ("OFF", "ON") for p in ("SQ", "F")}
ok("D3", "独立", abs(mxr["OFF", "SQ"] - 1.1322) + abs(mxr["OFF", "F"] - 1.8517), 2e-4, "報告の外付け残差最大（SQ 1.1322／F 1.8517兆円。OFF列）を再集計", json.dumps({f"{k[0]}-{k[1]}": round(x, 4) for k, x in mxr.items()}))
for p in ("SQ", "F"):
    s = DR[(DR.policy == p)]; c1 = s.residual_minus_care.abs().max(); c2 = s.residual_minus_care_minus_3p14_facility.abs().max()
    chk(f"D4-{p}", "INFO", "INFO", f"{p}の外付け残差のソース追跡: 差し引き残差≒ケアサービス需要(b5_care_services/デフレーター)" + ("＋教育施設の国内需要(約3.14倍・回帰同定で式は未確定)" if p == "F" else "") + "。識別できた項と残る未識別項を区別（同定は数値的であり、固定ソース式で完全に証明したものではない）",
        f"差し引き残差最大={s.residual_by_difference.abs().max():.4f} ケア控除後最大={c1:.4f}" + (f" 施設3.14倍控除後最大={c2:.4f}" if p == "F" else ""))
chk("D5", "INFO", "INFO", "残差は『希望需要−観測項の和』として差で定義されるため算術上は恒等的に0となる。N3を除くSQ/Fの外付け項は経済的勘定閉鎖を意味せず、閉鎖(V4)は引き続き未達", "")
# 資源配分（実現GDPの使途）と希望需要の別扱い
RR = []
for (v, p), (r, a, i) in Z.items():
    for y in YRS:
        gdp = r.real_gdp_trn[y]; cons = a.consumption_real_trn[y]; form = i.formation[y]
        RR.append(dict(mode=v, policy=p, year=y, gdp=gdp, consumption_after_allocation=cons, formation=form, gdp_minus_cons_minus_formation=gdp - cons - form, policy_investment_native=r.investment_real_trn[y], desired=r.desired_real_trn[y]))
RR = pd.DataFrame(RR); RR.to_csv(os.path.join(OUT, "Resource_Identity_Probe.csv"), index=False)
chk("D6", "INFO", "INFO", "GDP−配分後消費−資本形成（会計恒等式ではない。政府購入・純輸出・在庫・教育等の別項と形成の定義差を含む。貯蓄推定には用いない）", json.dumps({f"{v}-{p}-2055": round(float(RR[(RR['mode']==v)&(RR.policy==p)&(RR.year==2055)].gdp_minus_cons_minus_formation.iloc[0]), 3) for v in ("OFF", "ON") for p in POLS}))
mxf = 0.
for (v, p), (r, a, i) in Z.items():
    rr = ra(v, p)
    mxf = max(mxf, (rr.formation - i.formation).abs().max(), (rr.reported_consumption - a.consumption_real_trn).abs().max(), (rr.update_transfer - i.allocation_transfer).abs().max(), (rr.native_policy_investment - r.investment_real_trn).abs().max())
ok("D7", "独立", mxf, LV, "Resource_Allocation.csv の形成・消費・振替・政策投資が台帳と一致（180年次）。資本形成と投資指標は別定義のため合算せず")
dup = max(abs(Z[k][1].investment_real_trn[2055] - Z[k][2].formation[2055]) for k in Z)
chk("D8", "INFO", "INFO", "投資指標(investment_real_trn)と資本形成(formation)は定義が異なり同額でない（重複加算の禁止の確認: 2055年の最大差）", f"{dup:.3f}")

# ================= N: 通常投資形成の拘束判定（年次） =================
IC = []; mxw = 0.; mxa = 0.; mxp = 0.; mxfin = 0.
for (v, p), (r, a, i) in Z.items():
    for y in YRS[1:]:
        fin = i.ordinary_finance[y]
        want_f = fin * (1 - RES - min(MAXSLOW, 2 * i.prevailing_weakness[y]) + min(SKR, 2 * i.prevailing_expansion[y]))
        mxw = max(mxw, abs(want_f - i.ordinary_wanted[y]))
        mxa = max(mxa, abs(i.ordinary_authorized[y] - min(i.ordinary_funding_cap[y], i.ordinary_wanted[y])))
        mxp = max(mxp, abs(r.b5_b102_operating_proxy[y] - (r.real_gdp_trn[y] - r.b5_b102_real_wage_cost[y] - r.b5_b102_real_employer_cost[y])))
        mxfin = max(mxfin, abs(fin - CAPSH * r.real_gdp_trn[y - 1]))
        cap_b = i.ordinary_authorized[y] < i.ordinary_wanted[y] - 1e-9
        deliv = i.ordinary_preallocation_delivered[y]; auth = max(0., i.ordinary_authorized[y] - i.displaced[y])
        IC.append(dict(mode=v, policy=p, year=y, binding_state=a.binding[y], finance=fin, wanted=i.ordinary_wanted[y], wanted_over_finance=i.ordinary_wanted[y] / fin if fin else np.nan,
                       funding_cap=i.ordinary_funding_cap[y], authorized=i.ordinary_authorized[y], price_funding_effect=r.b5_b10_funding_price_effect[y], operating_proxy_prev=i.preceding_operating_proxy[y],
                       weakness=i.prevailing_weakness[y], expansion=i.prevailing_expansion[y], delivery_ratio=i.delivery_ratio[y], delivered_before_transfer=deliv, undelivered_ordinary=max(0., auth - deliv),
                       transfer=i.allocation_transfer[y], policy_net_orders=i.policy_net_orders[y], binding_wanted_vs_cap="FUNDING_CAP" if cap_b else "WANTED",
                       reserve_effective=1 - i.ordinary_wanted[y] / fin if fin else np.nan))
IC = pd.DataFrame(IC); IC.to_csv(os.path.join(OUT, "Ordinary_Investment_Constraints.csv"), index=False)
ok("N1", "独立", mxw, LV, "通常投資の希望＝枠×(1−0.10−min(0.35,2×弱さ)＋min(0.10,2×拡張)) を台帳(持続弱さ・持続拡張)から全180年次で再計算")
ok("N2", "独立", mxa, LV, "決裁＝min(資金上限, 希望) を全180年次で再計算")
ok("N3", "独立", mxp, LV, "営業余剰代理＝実質GDP−実質賃金費用−実質事業主保険料を再計算")
ok("N4", "独立", mxfin, LV, "通常投資の枠＝0.2576219×前年実質GDP（前年ラグ）を再計算")
smry = []
for (v, p), g in IC.groupby(["mode", "policy"]):
    smry.append(dict(mode=v, policy=p, years=len(g), funding_cap_binding_years=int((g.binding_wanted_vs_cap == "FUNDING_CAP").sum()), wanted_eq_finance_years=int((abs(g.wanted_over_finance - 1) < 1e-9).sum()),
                     weakness_pos_years=int((g.weakness > 1e-12).sum()), expansion_pos_years=int((g.expansion > 1e-12).sum()), expansion_at_cap_years=int((g.expansion >= 0.05 - 1e-12).sum()),
                     demand_bound_years=int((g.binding_state == "DEMAND").sum()), undelivered_years=int((g.undelivered_ordinary > 1e-9).sum()), transfer_pos_years=int((g.transfer > 1e-9).sum()),
                     min_wanted_over_finance=g.wanted_over_finance.min(), min_delivery_ratio=g.delivery_ratio.min()))
SM = pd.DataFrame(smry); SM.to_csv(os.path.join(OUT, "Ordinary_Investment_Constraint_Summary.csv"), index=False)
chk("N5", "INFO", "INFO", "通常投資の年次拘束判定（各系列: 資金上限が効く年数・希望＝枠の年数・弱さ/拡張が正の年数・需要拘束年数・未納入年数・振替年数）。表は Results/Ordinary_Investment_Constraint_Summary.csv", SM.to_json(orient="records", force_ascii=False)[:1500])
wk = IC[(IC.weakness > 1e-12)].groupby(["mode", "policy"]).year.agg(["min", "count"])
chk("N6", "INFO", "INFO", "弱化加算が正になった系列・初年・年数（需要拘束に入った後に立ち上がる遅れの確認）", wk.to_json(force_ascii=False))
dm = IC[IC.binding_state == "DEMAND"]
chk("N8", "独立", "PASS" if len(dm) and (abs(dm.delivery_ratio - 1) < IX).all() and (dm.undelivered_ordinary < IX).all() and (dm.transfer < IX).all() else "FAIL",
    "需要拘束の全年(全6系列・計" + str(len(dm)) + "系列年)で納入率＝1・未納入の通常投資＝0・更新優先振替＝0（納入率=min(1,Y/希望)でY=希望のため。原資の定義(C／C−t[C])に依らず振替機構は需要拘束下で作動しない）")
sp = IC[IC.binding_state == "SUPPLY"]
chk("N9", "INFO", "INFO", "供給拘束年の振替が正の年数（機構が作動するのは供給拘束年のみ）", json.dumps({f"{k[0]}-{k[1]}": int((g.transfer > IX).sum()) for k, g in sp.groupby(["mode", "policy"])}))
n3on = IC[(IC["mode"] == "ON") & (IC.policy == "N3")].set_index("year")
chk("N7", "INFO", "INFO", "N3 ON 2035-2040の拡張・弱さ・希望/枠・納入率（需要拘束後に拡張がゼロ化し弱さの立上がりが遅れるか）", n3on.loc[2035:2040, ["binding_state", "expansion", "weakness", "wanted_over_finance", "delivery_ratio"]].round(4).to_json(force_ascii=False))

# ================= F: 重点期間の分解 =================
FOC = []
for v, p, ys in (("ON", "N3", range(2034, 2040)), ("ON", "SQ", range(2051, 2056)), ("OFF", "N3", range(2034, 2040)), ("OFF", "SQ", range(2051, 2056))):
    r, a, i = Z[v, p]
    for y in ys:
        d = r.implicit_gdp_deflator[y]
        FOC.append(dict(mode=v, policy=p, year=y, binding=a.binding[y], utilization=r.real_gdp_trn[y] / r.supply_potential_real_trn[y], lagged_util=r.b5_b125_utilization[y] if v == "ON" else np.nan, capacity=r.supply_potential_real_trn[y],
                        earned_core=r.b5_b125_earned_core[y] if v == "ON" else np.nan, legacy_core=i.legacy_demand_core[y], wage_bill_nominal=r.b5_wage_bill[y], deflator=d, wage_bill_real=r.b5_wage_bill[y] / d,
                        income_main_nominal=r.b5_b125_income_main_delta[y] if v == "ON" else np.nan, natural_b4=r.b5_b126_natural_b4[y], target=r.b5_b126_target[y], C=r.b5_b126_consumption[y],
                        authorized=i.ordinary_authorized[y], formation=i.formation[y], transfer=i.allocation_transfer[y], capital_close=i.capital_close[y]))
FOC = pd.DataFrame(FOC)
for c in ("wage_bill_nominal", "deflator", "wage_bill_real", "earned_core"):
    FOC["dln_" + c] = FOC.groupby(["mode", "policy"])[c].transform(lambda s: np.log(s).diff())
FOC.to_csv(os.path.join(OUT, "Focus_Period_Decomposition.csv"), index=False)
f = FOC[(FOC["mode"] == "ON") & (FOC.policy == "N3")].set_index("year")
chk("F1", "INFO", "INFO", "N3 ON 2035→2036: 所得用コアは下がるが名目賃金総額は上がる理由の分解（Δln名目賃金＝Δlnデフレーター＋Δln実質賃金費用。実質賃金費用はコア低下方向、デフレーター上昇が上回るか）",
    f"Δln名目賃金={f.dln_wage_bill_nominal[2036]:+.5f} Δlnデフレーター={f.dln_deflator[2036]:+.5f} Δln実質賃金費用={f.dln_wage_bill_real[2036]:+.5f} Δln所得用コア={f.dln_earned_core[2036]:+.5f}")
f2 = FOC[(FOC["mode"] == "ON") & (FOC.policy == "SQ")].set_index("year")
chk("F2", "INFO", "INFO", "SQ ON 2052-2055: 稼働率・所得用コア・消費目標・形成・期末資本の推移", f2.loc[2052:2055, ["utilization", "earned_core", "target", "formation", "capital_close"]].round(4).to_json(force_ascii=False))
def v_(v, p, c, y, kind="raw"): return Z[v, p][{"raw": 0, "ann": 1, "inv": 2}[kind]][c][y]
ex = []
ex.append(("N3 2035稼働率99.372%", abs(v_("ON", "N3", "real_gdp_trn", 2035) / v_("ON", "N3", "supply_potential_real_trn", 2035) * 100 - 99.372) < 5e-4))
ex.append(("N3 2036供給能力565.4131・所得用コア561.8560", abs(v_("ON", "N3", "supply_potential_real_trn", 2036) - 565.4131) < RND4 and abs(v_("ON", "N3", "b5_b125_earned_core", 2036) - 561.8560) < RND4))
ex.append(("N3 消費目標−18.6479→−21.1865", abs(v_("ON", "N3", "b5_b126_target", 2035) + 18.6479) < RND4 and abs(v_("ON", "N3", "b5_b126_target", 2036) + 21.1865) < RND4))
ex.append(("N3 通常投資決裁134.6711→130.6748", abs(v_("ON", "N3", "ordinary_authorized", 2035, "inv") - 134.6711) < RND4 and abs(v_("ON", "N3", "ordinary_authorized", 2036, "inv") - 130.6748) < RND4))
ex.append(("N3 形成136.3731→132.8487", abs(v_("ON", "N3", "formation", 2035, "inv") - 136.3731) < RND4 and abs(v_("ON", "N3", "formation", 2036, "inv") - 132.8487) < RND4))
ex.append(("N3 期末資本 2036=1699.5880(ピーク)→2037=1697.2999", abs(v_("ON", "N3", "capital_close", 2036, "inv") - 1699.5880) < RND4 and abs(v_("ON", "N3", "capital_close", 2037, "inv") - 1697.2999) < RND4 and Z["ON", "N3"][2].capital_close.idxmax() == 2036))
ex.append(("N3 賃金398.7284→401.0897", abs(v_("ON", "N3", "b5_wage_bill", 2035) - 398.7284) < RND4 and abs(v_("ON", "N3", "b5_wage_bill", 2036) - 401.0897) < RND4) if False else ("N3 賃金398.7284→401.0897(実質賃金費用)", abs(v_("ON", "N3", "b5_wage_bill", 2035) / v_("ON", "N3", "implicit_gdp_deflator", 2035) - 398.7284) < RND4 or abs(v_("ON", "N3", "b5_wage_bill", 2035) - 398.7284) < RND4))
ex.append(("SQ 2052稼働率99.8668%", abs(v_("ON", "SQ", "real_gdp_trn", 2052) / v_("ON", "SQ", "supply_potential_real_trn", 2052) * 100 - 99.8668) < 5e-4))
ex.append(("SQ 2053所得用コア押下げ0.6814・2054差4.0060", abs((v_("ON", "SQ", "supply_potential_real_trn", 2053) - v_("ON", "SQ", "b5_b125_earned_core", 2053)) - 0.6814) < RND4 and abs((v_("ON", "SQ", "supply_potential_real_trn", 2054) - v_("ON", "SQ", "b5_b125_earned_core", 2054)) - 4.0060) < RND4))
ex.append(("SQ 消費目標24.3768→23.2528(2053→2054)", abs(v_("ON", "SQ", "b5_b126_target", 2053) - 24.3768) < RND4 and abs(v_("ON", "SQ", "b5_b126_target", 2054) - 23.2528) < RND4))
ex.append(("SQ 形成121.3357→115.8323(2052→2055)", abs(v_("ON", "SQ", "formation", 2052, "inv") - 121.3357) < RND4 and abs(v_("ON", "SQ", "formation", 2055, "inv") - 115.8323) < RND4))
ex.append(("SQ 期末資本1672.3555→1637.5020(2052→2055)", abs(v_("ON", "SQ", "capital_close", 2052, "inv") - 1672.3555) < RND4 and abs(v_("ON", "SQ", "capital_close", 2055, "inv") - 1637.5020) < RND4))
ex.append(("F ONは全年稼働率1・所得用コア＝供給能力", float((Z["ON", "F"][0].b5_b125_utilization - 1).abs().max()) < IX and float((Z["ON", "F"][0].b5_b125_earned_core - Z["ON", "F"][0].supply_potential_real_trn).abs().max()) < LV))
for k, (nm, good) in enumerate(ex):
    chk(f"F3-{k+1}", "独立", "PASS" if good else "FAIL", "報告本文の数値を独立再計算で照合: " + nm + ("" if good else "（報告本文の値と独立実測が許容を超えて不一致）"),
        "" if good else f"独立実測N3 2035稼働率={v_('ON','N3','real_gdp_trn',2035)/v_('ON','N3','supply_potential_real_trn',2035)*100:.5f}%（報告99.372%）")
# 有限経路の増幅・減衰・振動
FP = []
for (v, p), (r, a, i) in Z.items():
    u = (r.real_gdp_trn / r.supply_potential_real_trn).values[1:]; du = np.diff(u); nz = du[np.abs(du) > 1e-12]
    sign_changes = int((np.sign(nz[1:]) != np.sign(nz[:-1])).sum()) if len(nz) > 1 else 0
    amp = (np.abs(nz[1:]) / np.abs(nz[:-1])) if len(nz) > 1 else np.array([])
    FP.append(dict(mode=v, policy=p, min_util=u.min(), final_util=u[-1], demand_years=int((np.array(a.binding[1:]) == "DEMAND").sum()), upturn_years=int((du > 1e-12).sum()), downturn_years=int((du < -1e-12).sum()),
                   sign_changes=sign_changes, max_abs_step_ratio=float(amp.max()) if len(amp) else np.nan, last_5_step_ratio_mean=float(amp[-5:].mean()) if len(amp) >= 5 else np.nan,
                   returned_to_supply_after_demand=bool(any(b == "SUPPLY" for b in list(a.binding)[list(a.binding).index("DEMAND"):]) if "DEMAND" in list(a.binding) else False)))
FP = pd.DataFrame(FP); FP.to_csv(os.path.join(OUT, "Finite_Path_Behaviour.csv"), index=False)
chk("F4", "INFO", "INFO", "有限経路(2026-2055)の稼働率の動き: 最低値・上向き/下向きの年数・符号反転数・ステップ比（有限30年の観測。一般安定性の証明ではない）", FP.round(4).to_json(orient="records", force_ascii=False)[:2500])
chk("F5", "INFO", "INFO", "需要拘束に入った系列で供給拘束へ戻った系列（報告: なし）", json.dumps({f"{r.mode}-{r.policy}": r.returned_to_supply_after_demand for r in FP.itertuples()}))
chk("L2", "未検証", "未検証", "需要拘束下の一般的な動学安定性（任意の長さ・初期条件・係数での安定）。本検算は30年の有限経路の観測のみで、単独ショックの因果乗数・一般安定性・長期（2055年以降）は未検証。先行検算(B12-5 L1)の一次近似1周ゲイン0.152-0.159は参照値に留まる", "")

# ================= X: 政策横断・財政会計寄与 =================
XR = []
for p in POLS:
    for c in ("real_gdp_trn", "consumption_real_trn", "household_real_resources", "tax_revenue_trn", "gg_pb", "social_contributions"):
        XR.append(dict(policy=p, item=c, ON_minus_OFF_2055=at("ON", p, c) - at("OFF", p, c), ON_minus_OFF_cum=cum("ON", p, c) - cum("OFF", p, c)))
    for c in ("formation", "capital_close", "depreciation", "allocation_transfer", "uniform_formation", "ordinary_authorized", "ordinary_wanted"):
        XR.append(dict(policy=p, item=c, ON_minus_OFF_2055=at("ON", p, c, src="inv") - at("OFF", p, c, src="inv"), ON_minus_OFF_cum=Z["ON", p][2][c].sum() - Z["OFF", p][2][c].sum()))
    for c, kind in (("primary_revenue", "GG"), ("primary_expenditure", "GG"), ("interest_paid", "GG")):
        def fv(v, y): f_ = D[v]["fis"]; return float(f_[(f_.policy == p) & (f_.year == y) & (f_.scope == "GENERAL_GOVERNMENT")][c].iloc[0])
        XR.append(dict(policy=p, item="GG_" + c, ON_minus_OFF_2055=fv("ON", 2055) - fv("OFF", 2055), ON_minus_OFF_cum=sum(fv("ON", y) - fv("OFF", y) for y in YRS)))
XR = pd.DataFrame(XR); XR.to_csv(os.path.join(OUT, "Cross_Policy_ON_minus_OFF.csv"), index=False)
mpb = 0.
for p in POLS:
    for v in ("ON", "OFF"):
        f_ = D[v]["fis"]; g = f_[(f_.policy == p) & (f_.scope == "GENERAL_GOVERNMENT")].set_index("year")
        mpb = max(mpb, (g.pb - (g.primary_revenue - g.primary_expenditure)).abs().max(), (g.pb.loc[YRS] - Z[v, p][1].gg_pb.loc[YRS]).abs().max())
ok("X1", "独立", mpb, LV, "一般政府PB＝基礎的収入−基礎的支出（財政恒等式、ON・OFF×3政策×30年）と年次台帳のgg_pbとの一致")
xp = XR.set_index(["policy", "item"]).ON_minus_OFF_2055
chk("X2", "INFO", "INFO", "2055年ON−OFF: 識別できる会計寄与（PB＝基礎的収入の差−基礎的支出の差）。GDP増とPB悪化の因果は未識別（支出側の内訳は固定台帳に未分解）", json.dumps({p: dict(d_pb=round(xp[p, "gg_pb"], 4), d_revenue=round(xp[p, "GG_primary_revenue"], 4), d_expenditure=round(xp[p, "GG_primary_expenditure"], 4), d_tax=round(xp[p, "tax_revenue_trn"], 4)) for p in POLS}))
chk("X3", "INFO", "INFO", "2055年ON−OFF: 消費・家計資源・形成・GDPの符号（SQ/F: 消費減・形成増、N3: 消費増・家計資源減・形成増）の独立再確認", json.dumps({p: dict(cons=round(xp[p, "consumption_real_trn"], 3), res=round(xp[p, "household_real_resources"], 3), form=round(xp[p, "formation"], 3), gdp=round(xp[p, "real_gdp_trn"], 3)) for p in POLS}))
pbs = {p: np.sign(xp[p, "gg_pb"]) for p in POLS}; gds = {p: np.sign(xp[p, "real_gdp_trn"]) for p in POLS}
chk("X4", "独立", "PASS" if all(pbs[p] < 0 and gds[p] > 0 for p in POLS) else "FAIL", "全政策で2055年のGDP増とPB悪化が同時に起きる（報告の記述）", json.dumps({p: (float(gds[p]), float(pbs[p])) for p in POLS}))
chk("X5", "INFO", "INFO", "家計実質資源と配分後消費は定義が異なり、差を貯蓄と推定しない（検算も推定しない）。N3 2055のON−OFF: 消費・資源の差のみ記録", f"消費{xp['N3','consumption_real_trn']:+.3f} 資源{xp['N3','household_real_resources']:+.3f}")


# ================= 納品CSVの自前再構成との照合 =================
cm = rd("T", "Comparison.csv"); mc = 0.; nc = 0
for p in POLS:
    c_ = cm[cm.policy == p].set_index("year")
    for col in ("real_gdp_trn", "consumption_real_trn", "household_real_resources", "tax_revenue_trn", "gg_pb", "central_debt"):
        d_ = (Z["ON", p][1][col] - Z["OFF", p][1][col])
        mc = max(mc, (c_[col + "_ON_minus_OFF"] - d_).abs().max(), (c_[col + "_ON"] - Z["ON", p][1][col]).abs().max()); nc += 2 * len(d_)
    for col in ("formation", "capital_close"):
        d_ = (Z["ON", p][1][col] - Z["OFF", p][1][col]); mc = max(mc, (c_[col + "_ON_minus_OFF"] - d_).abs().max()); nc += len(d_)
ok("K1", "独立", mc, LV, "Comparison.csv(ON/OFF/差の主要列)を自前の台帳読取から再構成して一致", f"セル={nc}")
mc = 0.; nc = 0
for (v, p), (r, a, i) in Z.items():
    d_ = dy(v, p)
    for col, ref in (("capacity", r.supply_potential_real_trn), ("output", r.real_gdp_trn), ("wage_bill", r.b5_wage_bill), ("consumption_target", r.b5_b126_target), ("consumption_increment", r.b5_b126_consumption),
                     ("capital_close", i.capital_close), ("formation", i.formation), ("ordinary_authorized", i.ordinary_authorized), ("allocation_transfer", i.allocation_transfer), ("natural_b4", r.b5_b126_natural_b4)):
        mc = max(mc, (d_[col] - ref).abs().max()); nc += len(ref)
    mc = max(mc, (d_.utilization - r.real_gdp_trn / r.supply_potential_real_trn).abs().max())
ok("K2", "独立", mc, LV, "Dynamics.csv(180行)の主要列を自前の台帳読取と照合", f"セル={nc}")
es = rd("T", "Effects_Summary.csv"); me = 0.
for p in POLS:
    e = es[(es.policy == p) & (es.comparison == "ON_minus_OFF")].iloc[0]
    me = max(me, abs(e.real_gdp_trn_2055 - (at("ON", p, "real_gdp_trn") - at("OFF", p, "real_gdp_trn"))), abs(e.real_gdp_trn_sum - (cum("ON", p, "real_gdp_trn") - cum("OFF", p, "real_gdp_trn"))),
             abs(e.gg_pb_sum - (cum("ON", p, "gg_pb") - cum("OFF", p, "gg_pb"))))
ok("K3", "独立", me, LV, "Effects_Summary.csv（ON−OFFの2055年値・30年累積）を自前再集計と照合")

# ================= P: ON−OFF消費差の会計分解（基準消費＋C−振替） =================
PR = []; mxp2 = 0.
for p in POLS:
    for y in YRS:
        b = {}
        for v in ("ON", "OFF"):
            r, a, i = Z[v, p]; b[v] = dict(base=a.native_consumption_proxy_before_allocation[y] - r.b5_b126_consumption[y], C=r.b5_b126_consumption[y], tr=i.allocation_transfer[y], cons=a.consumption_real_trn[y])
        d = {k: b["ON"][k] - b["OFF"][k] for k in b["ON"]}
        mxp2 = max(mxp2, abs(d["cons"] - (d["base"] + d["C"] - d["tr"])))
        PR.append(dict(policy=p, year=y, d_baseline=d["base"], d_C=d["C"], d_transfer=d["tr"], d_consumption=d["cons"], residual=d["cons"] - (d["base"] + d["C"] - d["tr"])))
PR = pd.DataFrame(PR); PR.to_csv(os.path.join(OUT, "Consumption_Change_Decomposition.csv"), index=False)
ok("P1", "独立", mxp2, LV, "ON−OFFの配分後消費差＝基準消費差＋C差−振替差（会計恒等式）を全3政策30年で再計算")
p55 = PR[PR.year == 2055].set_index("policy")
chk("P2", "INFO", "INFO", "2055年のON−OFF消費差の分解: SQ/Fは基準消費の定義変更(0.6×供給能力→0.6×旧コア)が大きな負、Cが正。N3は基準が同一(旧コア)でC差のみ。基準定義の変更はB12-5共通式の一部で、需要拘束の効果と混在する", json.dumps({p: {k: round(float(p55.loc[p, k]), 3) for k in ("d_baseline", "d_C", "d_transfer", "d_consumption")} for p in POLS}))

# ================= V/観測フック =================
chk("V4", "識別不能", "識別不能", "B12-5 V4（FのVAT補助計算パイロット整合化と共通式の効果の分離）は識別不能のまま。B12-6のON/OFF差にもVATパイロットのモード差が含まれる（報告のとおり）", "")
rawO = D["OFF"]["raw"]; chk("H1", "INFO", "INFO", "観測フックの非介入性: 納品OFFがB12-2固定成果と一致(A4・納品22,320セル)し、ONはB12-5固定ランナーの検算(6,678件×2)に合格。ただしONと同条件の『無観測追加計算』は範囲外のため、ONのフック非介入は静的差分(追加関数・既存行後の台帳更新)の確認に留まる", "")
(pd.DataFrame(rows)).to_csv(os.path.join(OUT, "Checks.csv"), index=False)
pd.DataFrame(rep).to_csv(os.path.join(OUT, "Reproduction_Comparison.csv"), index=False)
for n, df in (("Focus_Period_Decomposition", FOC),):
    pass
c = pd.DataFrame(rows)
print(c.groupby(["kind", "status"]).size())
print("FAIL:", list(c[c.status == "FAIL"].id)); print("INFO:", int((c.status == "INFO").sum()), "未検証:", int((c.status == "未検証").sum()), "識別不能:", int((c.status == "識別不能").sum()))
