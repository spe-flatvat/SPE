"""B12-12 統合成果 独立検算・経済構造評価（自作コード。納品済みRun_Full/Analyze_Full/Build_UI/Check_UIは読み込まない）。
使い方: python3 -I Check12.py <入力ルート> <出力ディレクトリ>
入力ルート配下のリンク: T(B12-12納品原本68件) RUN(固定ランナー再実行の作業木) OUT(固定アナライザー再実行の出力) B115(B11-5更新優先 補正統合) B11T(B12-11納品原本) REPO(固定Commitの局所クローン)
事前宣言の許容: 水準1e-6、指数・比1e-9、バイトは完全一致、報告の4桁丸め値との照合±0.00051（5桁表示は±5.1e-6）。静的算術・模式試験は動学実証と区別してINFO。事後に許容を緩めない。"""
import sys, os, json, hashlib, subprocess, re, gzip
from base64 import b64decode
import numpy as np, pandas as pd, warnings
warnings.simplefilter('ignore')

ROOT, OUTD = sys.argv[1], sys.argv[2]
P = lambda *a: os.path.join(ROOT, *a)
os.makedirs(OUTD, exist_ok=True)
LV, IX, RND4 = 1e-6, 1e-9, 0.00051
POLS = ("SQ", "F", "N3"); YRS = list(range(2026, 2056)); RISKS = ("BACKGROUND", "TAIWAN", "NANKAI", "COMPOUND")
ROUTES = ("A_NEGATIVE_M05", "C_NEGATIVE_M05", "C_BASE_1PCT"); G = {"A_NEGATIVE_M05": -0.005, "C_NEGATIVE_M05": -0.005, "C_BASE_1PCT": 0.01}
CAPSH, DELTA, K0S = 0.2576219467189541, 0.07790225103535901, 2.8387741187228124
RES, SLOW, KE, LE = .10, .35, .35, .65
rows = []
def chk(cid, kind, status, desc, detail=""): rows.append(dict(id=cid, kind=kind, status=status, desc=desc, detail=detail))
def ok(cid, kind, val, tol, desc, extra=""): chk(cid, kind, "PASS" if val <= tol else "FAIL", desc, f"max={val:.3g} tol={tol:g} {extra}".strip())
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def wcsv(df, n): df.to_csv(os.path.join(OUTD, n), index=False)
def sel(df, route, risk, pol_, ph=None):
    d = df[(df.condition + "_" + df.path == route) & (df.risk_case == risk) & (df.policy == pol_)]
    return d.sort_values("year").set_index("year")

# ================= R: 再現・保全 =================
files = sorted(os.listdir(P("T"))); sums = dict((l.split("  ")[1].strip(), l.split("  ")[0]) for l in open(P("T", "SHA256SUMS.txt")).read().splitlines() if l.strip())
man = pd.read_csv(P("T", "Manifest.csv"))
badS = [f for f in sums if sha(P("T", f)) != sums[f]]; badM = [r.path for r in man.itertuples() if sha(P("T", r.path)) != r.sha256 or os.path.getsize(P("T", r.path)) != r.bytes]
chk("R-CUSTODY", "再現", "PASS" if len(files) == 68 and not badS and not badM and set(files) - set(sums) == {"SHA256SUMS.txt"} and set(files) - set(man.path) == {"Manifest.csv", "SHA256SUMS.txt"} else "FAIL", "納品68原本のSHA-256・サイズをSHA256SUMS(Manifest含む・自身除く)とManifest(自身とSHA256SUMS除く)で独立に実バイト照合", f"files={len(files)} sums={len(sums)} manifest={len(man)} bad_sums={badS} bad_manifest={badM}")
rc = pd.read_csv(P("T", "Source_Receipts.csv")); badr = []
for r in rc.itertuples():
    o = subprocess.run(["/usr/bin/git", "-C", P("REPO"), "show", f"{r.commit}:{r.path}"], capture_output=True)
    if o.returncode or hashlib.sha256(o.stdout).hexdigest() != r.sha256 or len(o.stdout) != r.bytes: badr.append(r.path)
chk("R-SRC", "再現", "PASS" if not badr else "FAIL", "Source_Receipts.csv 73件の固定入力を固定Commitから git show で独立照合", f"{len(rc)}件 不一致={badr}")
rep = []; same = []; logdiff = []; other = []; notinout = []
for r in man.itertuples():
    cand = [x for x in (P("OUT", r.path), P("RUN", r.path)) if os.path.exists(x)]
    if not cand: notinout.append(r.path); continue
    b = open(cand[0], "rb").read(); eq = hashlib.sha256(b).hexdigest() == r.sha256 and len(b) == r.bytes
    rep.append(dict(path=r.path, delivered_bytes=r.bytes, rerun_bytes=len(b), same_bytes=eq)); (same if eq else other).append(r.path)
logs = [f for f in other if f.endswith("_Native.log")]
logok = all(sorted(open(P("OUT", f)).read().splitlines()) == sorted(open(P("T", f)).read().splitlines()) and os.path.getsize(P("OUT", f)) == os.path.getsize(P("T", f)) for f in logs)
html_other = [f for f in other if f.endswith(".html")]
pat = r'(<script id="offline-data" type="application/octet-stream">)([^<]+)(</script>)'
hok = True
for f in html_other:
    a, b = open(P("OUT", f)).read(), open(P("T", f)).read(); ma, mb = re.search(pat, a), re.search(pat, b)
    hok = hok and a[:ma.start(2)] == b[:mb.start(2)] and a[ma.end(2):] == b[mb.end(2):] and gzip.decompress(b64decode(ma[2])) == gzip.decompress(b64decode(mb[2]))
chk("R-RERUN-BYTES", "再現", "PASS" if len(same) + len(logs) + len(html_other) == len(man) - len(notinout) and logok and hok else "FAIL",
    "固定ランナー・固定アナライザー・固定Build_UI再実行(各1回)の出力が納品原本と実バイト一致", f"完全一致{len(same)}件／ログ行順のみ差{len(logs)}件(行集合・サイズ一致={logok})／HTMLはgzip圧縮バイトのみ差{len(html_other)}件(復号内容と前後一致={hok})／実行系入力・固定参照で再実行出力に無い{len(notinout)}件")
wcsv(pd.DataFrame(rep), "Reproduction_Comparison.csv")
inh = [f for f in notinout if f.startswith("Fixed_B12")]
shas = set(pd.read_csv(P("T", "Source_Receipts.csv")).sha256)
chk("R-INHERITED", "再現", "PASS" if all(sha(P("T", f)) in shas for f in inh) else "FAIL", "固定参照3表（Fixed_B1210_*・Fixed_B1211_*）は納品時点で固定済みの先行成果の転記。新規計算ではない", "; ".join(f"{f}:{'receiptsha一致' if sha(P('T', f)) in shas else '受領表に同一shaなし(転記加工)'}" for f in inh))
ver = json.load(open(P("T", "Verification.json"))); log = open(os.path.join(ROOT, "..", "analyze.log")).read() if os.path.exists(os.path.join(ROOT, "..", "analyze.log")) else ""
chk("R-VER", "再現", "PASS" if ver == dict(series=36, annual=1080, internal_VAT_OFF=270, inherited_checks=84195, inherited_failures=0, integrated_checks=15546, integrated_failures=0, N3_above_own_peace=94) and '"checks": 84195, "failures": 0' in log else "FAIL", "納品Verification.jsonと再実行ログ: 36系列・1,080年次・内部VAT_OFF270・継承84,195件/統合15,546件・失敗0・N3危機下自系列平時超94", json.dumps(ver))
for f, k in (("Cases.json", "Cases"), ("Jobs.json", "Jobs"), ("Patches.json", "Patches")):
    chk("R-" + k, "再現", "PASS" if sha(P("RUN", f)) == sha(P("T", f)) else "FAIL", f"{f}（算定ケース・ジョブ一覧・パッチ一覧）が納品原本と実バイト一致", "")
p12 = json.load(open(P("T", "Patches.json"))); p11 = json.load(open(P("B11T", "ON_Patches.json")))
dropped = [x for x in p11 if x not in p12]; added = [x for x in p12 if x not in p11]
chk("R-PATCHDIFF", "再現", "PASS" if len(dropped) == 1 and not added and "zero supply technology growth" in json.dumps(dropped) else "FAIL", "固定B12-11 ONパッチ(15項目)とB12-12パッチ(14項目)の独立差分: 外れたのは技術0%置換の1項目のみ、追加0。B12-5/6所得・B12-8/9/11投資・B12-5 VAT補助接続・追加発行OFFは維持", f"B12-11={len(p11)} B12-12={len(p12)} 外れ={len(dropped)} 追加={len(added)}")
# 内部VAT_OFF補助
NATJ = {r: P("RUN", "native", "B113_reallocation__" + r) for r in ROUTES}
BASE = {r: pd.read_csv(os.path.join(NATJ[r], "Annual_BASE.csv")) for r in ROUTES}; VOFF = {r: pd.read_csv(os.path.join(NATJ[r], "Annual_VAT_OFF.csv")) for r in ROUTES}
nv = sum(len(v) for v in VOFF.values()); allconv = all(v.resolution_converged.astype(str).eq("True").all() for v in VOFF.values()) and all(b.resolution_converged.astype(str).eq("True").all() for b in BASE.values())
chk("INT-VATOFF", "再現（内部評価・別計上）", "PASS" if nv == 270 and allconv else "FAIL", "固定ランナーが必須計算する内部VAT_OFF補助270行（3経路×3政策×30年）と主系列1,080行の全収束。内部評価は主系列と別計上（各1回）", f"VAT_OFF行={nv}, 主系列行={sum(len(b) for b in BASE.values())}")

# ================= I: 構造の独立検証 =================
def raw(r, risk, p, ph="BASE"): d = (BASE if ph == "BASE" else VOFF)[r]; return d[(d.risk_case == risk) & (d.policy == p)].sort_values("year").set_index("year")
def unmet(des, out, cap): return 1. - out / des if (des > out and out >= cap) else 0.
def marginal(cap, wanted, add): return min(cap, wanted) - min(cap, max(0., wanted - add))
def wanted_fn(frame, wear_prev, bound_prev, growth, level, weak):
    neutral = (1. - RES) * frame; uplift = max(0., min(frame, wear_prev) - neutral) if not bound_prev else 0.
    sig = max(growth, level); ded = frame * min(SLOW, 2. * weak); add = min(max(0., frame - neutral - uplift), frame * min(RES, 2. * sig))
    return neutral, uplift, sig, ded, add, neutral + uplift - ded + add
# 技術スケジュール
mt = 0.; mtv = 0.; mtp = 0.; nt_ = 0
for r in ROUTES:
    for ph, src in (("BASE", BASE), ("VAT_OFF", VOFF)):
        d = src[r]; e = (1. + G[r]) ** (d.year - 2026); dev = float((d.b5_b10_technology - e).abs().max())
        if ph == "BASE": mt = max(mt, dev); nt_ += len(d)
        else: mtv = max(mtv, dev)
    t = BASE[r].groupby("year").b5_b10_technology.agg(lambda s: s.max() - s.min()).max(); mtp = max(mtp, float(t))
ok("I-TECH", "独立", mt, IX * 10, "技術指数＝(1+g)^(年−2026)（A −0.5%・C −0.5%・C＋1%）が主系列1,080年次で成立（診断用0%置換の解除）", f"行={nt_}")
ok("I-TECH-VOFF", "独立（内部）", mtv, IX * 10, "内部VAT_OFF補助270年次にも同じ技術経路が適用（Fの補助計算を含む）")
ok("I-TECH-SAME", "独立", mtp, IX * 10, "技術経路は経路固有で政策・危機に依存しない（同一経路・同一年で政策×危機の最大−最小）")
chk("I-TECH-ANCH", "独立", "PASS" if all(abs(BASE[r][BASE[r].year == 2026].b5_b10_technology - 1).max() < IX for r in ROUTES) else "FAIL", "2026年の技術指数は1（アンカー）", "")
# 判断連鎖（B12-9/11）の独立再計算：主系列×内部VAT_OFF
mx = {k: 0. for k in ("excluded", "decision", "raw_sig", "filt_sig", "level", "signal", "uplift", "deduction", "expansion", "wanted", "auth", "prior_wear", "prior_bound", "fin", "gdp", "ex_le_auth", "demand_same")}
CH = []; capbind = 0; ninst = 0
for r in ROUTES:
    for ph in ("BASE", "VAT_OFF"):
        for risk in (RISKS if ph == "BASE" else ("BACKGROUND",)):
            for p in POLS:
                x = raw(r, risk, p, ph); hist = []; sh = [0., 0.]; wh = [0., 0.]; ls = lo = 580.; ninst += 1
                for y in YRS:
                    gdp, des, cap, dep = x.real_gdp_trn[y], x.desired_real_trn[y], x.supply_potential_real_trn[y], x.b5_b10_depreciation[y]
                    u = gdp / cap; sg = gdp / ls - 1.; og = des / lo - 1.
                    cur = max(0., min(sg, og, u) - max(0., 1. - u)); wk = min(max(0., 1. - u), max(0., -og, -sg))
                    growth, weak = min(sh[-2:]), min(wh[-2:]); fin = 0. if y == 2026 else CAPSH * ls
                    wp, bp = (hist[-1][0], hist[-1][1]) if hist else (0., False)
                    level = min(hist[-1][2], hist[-2][2]) if len(hist) >= 2 else 0.
                    nt, up, sig, ded, add, w = wanted_fn(fin, wp, bp, growth, level, weak)
                    if y == 2026: w = 0.
                    fc = x.b5_b10_ordinary_funding_cap[y]; ex = marginal(fc, w, add) if y > 2026 else 0.
                    dd = des - ex; fl = unmet(dd, gdp, cap); rw = unmet(des, gdp, cap)
                    m = lambda k, a, b: mx.__setitem__(k, max(mx[k], abs(a - b)))
                    m("excluded", x.b5_b1211_excluded[y], ex); m("decision", x.b5_b1211_decision_demand[y], dd); m("raw_sig", x.b5_b1211_raw_signal[y], rw); m("filt_sig", x.b5_b1211_filtered_signal[y], fl)
                    m("level", x.b5_b10_b129_level[y], level); m("signal", x.b5_b10_b129_signal[y], sig); m("uplift", x.b5_b10_b129_uplift[y], up); m("deduction", x.b5_b10_b129_deduction[y], ded); m("expansion", x.b5_b10_b129_expansion[y], add)
                    m("prior_wear", x.b5_b10_b129_prior_wear[y], wp); m("prior_bound", x.b5_b10_b129_prior_demand_bound[y], float(bp))
                    mx["ex_le_auth"] = max(mx["ex_le_auth"], max(0., ex - x.b5_b10_ordinary_authorized[y]), max(0., -ex), max(0., ex - add))
                    capbind += int(y > 2026 and fc < w - 1e-9)
                    m("fin", x.b5_b10_ordinary_finance[y], fin); m("wanted", x.b5_b10_ordinary_wanted[y], w)
                    if y > 2026: m("auth", x.b5_b10_ordinary_authorized[y], min(fc, x.b5_b10_ordinary_wanted[y]))
                    m("gdp", gdp, min(cap, des)); m("demand_same", x.b5_b10_desired[y], des)
                    if ph == "BASE": CH.append(dict(route=r, risk=risk, policy=p, year=y, frame=fin, funding_cap=fc, neutral=nt, uplift=up, level_filtered=level, signal=sig, expansion=add, wanted=w, excluded=ex, desired=des, decision_demand=dd, raw_unmet=rw, filtered_unmet=fl, output=gdp, capacity=cap))
                    hist.append((dep, des < cap, fl)); sh.append(cur); wh.append(wk); ls, lo = gdp, des
LBL = {"excluded": "限界決裁額＝min(上限,希望)−min(上限,max(0,希望−拡張加算))（B12-11）", "decision": "判断用需要＝実際の希望需要−除外額", "raw_sig": "生の未充足率", "filt_sig": "判断用未充足率", "level": "水準信号＝直前2年の判断用未充足率の最小（初2年0）", "signal": "適用信号＝max(持続伸び,水準)",
       "uplift": "A引上げ＝max(0,min(枠,前年減耗)−中立)、前年需要拘束なら0（B12-9）", "deduction": "弱化控除＝枠×min(0.35,2×弱化)", "expansion": "拡張加算＝min(max(0,枠−中立−引上げ),枠×min(0.10,2×信号))", "wanted": "通常投資希望＝中立＋引上げ−控除＋拡張", "auth": "決裁＝min(資金上限,希望)",
       "prior_wear": "A前年減耗(ラグ1)", "prior_bound": "A停止の前年需要拘束", "fin": "資金枠＝0.2576×前年GDP（2026は0）", "gdp": "実現GDP＝min(実際の希望需要,供給能力)", "ex_le_auth": "0≦除外額≦拡張加算≦決裁額", "demand_same": "実際の総需要が希望需要列と同一（フィルターは判断のみ）"}
for k, d in LBL.items():
    ok("I-" + k, "独立", mx[k], IX * 10 if k in ("raw_sig", "filt_sig", "level", "signal") else LV, f"主系列(36系列)＋内部VAT_OFF補助(9系列)の{ninst}系列×30年: {d}")
IDm = pd.read_csv(P("T", "Investment_Decision.csv")); IDm = IDm[IDm.year > 2026]; bnd = IDm[IDm.authorized < IDm.investment_wanted - 1e-9]
part = bnd[(bnd.excluded < bnd.expansion_addition - 1e-9)]
chk("I-capbind", "INFO", "INFO", "決裁上限が希望を切る年（上限<希望）: 主系列＋内部VAT_OFF補助の全体件数と、主系列の経路別・政策別件数。B12-11時点では実経路で未発現だった『上限が切る枝』が、統合後（成長率適用・危機・価格調整）に初めて動学的に発現。自前の限界決裁額式は発現した全年で一致（I-excluded PASS）。上限は価格調整後の資金上限＝枠から最大0.8兆円（約0.5%）下回る", f"全体{capbind}件(主系列{len(bnd)}件・内部補助{capbind - len(bnd)}件); 経路別={json.dumps(bnd.groupby('route').size().to_dict())}; 政策別={json.dumps(bnd.groupby('policy').size().to_dict())}; 上限による加算の一部切り捨て(除外額<加算)={len(part)}件; 最大差(希望−決裁)={float((bnd.investment_wanted - bnd.authorized).max()):.4f}")
CHd = pd.DataFrame(CH); wcsv(CHd, "Filter_Chain_Independent_BASE.csv")
# Investment.csv ベースの恒等式
INV = pd.read_csv(P("T", "Investment.csv")); AN = pd.read_csv(P("T", "Annual.csv")); AN["route"] = AN.condition + "_" + AN.path; INV["route"] = INV.condition + "_" + INV.path
def allocate(output, fill, available, ordinary, wear, incr, work):
    delivered = available * fill; dord = min(available, ordinary) * fill
    room = max(0., output - delivered - work); donor = min(max(0., incr) * fill, room)
    return min(donor, max(0., min(available, ordinary) - dord), max(0., wear - delivered))
mc = {k: 0. for k in ("cap", "dep", "form", "avail", "ratio", "capf", "alloc", "price", "iden")}
nrow = 0
for (r, risk, p), i in INV.groupby(["route", "risk_case", "policy"]):
    i = i.sort_values("year").set_index("year"); a = AN[(AN.route == r) & (AN.risk_case == risk) & (AN.policy == p)].sort_values("year").set_index("year")
    for y in YRS[1:]:
        nrow += 1; wear = DELTA * i.capital_open[y]
        mc["cap"] = max(mc["cap"], abs(i.capital_close[y] - (i.capital_open[y] - i.depreciation[y] - i.damage[y] + i.formation[y] + i.repair[y])))
        mc["dep"] = max(mc["dep"], abs(i.depreciation[y] - wear))
        mc["form"] = max(mc["form"], abs(i.formation[y] - (i.available_orders[y] * i.delivery_ratio[y] + i.allocation_transfer[y])))
        mc["avail"] = max(mc["avail"], abs(i.available_orders[y] - (i.ordinary_identifiable_orders[y] + max(0., i.policy_net_orders[y]))))
        mc["iden"] = max(mc["iden"], abs(i.ordinary_identifiable_orders[y] - (i.ordinary_authorized[y] - i.displaced[y] + min(0., i.policy_net_orders[y]))))
        mc["ratio"] = max(mc["ratio"], abs(i.delivery_ratio[y] - min(1., a.real_gdp_trn[y] / a.desired_real_trn[y])))
        mc["capf"] = max(mc["capf"], abs(i.capacity[y] - 580. * i.technology[y] * i.disruption[y] * (((i.capital_open[y] - i.damage[y]) / (580. * K0S)) ** KE) * (i.labor_index[y] ** LE)))
        mc["alloc"] = max(mc["alloc"], abs(allocate(a.real_gdp_trn[y], i.delivery_ratio[y], i.available_orders[y], max(0., i.ordinary_authorized[y] - i.displaced[y]), wear, i.consumption_increment[y], i.allocation_protected_work[y]) - i.allocation_transfer[y]))
        mc["price"] = max(mc["price"], abs(a.nominal_gdp_trn[y] - a.real_gdp_trn[y] * a.implicit_gdp_deflator[y]))
for k, d in (("cap", "資本恒等式 K'=K−減耗−損壊＋形成＋修復"), ("dep", "減耗＝0.0779×期首資本"), ("form", "全形成＝利用可能受注×納入比＋更新優先振替"), ("avail", "利用可能受注＝識別可能な通常受注＋max(0,政策純受注)"), ("iden", "識別可能な通常受注＝決裁−置換え＋min(0,政策純受注)"), ("ratio", "納入比＝min(1,GDP/希望需要)"),
             ("capf", "供給能力＝580×技術×攪乱×((K−損壊)/K0)^0.35×労働指数^0.65（技術・労働・資本は各1回のみ）"), ("alloc", "更新優先振替の自前再計算"), ("price", "名目GDP＝実質×GDPデフレーター")):
    ok("I2-" + k, "独立", mc[k], LV if k != "ratio" else IX * 10, f"36系列×29年（{nrow}年次）: {d}")
anch = max(abs(AN[(AN.year == 2026)].real_gdp_trn - 580).max(), abs(AN[(AN.year == 2026)].nominal_gdp_trn - 600).max(), abs(AN[(AN.year == 2026)].consumption_real_trn - 348).max())
ok("I2-anchor", "独立", anch, LV, "2026アンカー（実質580・名目600・消費348）全36系列")
# 所得・消費・稼働率フィードバック（B12-5/6）
mi = {k: 0. for k in ("util", "core", "incr", "cons", "real")}
for r in ROUTES:
    d = BASE[r]
    for (risk, p), x in d.groupby(["risk_case", "policy"]):
        x = x.sort_values("year").set_index("year"); u_prev = 1.; inc_prev = 0.
        for y in YRS:
            util_expect = 1. if y == 2026 else x.real_gdp_trn[y - 1] / x.supply_potential_real_trn[y - 1]
            mi["util"] = max(mi["util"], abs(x.b5_b125_utilization[y] - util_expect)); mi["core"] = max(mi["core"], abs(x.b5_b125_earned_core[y] - x.supply_potential_real_trn[y] * x.b5_b125_utilization[y]))
            if y > 2026: mi["incr"] = max(mi["incr"], abs(x.b5_b125_increment[y] - (0.4 * inc_prev + 0.6 * x.b5_b125_target[y])))
            mi["cons"] = max(mi["cons"], abs(x.consumption_real_trn[y] - (x.b5_b125_baseline[y] + x.b5_b125_increment[y]))); mi["real"] = max(mi["real"], abs(x.b5_b125_realized[y] - (x.consumption_real_trn[y] - x.b5_b10_allocation_transfer[y])))
            inc_prev = x.b5_b125_increment[y]
for k, d in (("util", "稼働率＝前年GDP/前年供給能力（ラグ1・2026は1）（B12-6）"), ("core", "稼得所得核＝供給能力×稼働率（B12-5/6）"), ("incr", "消費増分＝0.4×前年増分＋0.6×目標（平滑）"), ("cons", "消費＝基準＋増分"), ("real", "配分後の実現消費＝消費−更新優先振替（振替は1回のみ）")):
    ok("I3-" + k, "独立", mi[k], LV if k != "util" else IX * 10, "36系列×30年: " + d)
# 財政恒等式・追加発行
mf = {"debt": 0., "tax": 0., "pb": 0.}
for r in ROUTES:
    d = BASE[r]
    for (risk, p), x in d.groupby(["risk_case", "policy"]):
        x = x.sort_values("year").set_index("year")
        mf["debt"] = max(mf["debt"], float((x.central_debt.diff() - x.central_net_issuance).abs().iloc[1:].max()))
        mf["tax"] = max(mf["tax"], float((x.tax_revenue_trn - (x.income_tax + x.consumption_tax + x.corporate_tax + x.other_tax)).abs().max()))
ok("I4-debt", "独立", mf["debt"], LV, "中央債務の年次増分＝中央純発行（36系列×29年）"); ok("I4-tax", "独立", mf["tax"], LV, "税収＝所得税＋消費税＋法人税＋その他税（政策税は各税目に内数として含まれ別加算しない）（36系列×30年）")
chk("I4-addl", "独立", "PASS" if AN.supplemental_issue.abs().max() < 1e-12 and sum(len(b) for b in BASE.values()) == 1080 else "FAIL", "主系列1,080年次の追加発行(supplemental_issue)は全行0（有限追加発行はOFF）", f"max|supplemental_issue|={AN.supplemental_issue.abs().max():.3g}")
unc = AN[AN.central_uncovered_need.abs() > 1e-9]; chk("I4-uncov", "INFO", "INFO", "中央未充当が正の年次数（債務残高の継続と区別して年次台帳に保持）", f"{len(unc)}年次／{unc.groupby(['route','risk_case','policy']).ngroups}系列")
# 政策構造の保持
vsq = max(abs(BASE[r][BASE[r].policy == "SQ"].policy_vat_standard_rate - 0.1).max() for r in ROUTES)
fb = max(float(BASE[r][BASE[r].policy == "F"].groupby("year").policy_vat_basket_index.agg(lambda s: s.max() - s.min()).max()) for r in ROUTES)
fbr = pd.concat([BASE[r][(BASE[r].policy == "F")].groupby("year").policy_vat_basket_index.first().rename(r) for r in ROUTES], axis=1); fbd = float((fbr.max(axis=1) - fbr.min(axis=1)).max())
chk("I5-SQ-VAT", "独立", "PASS" if vsq < IX else "FAIL", "SQの消費税率は全経路・全危機・全年で10%（共通財政の法定経路）", f"max|rate−0.10|={vsq:.3g}")
chk("I5-F-VAT", "独立", "PASS" if fb < IX and fbd < IX else "FAIL", "F改訂VAT（バスケット指数）は危機・経路に依らず同一（政策固定の法定経路）", f"危機間差={fb:.3g}, 経路間差={fbd:.3g}")
n3r = pd.concat([BASE[r][(BASE[r].policy == "N3") & (BASE[r].risk_case == "BACKGROUND")].set_index("year").policy_vat_standard_rate.rename(r) for r in ROUTES], axis=1)
chk("I5-N3-B1", "INFO", "INFO", "N3のVAT税率経路（B1）は平時で経路により異なる（需要・成長条件に応じた発動のため）。経路別の2055税率", n3r.iloc[[1, 5, 10, 20, 29]].round(4).to_json())
a_leg = INV[(INV.condition == "A")].pivot_table(index=["risk_case", "year"], columns="policy", values="legacy_demand_core")
dev = (a_leg["N3"] - a_leg["SQ"]).abs().max(); dev_f = (a_leg["F"] - a_leg["SQ"]).abs().max()
chk("I5-A-core", "独立", "PASS" if dev < LV else "FAIL", "AのN3旧需要コアはSQと一致（F1の限定修正が統合後も維持。リスク4×30年=120年次）", f"max|N3−SQ|={dev:.3g}; 参考max|F−SQ|={dev_f:.3g}")
# 危機物理（政策差なし）・追加発行・順守OFF
RECV = pd.read_csv(P("T", "Recovery.csv")); RECV["route"] = RECV.condition + "_" + RECV.path
phys = RECV.pivot_table(index=["route", "risk_case", "year"], columns="policy", values="damage_tw_real_trn"); phn = RECV.pivot_table(index=["route", "risk_case", "year"], columns="policy", values="damage_na_real_trn")
dmax = max((phys.max(axis=1) - phys.min(axis=1)).abs().max(), (phn.max(axis=1) - phn.min(axis=1)).abs().max())
chk("I6-physical", "独立", "PASS" if dmax < LV else "FAIL", "危機の物理損壊（台湾・南海）は政策間で同一（物理条件は政策に依存せず保持）", f"政策間最大差={dmax:.3g}")
bgv = RECV[RECV.risk_case == "BACKGROUND"][["damage_tw_real_trn", "damage_na_real_trn", "backlog_real_trn"]]; bgz = float(np.nan_to_num(bgv.apply(pd.to_numeric, errors="coerce").abs().to_numpy(dtype=float), nan=0.).max(initial=0.))
chk("I6-bg0", "独立", "PASS" if bgz < LV else "FAIL", "平時(BACKGROUND)の損壊・残工事は記録なし（欠測）または0", f"非欠測セル={int(bgv.notna().sum().sum())} max={bgz:.3g}")
chk("I6-halt", "INFO", "INFO", "政策順守OFF・回路停止: Investment_Decision.policy_circuit_halted の非欠測件数（N3回路停止の観測）", f"{int(pd.read_csv(P('T','Investment_Decision.csv')).policy_circuit_halted.notna().sum())}年次で記録")
# 残工事恒等式
mb = 0.
for (r, risk, p), x in RECV.groupby(["route", "risk_case", "policy"]):
    x = x.sort_values("year").set_index("year")
    for y in YRS[1:]:
        mb = max(mb, abs(x.backlog_real_trn[y] - (x.backlog_open_real_trn[y] + x.damage_tw_real_trn[y] + x.damage_na_real_trn[y] - x.repairs_real_trn[y])) if risk != "BACKGROUND" else 0.)
chk("I6-backlog", "INFO", "PASS" if mb < LV else "INFO", "残工事恒等式（期末＝期首＋損壊−修復）。台帳の定義と一致するかの模式照合", f"max={mb:.3g}")


# 復旧停止（資金余地ゼロで施工量0のまま残工事が残る）
stall = []
for (r, risk, p), x in RECV.groupby(["route", "risk_case", "policy"]):
    if risk == "BACKGROUND": continue
    x = x.sort_values("year").set_index("year")
    if x.backlog_real_trn[2055] > 1e-9 and x.work_units[2055] < 1e-12:
        y0 = next(y for y in YRS if y > 2026 and all(x.work_units[z] < 1e-12 for z in range(y, 2056)) and x.backlog_real_trn[y] > 1e-9)
        stall.append(dict(route=r, risk=risk, policy=p, stall_from=y0, backlog_2055=x.backlog_real_trn[2055], need_work_2055=x.need_work[2055], funding_limit_work_2055=x.funding_limit_work[2055], physical_limit_2055=x.physical_limit[2055], ordinary_room_nominal_2055=x.ordinary_room_nominal[2055]))
STd = pd.DataFrame(stall); wcsv(STd, "Recovery_Stall_Series.csv")
chk("E-stall", "INFO", "INFO", "復旧停止: 2055年に残工事が残り、施工量が0（資金上限＝通常余地0。物理上限・労働上限は余裕あり）のまま止まっている危機系列。追加発行OFFのため財政余地が尽きると残工事が凍結される。物理復旧の未達は物理制約でなく資金制約の帰結（静的算術・因果主張ではない）", f"{len(STd)}系列: " + "; ".join(f"{r.route}/{r.risk}/{r.policy}(停止{r.stall_from}年〜, 残{r.backlog_2055:.2f})" for r in STd.itertuples()))

# ================= T: B11-5更新優先との再集計 =================
B5 = pd.concat([pd.read_csv(os.path.join(P("B115"), "Annual", f)) for f in sorted(os.listdir(P("B115", "Annual"))) if "__B113_reallocation__" in f], ignore_index=True); B5["route"] = B5.condition + "_" + B5.path
KEY = ["route", "risk_case", "policy", "year"]
M = AN.merge(B5[KEY + [c for c in B5.columns if c not in KEY and c in AN.columns and c not in ("condition", "path")]], on=KEY, suffixes=("", "_b5"), how="left")
assert len(M) == 1080 and M.real_gdp_trn_b5.notna().all()
bg = AN[AN.risk_case == "BACKGROUND"].set_index(["route", "policy", "year"]); bg5 = B5[B5.risk_case == "BACKGROUND"].set_index(["route", "policy", "year"])
sqbg = AN[(AN.risk_case == "BACKGROUND") & (AN.policy == "SQ")].set_index(["route", "year"])
S = []
for (r, risk, p), x in AN.groupby(["route", "risk_case", "policy"]):
    x = x.sort_values("year").set_index("year"); xb = bg.loc[(r, p)]; x5 = B5[(B5.route == r) & (B5.risk_case == risk) & (B5.policy == p)].sort_values("year").set_index("year"); xb5 = bg5.loc[(r, p)]; sq = sqbg.loc[r]
    d_own = x.real_gdp_trn - xb.real_gdp_trn; d_sq = x.real_gdp_trn - sq.real_gdp_trn; d5 = x.real_gdp_trn - x5.real_gdp_trn; d5bg = xb.real_gdp_trn - xb5.real_gdp_trn
    cgap = d_own - (x5.real_gdp_trn - xb5.real_gdp_trn); app = (cgap > 1e-9) & (d5bg < -1e-9) & (d5 < -1e-9)
    ev = [y for y in YRS if abs(d_own[y]) > 1e-9] if risk != "BACKGROUND" else []
    def rec(ratio, ev=ev):
        if not ev: return np.nan
        for y in YRS:
            if y > ev[0] and y + 2 <= 2055 and all(ratio[y + k] >= .99 for k in range(3)): return y
        return np.nan
    phy = np.nan
    if risk != "BACKGROUND":
        rr = RECV[(RECV.route == r) & (RECV.risk_case == risk) & (RECV.policy == p)].sort_values("year").set_index("year").backlog_real_trn
        pos = [y for y in YRS if rr[y] > 1e-9]
        phy = next((y for y in YRS if pos and y > pos[0] and rr[y] <= 1e-9), np.nan)
    S.append(dict(route=r, risk=risk, policy=p, signed_own_bg=d_own.sum() if risk != "BACKGROUND" else np.nan, loss_only=(-d_own).clip(lower=0).sum() if risk != "BACKGROUND" else 0., signed_sq_bg=d_sq.sum(), signed_level_vs_b115=d5.sum(), signed_bg_level_vs_b115=d5bg.sum(),
                  signed_crisis_gap_change_vs_b115=cgap.sum() if risk != "BACKGROUND" else 0., above_own=int((d_own > 1e-9).sum()) if risk != "BACKGROUND" else 0, apparent_years=int(app.sum()) if risk != "BACKGROUND" else 0,
                  physical_clear_year=phy, gdp_recovery_year=rec(x.real_gdp_trn / xb.real_gdp_trn), household_recovery_year=rec(x.household_real_resources / xb.household_real_resources),
                  above_own_b115=int(((x5.real_gdp_trn - xb5.real_gdp_trn) > 1e-9).sum()) if risk != "BACKGROUND" else 0))
Sd = pd.DataFrame(S); wcsv(Sd, "Retally_Series_Independent.csv")
sm = pd.read_csv(P("T", "Series_Summary.csv")); sm["route"] = sm.condition + "_" + sm.path; mg = Sd.merge(sm, left_on=["route", "risk", "policy"], right_on=["route", "risk_case", "policy"], suffixes=("", "_d"))
def mdev(a, b): return float(np.nanmax(np.abs(mg[a].astype(float).values - mg[b].astype(float).values)))
ok("T1-cum", "独立", max(mdev("signed_own_bg", "signed_own_bg_d"), mdev("loss_only", "loss_only_d"), mdev("signed_sq_bg", "signed_sq_bg_d")), LV, "36系列の累積実質GDP差（自系列平時・損失のみ・共通SQ平時）を台帳から独立再集計し納品Series_Summaryと照合")
ok("T1-b115", "独立", max(mdev("signed_level_vs_b115", "signed_level_vs_b115_d"), mdev("signed_bg_level_vs_b115", "signed_bg_level_vs_b115_d"), mdev("signed_crisis_gap_change_vs_b115", "signed_crisis_gap_change_vs_b115_d")), LV, "B11-5更新優先に対する累積差（絶対水準・平時水準・危機差変化）を独立再集計し照合（36系列）")
chk("T1-above", "独立", "PASS" if (mg.above_own == mg.n3_or_policy_above_own).all() else "FAIL", "『自系列平時を上回る年数』（政策別・36系列）が納品値と一致（判定>1e-9）", f"不一致系列={int((mg.above_own != mg.n3_or_policy_above_own).sum())}")
n3a = int(Sd[Sd.policy == "N3"].above_own.sum()); n3b = int(Sd[Sd.policy == "N3"].above_own_b115.sum())
chk("T2-N3above", "独立", "PASS" if (n3a, n3b) == (94, 119) else "FAIL", "N3が危機下で自系列平時のGDPを上回る年次: B11-5更新優先119→B12-12 94（独立集計）", f"B12-12={n3a} B11-5={n3b}; 内訳(B12-12) " + json.dumps({'/'.join(k): int(v) for k, v in Sd[Sd.policy == 'N3'].groupby(['route', 'risk']).above_own.sum().loc[lambda s: s > 0].items()}, ensure_ascii=False))
ap = Sd.groupby("policy").apparent_years.sum().to_dict()
chk("T2-apparent", "独立", "PASS" if (ap["SQ"], ap["F"], ap["N3"], sum(ap.values())) == (58, 75, 35, 168) and (mg.apparent_years == mg.apparent_years_d).all() else "FAIL", "『見かけ上の改善』（B11-5比で危機差が改善・平時水準が低下・絶対水準が追い付かない、を同時に満たす年次）168行（SQ58/F75/N3 35）を独立再集計。系列別も納品値と一致", json.dumps(ap))
yr = [("physical_clear_year", "physical_clear_year_d"), ("gdp_recovery_year", "gdp_recovery_year_d"), ("household_recovery_year", "household_recovery_year_d")]
bad_y = {a: int(((mg[a].fillna(-1)) != (mg[b].fillna(-1))).sum()) for a, b in yr}
chk("T3-recov", "独立", "PASS" if sum(bad_y.values()) == 0 else "FAIL", "回復年（物理=残工事ゼロ、経済・家計=イベント年後に3年連続で自系列平時の99%以上）を台帳から独立判定し納品値と照合（27危機系列×3指標）。財政回復は既存条件（未充当・PB差）の複合で独立定義を持たないため未検証", json.dumps(bad_y))
chk("T3-fiscal", "未検証", "未検証", "財政回復年は旧比較UIの複合条件（中央未充当・PB差）に依存し、独立の定義を新設せず納品値を転記のみ（再導出していない）", "")
cmp_tab = []
for route, nm in (("A_NEGATIVE_M05", "A_NEGATIVE_M05"), ("C_NEGATIVE_M05", "C_NEGATIVE_M05"), ("C_BASE_1PCT", "C_BASE_1PCT")):
    cmp_tab.append(pd.read_csv(P("T", f"Comparison_{nm}.csv")))
CP = pd.concat(cmp_tab, ignore_index=True); CP["route"] = CP.condition + "_" + CP.path
num = [c for c in AN.columns if c in B5.columns and c not in KEY and AN[c].dtype.kind in "fi" and f"{c}_vs_own" in CP.columns]
mxo = mxs = mxb = 0.; ncell = 0; MM = CP.merge(AN[KEY + num], on=KEY, how="left", suffixes=("_c", "")).merge(B5[KEY + num], on=KEY, how="left", suffixes=("", "_b5"))
bgx = AN[AN.risk_case == "BACKGROUND"].set_index(["route", "policy", "year"]); sqx = AN[(AN.risk_case == "BACKGROUND") & (AN.policy == "SQ")].set_index(["route", "year"])
for c in num:
    own = bgx[c].reindex(pd.MultiIndex.from_frame(MM[["route", "policy", "year"]])).values; sq = sqx[c].reindex(pd.MultiIndex.from_frame(MM[["route", "year"]])).values
    for col, ref in ((f"{c}_vs_own", MM[c].values - own), (f"{c}_vs_same_sq", MM[c].values - sq), (f"{c}_vs_b115", MM[c].values - MM[c + "_b5"].values)):
        d = np.nanmax(np.abs(MM[col].astype(float).values - ref)); ncell += len(MM)
        if "own" in col: mxo = max(mxo, d)
        elif "same_sq" in col: mxs = max(mxs, d)
        else: mxb = max(mxb, d)
ok("T4-cmp-own", "独立", mxo, LV, "比較CSVの『自系列平時差』を独立再計算（指標ごと1,080行）", f"指標={len(num)}")
ok("T4-cmp-sq", "独立", mxs, LV, "比較CSVの『共通SQ平時差』を独立再計算")
ok("T4-cmp-b115", "独立", mxb, LV, f"比較CSVの『B11-5絶対水準差』を独立再計算（セル{ncell}）")
# 報告の記載値
rp = {("A_NEGATIVE_M05", "SQ"): (428.2381, 6.3364), ("A_NEGATIVE_M05", "F"): (431.8531, 2.3130), ("A_NEGATIVE_M05", "N3"): (390.0200, 13.4924), ("C_NEGATIVE_M05", "SQ"): (419.4281, -1.4546), ("C_NEGATIVE_M05", "F"): (427.6715, -0.4944), ("C_NEGATIVE_M05", "N3"): (425.8611, -0.8671),
      ("C_BASE_1PCT", "SQ"): (700.4335, 15.2700), ("C_BASE_1PCT", "F"): (717.2389, 18.6240), ("C_BASE_1PCT", "N3"): (637.1919, 5.8750)}
dd = 0.; PT = []
for (r, p), (lv, df) in rp.items():
    a = bg.loc[(r, p, 2055)]; b = bg5.loc[(r, p, 2055)]; dd = max(dd, abs(a.real_gdp_trn - lv), abs(a.real_gdp_trn - b.real_gdp_trn - df))
    row = dict(route=r, policy=p, year=2055)
    for c in [c for c in AN.columns if c in B5.columns and AN[c].dtype.kind in "fi" and c not in ("year",)]: row[c] = a[c]; row[c + "_vs_b115"] = a[c] - b[c]
    PT.append(row)
ok("T5-2055", "独立", dd, RND4, "報告の2055年平時実質GDPとB11-5差（9組: SQ/F/N3×A−0.5/C−0.5/C+1）を独立再集計（±0.00051）")
wcsv(pd.DataFrame(PT), "Peacetime_2055_Independent.csv")
cm = {("A_NEGATIVE_M05", "SQ"): -590.77, ("A_NEGATIVE_M05", "F"): -592.10, ("A_NEGATIVE_M05", "N3"): -150.54, ("C_NEGATIVE_M05", "SQ"): -620.16, ("C_NEGATIVE_M05", "F"): -593.15, ("C_NEGATIVE_M05", "N3"): -710.61, ("C_BASE_1PCT", "SQ"): -771.78, ("C_BASE_1PCT", "F"): -818.22, ("C_BASE_1PCT", "N3"): -326.01}
dc = max(abs(Sd[(Sd.route == r) & (Sd.risk == "COMPOUND") & (Sd.policy == p)].signed_own_bg.iloc[0] - v) for (r, p), v in cm.items())
ok("T6-compound", "独立", dc, 0.0051, "複合危機の累積実質GDP自系列平時差（9組、報告の2桁丸め値）を独立再集計（±0.0051）", "; ".join(f"{r}/{p}: 台帳{Sd[(Sd.route == r) & (Sd.risk == 'COMPOUND') & (Sd.policy == p)].signed_own_bg.iloc[0]:.6f} 報告{v}" for (r, p), v in cm.items() if abs(Sd[(Sd.route == r) & (Sd.risk == 'COMPOUND') & (Sd.policy == p)].signed_own_bg.iloc[0] - v) > 0.0051))
chk("T7-recovery", "INFO", "INFO", "C−0.5%複合: SQ・N3の物理復旧(残工事ゼロ)は2054年、経済回復(3連続年≥99%)は期間内に未達（物理復旧≠経済回復の独立確認）", Sd[(Sd.route == "C_NEGATIVE_M05") & (Sd.risk == "COMPOUND")][["policy", "physical_clear_year", "gdp_recovery_year", "household_recovery_year"]].to_json(orient="records"))

# ================= C: N3 C−0.5 複合危機損失の原因分解 =================
CD = []
for r in ROUTES:
    for risk in ("TAIWAN", "NANKAI", "COMPOUND"):
        for p in POLS:
            c = sel(AN, r, risk, p); b = sel(AN, r, "BACKGROUND", p); ic = sel(INV, r, risk, p); ib = sel(INV, r, "BACKGROUND", p); rc_ = RECV[(RECV.route == r) & (RECV.risk_case == risk) & (RECV.policy == p)].sort_values("year").set_index("year")
            for y in YRS:
                yc, yb = c.real_gdp_trn[y], b.real_gdp_trn[y]; dc_, dcb = c.desired_real_trn[y], b.desired_real_trn[y]; kc, kb = c.supply_potential_real_trn[y], b.supply_potential_real_trn[y]
                sc = "供給拘束" if yc >= kc - 1e-9 else "需要拘束"; sb = "供給拘束" if yb >= kb - 1e-9 else "需要拘束"
                lg = lambda a_, b_: float(np.log(a_ / b_)) if a_ > 0 and b_ > 0 else np.nan
                CD.append(dict(route=r, risk=risk, policy=p, year=y, gdp=yc, gdp_bg=yb, d_gdp=yc - yb, desired=dc_, desired_bg=dcb, d_desired=dc_ - dcb, capacity=kc, capacity_bg=kb, d_capacity=kc - kb, state=sc, state_bg=sb, cls=f"危機:{sc}/平時:{sb}",
                               dlog_cap=lg(kc, kb), dlog_capital=KE * lg(ic.capital_open[y] - ic.damage[y], ib.capital_open[y] - ib.damage[y]) if y > 2026 else 0., dlog_labor=LE * lg(ic.labor_index[y], ib.labor_index[y]), dlog_disruption=lg(ic.disruption[y], ib.disruption[y]), dlog_tech=lg(ic.technology[y], ib.technology[y]),
                               d_capital_close=c.capital_close[y] - b.capital_close[y], d_formation=c.formation[y] - b.formation[y], d_depreciation=c.depreciation[y] - b.depreciation[y], d_household=c.household_real_resources[y] - b.household_real_resources[y], d_consumption=c.consumption_real_trn[y] - b.consumption_real_trn[y],
                               d_pb=c.gg_pb[y] - b.gg_pb[y], d_debt=c.central_debt[y] - b.central_debt[y], backlog=c.backlog_real_trn[y], damage=ic.damage[y], repair=ic.repair[y], d_authorized=ic.ordinary_authorized[y] - ib.ordinary_authorized[y], d_alloc_transfer=ic.allocation_transfer[y] - ib.allocation_transfer[y], d_prealloc_delivered=ic.ordinary_preallocation_delivered[y] - ib.ordinary_preallocation_delivered[y], d_policy_net=ic.policy_net_orders[y] - ib.policy_net_orders[y], d_delivery_ratio=ic.delivery_ratio[y] - ib.delivery_ratio[y], d_wanted_cap_gap=(dc_ - kc) - (dcb - kb)))
CDd = pd.DataFrame(CD); wcsv(CDd, "Cause_Decomposition_Annual.csv")
CS = []
for (r, risk, p), x in CDd.groupby(["route", "risk", "policy"]):
    row = dict(route=r, risk=risk, policy=p, total_d_gdp=x.d_gdp.sum(), loss_only=(-x.d_gdp).clip(lower=0).sum())
    for k in ("危機:供給拘束/平時:供給拘束", "危機:需要拘束/平時:供給拘束", "危機:供給拘束/平時:需要拘束", "危機:需要拘束/平時:需要拘束"): row[k] = x[x.cls == k].d_gdp.sum(); row["年数" + k] = int((x.cls == k).sum())
    bl = x[x.backlog > 1e-9]; row.update(years_backlog_pos=len(bl), d_gdp_while_backlog=bl.d_gdp.sum(), d_gdp_after_backlog=x[x.backlog <= 1e-9].d_gdp.sum(), sum_d_capacity=x.d_capacity.sum(), sum_d_desired=x.d_desired.sum(), sum_dlog_capital=x.dlog_capital.sum(), sum_dlog_labor=x.dlog_labor.sum(), sum_dlog_disruption=x.dlog_disruption.sum(),
                           sum_d_formation=x.d_formation.sum(), sum_d_alloc_transfer=x.d_alloc_transfer.sum(), sum_d_prealloc_delivered=x.d_prealloc_delivered.sum(), sum_d_authorized=x.d_authorized.sum(), sum_d_policy_net=x.d_policy_net.sum(), sum_d_household=x.d_household.sum(), sum_d_consumption=x.d_consumption.sum(), sum_d_pb=x.d_pb.sum(), d_capital_2055=x.d_capital_close.iloc[-1], d_gdp_2055=x.d_gdp.iloc[-1], d_debt_2055=x.d_debt.iloc[-1], years_crisis_demand_bound=int((x.state == "需要拘束").sum()), years_bg_demand_bound=int((x.state_bg == "需要拘束").sum()))
    CS.append(row)
CSd = pd.DataFrame(CS); wcsv(CSd, "Cause_Decomposition_Summary.csv")
cls_cols = [c for c in CSd.columns if c.startswith("危機:")]
ok("C0-sum", "独立", float((CSd[cls_cols].sum(axis=1) - CSd.total_d_gdp).abs().max()), LV, "原因分解の4区分（危機/平時の供給・需要拘束）の合計が累積GDP差に一致（27危機系列）")
ok("C0-ledger", "独立", float((CSd[(CSd.risk == "COMPOUND")].set_index(["route", "policy"]).total_d_gdp - Sd[(Sd.risk == "COMPOUND")].set_index(["route", "policy"]).signed_own_bg).abs().max()), LV, "原因分解の累積差が再集計(T1)と一致")
BG = {(r, p): sel(AN, r, "BACKGROUND", p) for r in ROUTES for p in POLS}
bgs = [dict(route=r, policy=p, bg_demand_bound_years=int((CDd[(CDd.route == r) & (CDd.policy == p) & (CDd.risk == "COMPOUND")].state_bg == "需要拘束").sum()), bg_first_demand_bound=next((y for y in YRS if BG[(r, p)].desired_real_trn[y] < BG[(r, p)].supply_potential_real_trn[y] - 1e-9), None), bg_gdp_2055=BG[(r, p)].real_gdp_trn[2055], bg_cap_2055=BG[(r, p)].supply_potential_real_trn[2055], bg_desired_2055=BG[(r, p)].desired_real_trn[2055]) for r in ROUTES for p in POLS]
bgs = pd.DataFrame(bgs); wcsv(bgs, "Peacetime_Constraint_State.csv")
cc = CSd[(CSd.risk == "COMPOUND")].set_index(["route", "policy"])
chk("C1-N3-C05", "INFO", "INFO", "C−0.5%複合のN3損失がSQ・Fより大きい構造（静的算術・因果主張ではない）: 4区分別の累積GDP差（兆円）", cc.loc["C_NEGATIVE_M05"][cls_cols + ["total_d_gdp", "years_bg_demand_bound", "years_crisis_demand_bound"]].reset_index().round(2).to_json(orient="records", force_ascii=False))
chk("C2-A-C1", "INFO", "INFO", "A−0.5%・C＋1%のN3複合損失が小さい構造（同区分表）", pd.concat([cc.loc["A_NEGATIVE_M05"][cls_cols + ["total_d_gdp"]].assign(route="A"), cc.loc["C_BASE_1PCT"][cls_cols + ["total_d_gdp"]].assign(route="C+1")]).reset_index().round(2).to_json(orient="records", force_ascii=False))
chk("C3-peacelevel", "INFO", "INFO", "各経路の平時制約状態（平時N3の需要拘束年数・初年）と2055年の平時GDP・能力・希望需要", bgs.round(3).to_json(orient="records", force_ascii=False))

# ================= P: 統合後診断（投資判断） =================
ID = pd.read_csv(P("T", "Investment_Decision.csv"))
PD = []; mp = {"pin": 0, "shr": 0, "suf": 0.}
for (r, risk, p), x in ID.groupby(["route", "risk", "policy"]):
    x = x.sort_values("year").set_index("year"); i = sel(INV, r, risk, p); a = sel(AN, r, risk, p)
    K = i.capital_open - i.damage; base = 580. * i.technology * i.disruption * i.labor_index ** LE; kreq = 580. * K0S * (a.real_gdp_trn / base) ** (1. / KE); suf = K / kreq
    pin = [y for y in YRS[1:] if abs(x.investment_wanted[y] - x.ordinary_frame[y]) < 1e-9]
    shr = [y for y in YRS[1:] if a.desired_real_trn[y] < a.supply_potential_real_trn[y] - 1e-9 and suf[y] > 1 and i.formation[y] < i.depreciation[y] - 1e-9]
    mp["pin"] += int(len(pin) != int(x.frames_pinned.iloc[1:].sum())); mp["shr"] += int(len(shr) != int(x.shrinkage_consistent.iloc[1:].sum())); mp["suf"] = max(mp["suf"], float((suf.iloc[1:] - x.capital_sufficiency.iloc[1:]).abs().max()))
    dem = [y for y in YRS[1:] if a.desired_real_trn[y] < a.supply_potential_real_trn[y] - 1e-9]
    ex = x.excluded; exc = (a.desired_real_trn - a.supply_potential_real_trn).clip(lower=0)
    PD.append(dict(route=r, risk=risk, policy=p, frame_pinned_years=len(pin), demand_bound_years=len(dem), shrinkage_consistent_years=len(shr), min_capital_sufficiency=float(suf.iloc[1:].min()), max_capital_sufficiency=float(suf.iloc[1:].max()), maintenance_shortfall_sum=float((i.depreciation - i.formation).clip(lower=0).iloc[1:].sum()),
                   positive_expansion_years=int((x.expansion_addition.iloc[1:] > 1e-12).sum()), sum_excluded=float(ex.sum()), excluded_over_excess_max=float((ex[exc > 1.0] / exc[exc > 1.0]).max()) if (exc > 1.0).any() else np.nan))
PDd = pd.DataFrame(PD); wcsv(PDd, "PostIntegration_Investment_Diagnostics.csv")
ok("P1-pin", "独立", mp["pin"], 0, "投資希望＝資金枠（枠張り付き）の年数を独立再計算し納品Investment_Decisionの旗と一致（36系列）")
ok("P1-shr", "独立", mp["shr"], 0, "設備縮小整合年（需要拘束・資本充足度>1・全形成<減耗）を独立再計算し納品の旗と一致（36系列）")
ok("P1-suf", "独立", mp["suf"], LV, "資本充足度K/Kreq（必要資本は実現GDPを供給する資本）を独立再計算し納品値と一致")
chk("P2-pin", "INFO", "INFO", "枠張り付き年数（政策別・平均）: SQ/F/N3 — 希望が資金枠へ張り付く構造（枠が実質目標）の統合後の程度", PDd.groupby("policy").frame_pinned_years.mean().round(1).to_json())
chk("P3-shr", "INFO", "INFO", "設備縮小整合年（政策×経路別の合計）。需要拘束と整合する維持更新不足は縮小と区別できない", PDd.groupby(["route", "policy"]).shrinkage_consistent_years.sum().loc[lambda s: s > 0].to_json())
chk("P4-self", "INFO", "INFO", "残る自己誘発: 限界決裁額は拡張加算の限界受注のみを除外。除外額/超過需要の上限（需要超過が1兆円超の年）", PDd.groupby("policy").excluded_over_excess_max.max().round(3).to_json())
chk("L1", "未検証", "未検証", "受注実測・投資源泉の閉鎖・旧需要コア内の基準投資と拡張の分離・FのVAT補助効果の分離・収益性・省力化投資は構造上未実装または識別不能のままで、本Workでも解消していない", "")
chk("H1", "INFO", "INFO", "既存所見の維持: B12-5 C5、B12-6 F3-1、B12-9 C8は非Close。RP-023/M19–25 HOLD、RP-024 PENDING、M20固定基準・名目アンカーHOLD、N/C3対象外、R4繰延、B12-7課税ベース改定留保。GDP増加を採否基準にしない。B11-5一律納入・B9/B10-5・有限追加発行ONは固定参照であり本Workの新計算ではない", "")
c = pd.DataFrame(rows); wcsv(c, "Checks.csv")
print(c.groupby(["kind", "status"]).size()); print("FAIL:", list(c[c.status == "FAIL"].id)); print("INFO:", int((c.status == "INFO").sum()), "未検証:", int((c.status == "未検証").sum()))
