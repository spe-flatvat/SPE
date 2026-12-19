"""B12-8 独立検算・企業投資判断構造精査（自作コード。納品済みRun_Investment/Analyze_Investment/Investment_Signalは読み込まない）。
使い方: python3 -I Check.py <入力ルート> <出力ディレクトリ>
入力ルート配下のリンク: T(B12-8納品原本) ON1,OFF1,ON2,OFF2(固定ランナー再実行の作業木) REGEN(固定Analyze再生成出力) B126(B12-6固定成果) REPO(固定Commitの局所クローン)
事前宣言の許容: 水準1e-6、指数・比1e-9、バイトは完全一致、報告の4桁丸め値との照合±0.00051。静的算術・模式試験は動学実証と区別して別計上(INFO)。事後に許容を緩めない。"""
import sys, os, json, hashlib, subprocess
import numpy as np, pandas as pd

ROOT, OUT = sys.argv[1], sys.argv[2]
P = lambda *a: os.path.join(ROOT, *a)
os.makedirs(OUT, exist_ok=True)
LV, IX, RND4 = 1e-6, 1e-9, 0.00051
POLS = ("SQ", "F", "N3"); YRS = list(range(2026, 2056))
JOB = "B113_reallocation__C_NEGATIVE_M05"; TAG = JOB + "__BACKGROUND.csv"
CAPSH, DELTA = 0.2576219467189541, 0.07790225103535901
rows = []
def chk(cid, kind, status, desc, detail=""): rows.append(dict(id=cid, kind=kind, status=status, desc=desc, detail=detail))
def ok(cid, kind, val, tol, desc, extra=""): chk(cid, kind, "PASS" if val <= tol else "FAIL", desc, f"max={val:.3g} tol={tol:g} {extra}".strip())
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def pol(df, p): return df[df.policy == p].sort_values("year").set_index("year")

# 自前の信号式（B12-8の新信号と旧信号）
def new_signal(sg, og, u): return max(0., min(sg, og, u) - max(0., 1. - u))
def old_signal(og, u, y, d): return max(0., min(og, u), 1. - y / d)

# ================= R: 再現 =================
rep = []
def cmp_files(label, a, b):
    ea, eb = os.path.exists(a), os.path.exists(b)
    same = ea and eb and os.path.getsize(a) == os.path.getsize(b) and sha(a) == sha(b)
    rep.append(dict(label=label, a=a.replace(ROOT, "<ROOT>"), b=b.replace(ROOT, "<ROOT>"), same_bytes=same, size_a=os.path.getsize(a) if ea else "", size_b=os.path.getsize(b) if eb else "", sha_a=sha(a) if ea else "", sha_b=sha(b) if eb else ""))
    return same
SUF = ("Annual_BASE.csv", "Fiscal_BASE.csv", "Annual_VAT_OFF.csv", "VAT_Trace.csv", "Validation.json", "Schedule.json", "Dependencies.json")
NAT = lambda v, n: P(v, "native", JOB, n)
for m in ("ON", "OFF"):
    s1 = [cmp_files(f"{m} 実行1 {n}", NAT(m + "1", n), P("T", f"{m}_Native_{n}")) for n in SUF]
    chk(f"R-{m}1", "再現", "PASS" if all(s1) else "FAIL", f"固定ランナー再実行({m}): native 7原本が納品原本と実バイト一致", f"{sum(s1)}/{len(s1)}")
    s2 = [cmp_files(f"{m} 実行1 vs 実行2 {n}", NAT(m + "1", n), NAT(m + "2", n)) for n in SUF + ("Social_Contributions.csv", "Cash_Sources_BASE.csv")]
    chk(f"R-{m}2", "再現", "PASS" if all(s2) else "FAIL", f"{m}: 2回の独立実行で9原本が実バイト一致（決定的）", f"{sum(s2)}/{len(s2)}")
    chk(f"R-PATCH-{m}", "再現", "PASS" if cmp_files(f"{m} Patches", P(m + "1", "Patches.json"), P("T", f"{m}_Patches.json")) else "FAIL", f"{m}: 固定ランナーのパッチ一覧が納品原本と実バイト一致")
pon, poff = json.load(open(P("ON1", "Patches.json"))), json.load(open(P("OFF1", "Patches.json")))
new = [x for x in pon if x not in poff]
chk("R-PATCHDIFF", "再現", "PASS" if len(pon) == len(poff) + 2 and [x for x in pon if x in poff] == poff and len(new) == 2 and "realized_expansion" in new[1][1] and new[1][0].lstrip().startswith("expansion=max(0.,min(orders_growth,utilization)") else "FAIL",
    "ON−OFFのパッチ差が『拡張信号の1行置換と信号関数の取込』の2項目のみ（独立に差分を取得）", f"ON={len(pon)} OFF={len(poff)} 差={len(new)}")
regen = sorted(f for f in os.listdir(P("REGEN")) if os.path.isfile(P("REGEN", f)))
m_ = [cmp_files(f"regenerated {f}", P("REGEN", f), P("T", f)) for f in regen if os.path.exists(P("T", f))]
chk("R-REGEN", "再現", "PASS" if all(m_) and len(m_) == len(regen) else "FAIL", "固定Analyze_Investment再実行の出力が納品原本と実バイト一致", f"{sum(m_)}/{len(m_)}（出力{len(regen)}）")
ver = json.load(open(P("T", "Verification.json")))
chk("R-VER", "再現", "PASS" if ver["failures"] == 0 and ver["target_ON"] == 90 and ver["representative_OFF_N3"] == 30 and ver["OFF_required_BASE_SQ_F"] == 60 and ver["ON_VAT_OFF"] == 90 and ver["OFF_VAT_OFF"] == 90 and ver["focused_checks"] == 3386 else "FAIL", "納品Verification.json: ON 90年次・OFF代表N3 30年次(＋必須BASE SQ/F 60年次)・VAT_OFF各90年次・追加3,386件・失敗0", json.dumps({k: v for k, v in ver.items() if k != "byte_identical_OFF"}))
files = sorted(os.listdir(P("T")))
sums = dict((l.split("  ")[1].strip(), l.split("  ")[0]) for l in open(P("T", "SHA256SUMS.txt")).read().splitlines() if l.strip())
man = pd.read_csv(P("T", "Manifest.csv"))
badS = [f for f in sums if sha(P("T", f)) != sums[f]]; badM = [r.path for r in man.itertuples() if sha(P("T", r.path)) != r.sha256 or os.path.getsize(P("T", r.path)) != r.bytes]
chk("R-CUSTODY", "再現", "PASS" if len(files) == 38 and not badS and not badM and set(files) - set(sums) == {"SHA256SUMS.txt"} and set(files) - set(man.path) == {"Manifest.csv", "SHA256SUMS.txt"} else "FAIL",
    "納品38原本のSHA-256・サイズを SHA256SUMS(Manifest含む・自身除く)とManifest(自身とSHA256SUMS除く)で独立に実バイト照合", f"files={len(files)} sums={len(sums)} manifest={len(man)} bad_sums={badS} bad_manifest={badM}")
rc = pd.read_csv(P("T", "Source_Receipts.csv")); badr = []
for r in rc.itertuples():
    o = subprocess.run(["/usr/bin/git", "-C", P("REPO"), "show", f"{r.commit}:{r.path}"], capture_output=True)
    if o.returncode or hashlib.sha256(o.stdout).hexdigest() != r.sha256 or len(o.stdout) != r.bytes: badr.append(r.path)
chk("R-SRC", "再現", "PASS" if not badr else "FAIL", "Source_Receipts.csv の固定入力(B12-8依頼書・B12-6固定成果・Claude B12-6検算)を固定Commitから git show で独立照合", f"{len(rc)}件 不一致={badr}")
b6 = [cmp_files(f"OFF native vs B12-6 ON {n}", NAT("OFF1", n), P("B126", f"ON_Native_{n}")) for n in ("Annual_BASE.csv", "Annual_VAT_OFF.csv", "Fiscal_BASE.csv", "VAT_Trace.csv")]
chk("R-OFF=B126", "再現", "PASS" if all(b6) else "FAIL", "B12-8 OFF(拡張信号のみ既存仕様)の4台帳が、B12-6固定ONと実バイト一致（OFFは既存仕様への完全復帰）", f"{sum(b6)}/4")
for m in ("ON", "OFF"):
    aux = pd.read_csv(NAT(m + "1", "Annual_VAT_OFF.csv"))
    chk(f"INT-{m}", "再現（内部評価・別計上）", "PASS" if len(aux) == 90 and aux.resolution_converged.astype(str).eq("True").all() and aux.b5_b125_earned_core.notna().all() and (aux.b5_b10_technology == 1).all() else "FAIL",
        f"{m} 内部VAT_OFF補助90年次: 全収束・共通所得構造・技術0%適用", f"rows={len(aux)}")

# ================= データ読込 =================
RAW = {}; ANN = {}; INV = {}; FIS = {}
for m in ("ON", "OFF"):
    RAW[m] = {ph: pd.read_csv(NAT(m + "1", f"Annual_{ph}.csv")) for ph in ("BASE", "VAT_OFF")}
    ANN[m] = pd.read_csv(P(m + "1", "checked", "Annual", TAG)); INV[m] = pd.read_csv(P(m + "1", "checked", "Investment", TAG)); FIS[m] = pd.read_csv(NAT(m + "1", "Fiscal_BASE.csv"))
def raw(m, p, ph="BASE"): return pol(RAW[m][ph], p)
def ann(m, p): return pol(ANN[m], p)
def inv(m, p): return pol(INV[m], p)

# ================= S: 拡張信号・投資判断連鎖の独立再計算 =================
DEC = []; mx = {k: 0. for k in ("util", "sg", "og", "sig", "prev", "weak", "wprev", "wanted", "auth", "fin", "skill", "tech", "gdp", "cap", "alloc", "price")}
for m in ("ON", "OFF"):
    for ph in ("BASE", "VAT_OFF"):
        for p in POLS:
            r = raw(m, p, ph); sh = [0., 0.]; wh = [0., 0.]; ls = lo = 580.
            for y in YRS:
                gdp, des, cap = r.real_gdp_trn[y], r.desired_real_trn[y], r.supply_potential_real_trn[y]
                u = gdp / cap; sg = gdp / ls - 1.; og = des / lo - 1.
                sig = new_signal(sg, og, u) if m == "ON" else old_signal(og, u, gdp, des)
                weak = min(max(0., 1. - u), max(0., -og, -sg))
                prev, wprev = min(sh[-2:]), min(wh[-2:])
                mx["util"] = max(mx["util"], abs(r.b5_b102_utilization[y] - u)); mx["sg"] = max(mx["sg"], abs(r.b5_b102_sales_growth[y] - sg)); mx["og"] = max(mx["og"], abs(r.b5_b102_order_growth[y] - og))
                mx["sig"] = max(mx["sig"], abs(r.b5_b102_current_expansion[y] - sig)); mx["prev"] = max(mx["prev"], abs(r.b5_b10_prevailing_expansion[y] - prev))
                mx["weak"] = max(mx["weak"], abs(r.b5_b102_current_weakness[y] - weak)); mx["wprev"] = max(mx["wprev"], abs(r.b5_b10_prevailing_weakness[y] - wprev))
                fin = 0. if y == 2026 else CAPSH * ls
                wanted = fin * (1 - 0.10 - min(0.35, 2 * wprev) + min(0.10, 2 * prev)) if y > 2026 else 0.
                mx["fin"] = max(mx["fin"], abs(r.b5_b10_ordinary_finance[y] - fin)); mx["wanted"] = max(mx["wanted"], abs(r.b5_b10_ordinary_wanted[y] - wanted))
                mx["auth"] = max(mx["auth"], abs(r.b5_b10_ordinary_authorized[y] - min(r.b5_b10_ordinary_funding_cap[y], r.b5_b10_ordinary_wanted[y])) if y > 2026 else 0.)
                mx["skill"] = max(mx["skill"], abs(r.b5_b10_skill_factor[y] - (1 - min(0.005, 0.10 * wprev))))
                mx["tech"] = max(mx["tech"], abs(r.b5_b10_technology[y] - 1)); mx["gdp"] = max(mx["gdp"], abs(gdp - min(cap, des)))
                if (m, ph) == ("ON", "BASE"):
                    DEC.append(dict(policy=p, year=y, sales_growth=sg, order_proxy_growth=og, utilization=u, slack=max(0., 1 - u), new_signal=sig, old_signal=old_signal(og, u, gdp, des), unmet_order_ratio=1 - gdp / des,
                                    binding=("ANCHOR" if y == 2026 else "DEMAND" if des < cap - 1e-9 else "SUPPLY"), min_term=min(sg, og, u), weak=weak, persistent_new=prev, persistent_weak=wprev,
                                    neutral=0.9 * fin, weakness_deduction=fin * min(0.35, 2 * wprev), expansion_add=fin * min(0.10, 2 * prev), wanted=wanted, authorized=r.b5_b10_ordinary_authorized[y]))
                ls, lo = gdp, des; sh.append(sig); wh.append(weak)
for k, d in (("util", "稼働率＝実現GDP/供給能力"), ("sg", "売上(実現GDP)伸び"), ("og", "受注代理(希望需要)伸び"), ("sig", "当年の拡張信号（ON＝新信号 max(0,min(売上伸び,受注代理伸び,稼働率)−非稼働率)、OFF＝旧信号 max(0,min(受注代理伸び,稼働率),1−実現GDP/希望需要)）"),
             ("prev", "拡張の直前2年最小値"), ("weak", "弱化指標（両モードで不変）"), ("wprev", "弱化の直前2年最小値"), ("fin", "資金枠＝0.2576219×前年GDP"), ("wanted", "通常投資希望＝枠×(1−0.10−min(0.35,2×弱化)＋min(0.10,2×拡張))"),
             ("auth", "決裁＝min(資金上限,希望)"), ("skill", "技能係数＝1−min(0.005,0.10×弱化)"), ("tech", "技術指数＝1"), ("gdp", "実現GDP＝min(希望需要,供給能力)")):
    ok("S-" + k, "独立", mx[k], LV if k in ("fin", "wanted", "auth", "gdp") else IX * 10, "ON・OFF×BASE/内部VAT_OFF×3政策×30年（計360年次）: " + d)
DEC = pd.DataFrame(DEC); DEC.to_csv(os.path.join(OUT, "Signal_Zero_Decomposition.csv"), index=False)
# 信号は旧・新の同時発生/排他
bad = 0
for m in ("ON", "OFF"):
    for p in POLS:
        r = raw(m, p); bad += int(((r.b5_b102_current_expansion > 1e-12) & (r.b5_b102_current_weakness > 1e-12)).sum())
chk("S-excl", "独立", "PASS" if bad == 0 else "FAIL", "拡張信号と弱化が同年に同時に正にならない（ON・OFF×3政策×30年）", f"同時正年数={bad}")
# 他の連鎖（資本・配分・消費・価格・アンカー）
mc = {"cap": 0., "price": 0., "alloc": 0., "cons": 0.}
for m in ("ON",):
    for p in POLS:
        r = raw(m, p); a = ann(m, p); i = inv(m, p)
        for y in YRS[1:]:
            mc["cap"] = max(mc["cap"], abs(i.capital_close[y] - (i.capital_open[y] - i.depreciation[y] - i.damage[y] + i.formation[y] + i.repair[y])))
            mc["price"] = max(mc["price"], abs(r.nominal_gdp_trn[y] - r.real_gdp_trn[y] * r.implicit_gdp_deflator[y]))
            mc["cons"] = max(mc["cons"], abs(a.consumption_real_trn[y] - (r.b5_b125_realized[y] if "b5_b125_realized" in r else a.consumption_real_trn[y])))
for k, d in (("cap", "資本恒等式 K＝期首−減耗−損傷＋形成＋修復"), ("price", "名目GDP＝実質GDP×デフレーター"), ("cons", "配分後消費＝共通構造の実現消費")):
    ok("S2-" + k, "独立", mc[k], LV, "ON 3政策×29年: " + d)
anch = max(abs(raw(m, p).real_gdp_trn[2026] - 580) + abs(raw(m, p).nominal_gdp_trn[2026] - 600) + abs(ann(m, p).consumption_real_trn[2026] - 348) for m in ("ON", "OFF") for p in POLS)
ok("S2-anchor", "独立", anch, LV, "2026年アンカー（実質GDP580・名目GDP600・消費348）6系列")
# 更新優先配分の再計算
def allocate(output, fill, available, ordinary, wear, incr, work):
    delivered = available * fill; dord = min(available, ordinary) * fill
    room = max(0., output - delivered - work); donor = min(max(0., incr) * fill, room)
    return min(donor, max(0., min(available, ordinary) - dord), max(0., wear - delivered))
ma = 0.
for m in ("ON", "OFF"):
    for p in POLS:
        r = raw(m, p); i = inv(m, p)
        for y in YRS[1:]:
            ordv = max(0., i.ordinary_authorized[y] - i.displaced[y]); wear = DELTA * i.capital_open[y]
            ma = max(ma, abs(allocate(r.real_gdp_trn[y], i.delivery_ratio[y], i.available_orders[y], ordv, wear, i.consumption_increment[y], i.allocation_protected_work[y]) - i.allocation_transfer[y]))
ok("S2-alloc", "独立", ma, LV, "更新優先振替を独立実装した式で全29年×6系列再計算（B12-6検算の式を再利用）")
chk("S2-novel", "INFO", "INFO", "新規の資金・強制投資・追加振替の不在: 決裁＝min(上限,希望)の再計算(S-auth)と、振替＝配分式の再計算(S2-alloc)が全年一致し、他の経路が無いことを間接確認", "")

# ================= Z: 新信号が全年ゼロとなる理由の分解 =================
Z = []
for p, g in DEC.groupby("policy"):
    g = g[g.year >= 2027]
    which = g.apply(lambda r: min(("sales", r.sales_growth), ("orders", r.order_proxy_growth), ("util", r.utilization), key=lambda t: t[1])[0], axis=1)
    Z.append(dict(policy=p, years=len(g), new_signal_pos_years=int((g.new_signal > 1e-12).sum()), persistent_pos_years=int((g.persistent_new > 1e-12).sum()), old_signal_pos_years=int((g.old_signal > 1e-12).sum()),
                  sales_growth_pos_years=int((g.sales_growth > 0).sum()), orders_growth_pos_years=int((g.order_proxy_growth > 0).sum()), both_growth_pos_years=int(((g.sales_growth > 0) & (g.order_proxy_growth > 0)).sum()),
                  slack_pos_years=int((g.slack > 1e-9).sum()), min_term_is_sales=int((which == "sales").sum()), min_term_is_orders=int((which == "orders").sum()), min_term_is_util=int((which == "util").sum()),
                  max_sales_growth=g.sales_growth.max(), max_orders_growth=g.order_proxy_growth.max(), mean_unmet_order_ratio_supply_years=g[g.binding == "SUPPLY"].unmet_order_ratio.mean(),
                  supply_years=int((g.binding == "SUPPLY").sum()), demand_years=int((g.binding == "DEMAND").sum()),
                  signal_if_orders_only=int(((np.maximum(0, np.minimum(g.order_proxy_growth, g.utilization) - g.slack)) > 1e-12).sum())))
Z = pd.DataFrame(Z); Z.to_csv(os.path.join(OUT, "Signal_Zero_Summary.csv"), index=False)
chk("Z1", "独立", "PASS" if (Z.new_signal_pos_years == 0).all() and (Z.persistent_pos_years == 0).all() else "FAIL", "新信号（単年・持続=直前2年最小）が3政策×29年で正の年ゼロ（報告の主要所見）", Z[["policy", "new_signal_pos_years", "persistent_pos_years"]].to_json(orient="records"))
chk("Z2", "INFO", "INFO", "同一状態で旧信号が反応する年数（単年。持続=直前2年最小で数えるとSQ24/F27/N3 7: C3）", Z[["policy", "old_signal_pos_years"]].to_json(orient="records"))
chk("Z3", "INFO", "INFO", "新信号が全年ゼロとなる拘束項: 売上(実現GDP)伸びが正の年数・受注代理伸びが正の年数・両方正の年数。SQ/Fは売上伸びが全29年で負（供給拘束下で資本が減り供給能力が縮小）、N3は売上伸びが正の年が1年のみ", Z[["policy", "sales_growth_pos_years", "orders_growth_pos_years", "both_growth_pos_years", "slack_pos_years", "max_sales_growth", "max_orders_growth"]].round(5).to_json(orient="records"))
chk("Z4", "INFO", "INFO", "各年の最小項がどの項か（売上伸び／受注代理伸び／稼働率）", Z[["policy", "min_term_is_sales", "min_term_is_orders", "min_term_is_util"]].to_json(orient="records"))
chk("Z5", "INFO", "INFO", "受注代理伸びだけを使った場合に信号が正になる年数（参考の静的集計。新規ランではない）", Z[["policy", "signal_if_orders_only"]].to_json(orient="records"))
chk("Z6", "INFO", "INFO", "供給拘束年の未充足受注比率（1−実現GDP/希望需要）の平均＝旧信号が反応した量。新信号はこの水準（持続的受注超過の大きさ）を見ない", Z[["policy", "supply_years", "mean_unmet_order_ratio_supply_years"]].round(4).to_json(orient="records"))
# 売上停滞の識別（供給限界 vs 需要不足）
cls = []
for _, r in DEC.iterrows():
    if r.year == 2026: continue
    if r.binding == "SUPPLY": c = "供給限界(稼働率1・受注超過)" + ("・売上減" if r.sales_growth < -1e-12 else "・売上増")
    else: c = "需要不足(稼働率<1・売上=受注)" + ("・売上減" if r.sales_growth < -1e-12 else "・売上増")
    cls.append(dict(policy=r.policy, year=r.year, state=c, binding=r.binding, sales_growth=r.sales_growth, utilization=r.utilization, unmet_order_ratio=r.unmet_order_ratio))
CL = pd.DataFrame(cls); CL.to_csv(os.path.join(OUT, "Stagnation_Classification.csv"), index=False)
cc = CL.groupby(["policy", "state"]).size().unstack(fill_value=0)
chk("Z7", "INFO", "INFO", "売上停滞・減少の識別（供給限界／需要不足）。稼働率=1かつ受注>実現GDPなら供給限界、稼働率<1なら需要不足と判定（受注実測は無く、希望需要を受注の代理とする点に限る）", cc.to_json(force_ascii=False))
# 模式試験（静的算術。動学実証ではない）
tests = [("持続的受注超過・供給が年2%拡大", (.02, .03, 1.)), ("持続的受注超過・供給が縮小", (-.003, .03, 1.)), ("受注超過が水準で恒常(伸び0)", (0., 0., 1.)), ("需要拡大・設備余剰(稼働率0.95)", (.08, .09, .95)), ("需要拡大・設備余剰が大(稼働率0.90)", (.05, .06, .90)),
         ("一時ショック(受注のみ急増)", (0., .12, 1.)), ("売上のみ増加", (.03, 0., 1.)), ("需要不足(売上・受注減)", (-.02, -.03, .95))]
ST = []
for nm, (sg, og, u) in tests:
    s = new_signal(sg, og, u); ST.append(dict(case=nm, sales_growth=sg, orders_growth=og, utilization=u, new_signal=s, old_signal_equiv=max(0., min(og, u)), two_year_persistent_if_repeated=s, expansion_rate_if_repeated=min(0.10, 2 * s)))
ST = pd.DataFrame(ST); ST.to_csv(os.path.join(OUT, "Signal_Static_Arithmetic.csv"), index=False)
dpat = pd.read_csv(P("T", "Checks.csv")).set_index("check")
okp = abs(new_signal(.07, .08, .99) - .06) + abs(new_signal(.09, .03, 1.) - .03) + abs(new_signal(.03, .09, 1.) - .03) + abs(new_signal(.03, .04, .90)) + abs(new_signal(.05, -.01, 1.)) + abs(new_signal(0., 0., 1.))
ok("Z8", "独立", okp, IX, "固定模式試験（納品Checks.csvのpattern_*）の期待値6件を自前の信号式で再現（静的算術）")
chk("Z9", "INFO", "INFO", "【静的算術。動学実証ではない】持続的受注超過に対する新信号の挙動: 供給が拡大し売上と受注が共に伸びれば正（例: 売上+2%・受注+3%→信号0.02、2年持続で拡張率0.04）、受注超過が水準で恒常(伸び0)や供給縮小では0。受注超過の『水準』には反応しない", ST.round(4).to_json(orient="records", force_ascii=False))


# 供給能力の変化の要因分解（売上停滞の原因: 資本・労働・技能）
GR = []
for m in ("OFF", "ON"):
    for p in POLS:
        r = raw(m, p); i = inv(m, p); cap = r.supply_potential_real_trn
        for y in YRS[2:]:
            GR.append(dict(mode=m, policy=p, year=y, dln_capacity=np.log(cap[y] / cap[y - 1]), capital_term=0.35 * np.log(i.capital_open[y] / i.capital_open[y - 1]), labor_term=0.65 * np.log(i.labor_index[y] / i.labor_index[y - 1]), dln_gdp=np.log(r.real_gdp_trn[y] / r.real_gdp_trn[y - 1])))
GR = pd.DataFrame(GR); GR.to_csv(os.path.join(OUT, "Capacity_Growth_Decomposition.csv"), index=False)
ok("Z10a", "独立", float((GR.dln_capacity - GR.capital_term - GR.labor_term).abs().max()), 1e-9 * 10, "供給能力の対数変化＝0.35×Δln資本＋0.65×Δln労働指数（技術=1・攪乱共通）を全系列で再計算")
gs = GR[GR["mode"] == "ON"].groupby("policy")[["dln_capacity", "capital_term", "labor_term"]].mean()
chk("Z10", "INFO", "INFO", "売上(供給拘束下の実現GDP)が伸びない構造的理由: 技術0%の下で供給能力の年平均変化に対する資本項と労働項の寄与（労働指数は外生の減少経路）。新信号が売上伸びで拡張を判断する限り、労働減少が続く経路では拡張信号は構造的に立ちにくい", gs.round(5).to_json())

# ================= M: 維持更新必要量と投資希望の接続 =================
M = []
for p in POLS:
    for m in ("OFF", "ON"):
        r = raw(m, p); i = inv(m, p)
        for y in YRS[1:]:
            fin = r.b5_b10_ordinary_finance[y]; neutral = 0.9 * fin; dep = i.depreciation[y]; wantd = r.b5_b10_ordinary_wanted[y]; auth = r.b5_b10_ordinary_authorized[y]; dlv = r.b5_b10_ordinary_preallocation_delivered[y]; tr = i.allocation_transfer[y]; form = i.formation[y]
            M.append(dict(mode="B12-6基準(OFF)" if m == "OFF" else "B12-8新信号(ON)", policy=p, year=y, binding=ann(m, p).binding[y], funding_envelope=fin, neutral_wanted=neutral, maintenance_need=dep, neutral_minus_need=neutral - dep, wanted=wantd, authorized=auth,
                          unfunded=wantd - auth, ordinary_delivered=dlv, transfer=tr, other_formation=form - dlv - tr, total_formation=form, total_formation_gap=max(0., dep - form), fill=r.b5_b10_delivery_ratio[y],
                          capital_close=i.capital_close[y], capital_to_gdp=i.capital_close[y] / r.real_gdp_trn[y]))
M = pd.DataFrame(M); M.to_csv(os.path.join(OUT, "Maintenance_vs_Investment_Decomposition.csv"), index=False)
chk("M1", "独立", "PASS" if (M.unfunded.abs() < 1e-9).all() else "FAIL", "資金枠は全年・全系列で非拘束（希望−決裁＝0）。投資希望不足と資金枠制約は区別され、実際に効くのは希望（中立0.90×枠）と納入率", f"最大|希望−決裁|={M.unfunded.abs().max():.2e}")
ok("M2", "独立", float((M.total_formation - M.ordinary_delivered - M.transfer - M.other_formation).abs().max()), LV, "全形成＝通常納入＋振替＋その他（政策投資等・用途未識別）の分解恒等式（定義上の残差。経済勘定の閉鎖ではない）")
s = M.groupby(["mode", "policy"]).apply(lambda g: pd.Series(dict(years_neutral_below_need=int((g.neutral_minus_need < 0).sum()), years_total_formation_below_need=int((g.total_formation_gap > 1e-9).sum()), mean_fill_supply=g[g.binding == "SUPPLY"].fill.mean(),
                                                                  cum_formation_over_cum_need=g.total_formation.sum() / g.maintenance_need.sum(), cap_to_gdp_2055=g.capital_to_gdp.iloc[-1], cap_to_gdp_2027=g.capital_to_gdp.iloc[0])), include_groups=False).reset_index()
s["static_equilibrium_capital_to_gdp_supply"] = 0.9 * CAPSH * s.mean_fill_supply / DELTA
s.to_csv(os.path.join(OUT, "Maintenance_Summary.csv"), index=False)
chk("M3", "INFO", "INFO", "維持更新必要量(減耗)に対する中立希望(0.90×枠)・全形成の関係（年数・累積比・資本/GDP）。中立希望は枠（前年GDPの0.2576）に比例し、減耗は資本ストック(0.0779×K)に比例するため、両者は直接つながらない（資本/GDPが約2.98を超えると中立希望<減耗）", s.round(4).to_json(orient="records", force_ascii=False))
chk("M4", "INFO", "INFO", "【静的算術。動学実証ではない】拡張・弱化・振替がゼロで納入率fillのとき、資本/GDPの静的均衡＝0.9×0.2576×fill/0.0779（fill=1で約2.98）。供給拘束期の平均納入率(0.94-0.96)では約2.80-2.87で初期値2.84と同水準。実際の2055年資本/GDPは3.2-3.4でこれを上回り、資本はGDP(枠)に比べ過大な側にあるため中立希望<減耗の年が多い。つまり形成不足の一部は『労働減少でGDPが縮む中で資本が枠の均衡水準へ調整する過程』であり、維持更新必要量への機械的接続は資本深化を固定する設計判断を伴う", s[["mode", "policy", "mean_fill_supply", "static_equilibrium_capital_to_gdp_supply", "cap_to_gdp_2027", "cap_to_gdp_2055"]].round(4).to_json(orient="records", force_ascii=False))
ft = M.groupby(["mode", "policy"]).apply(lambda g: pd.Series(dict(years=len(g), neutral_below_need_but_envelope_covers=int(((g.neutral_wanted < g.maintenance_need) & (g.funding_envelope >= g.maintenance_need)).sum()), envelope_below_need=int((g.funding_envelope < g.maintenance_need).sum()),
                                                                  max_shortfall_neutral_vs_need=float((g.maintenance_need - g.neutral_wanted).clip(lower=0).max()), mean_envelope_margin_over_need=float((g.funding_envelope - g.maintenance_need).mean()))), include_groups=False).reset_index()
ft.to_csv(os.path.join(OUT, "Maintenance_Feasibility_Static.csv"), index=False)
chk("M6", "INFO", "INFO", "【静的算術。新規資金供給を前提としない】中立希望が減耗を下回る年のうち、既存の資金枠(前年GDP×0.2576)内で減耗を賄える年数と、資金枠自体が減耗を下回る年数。維持更新必要量への接続を資金枠の範囲内で行えるかの可否", ft.round(3).to_json(orient="records", force_ascii=False))
chk("M5", "INFO", "INFO", "用途・資金源の識別限界: 通常投資の使途（更新/拡張/在庫等）と資金源は固定台帳に細分類が無く、『その他の形成』は政策投資等として未識別。形成と減耗の差を経済勘定の閉鎖とは扱わない", "")

# ================= C: 報告表・本文の独立再集計とB12-6との比較 =================
def at(m, p, c, y=2055, src="ann"): return {"ann": ann, "inv": inv, "raw": raw}[src](m, p)[c][y]
def cum(m, p, c, src="ann"): return {"ann": ann, "inv": inv}[src](m, p)[c].sum()
def firstd(m, p): b = ann(m, p).binding; d = [y for y in b.index if b[y] == "DEMAND"]; return (d[0] if d else None), len(d)
exp = {"SQ": ("2052年→期間内なし", "4→0", "99.2112→100.0000", "500.1881→496.5374", "115.8323→116.4407", "1,637.5020→1,573.5095", "16,383.6880→16,230.7318", "0.997635→0.980165"),
       "F": ("期間内なし→期間内なし", "0→0", "100.0000→100.0000", "512.0275→501.4146", "124.8984→119.8524", "1,696.3286→1,602.4812", "16,460.7759→16,290.9949", "1.013023→0.988108"),
       "N3": ("2035年→2035年", "21→21", "90.9263→91.0856", "445.0658→444.6481", "104.3200→104.2477", "1,499.9530→1,489.8174", "15,565.1606→15,540.2328", "0.960332→0.956987")}
bad = []
for p in POLS:
    f0, n0 = firstd("OFF", p); f1, n1 = firstd("ON", p)
    u0 = (raw("OFF", p).real_gdp_trn / raw("OFF", p).supply_potential_real_trn).min(); u1 = (raw("ON", p).real_gdp_trn / raw("ON", p).supply_potential_real_trn).min()
    f = lambda x: f"{x:,.4f}"
    got = (f"{f0 or '期間内なし'}{'年' if f0 else ''}→{f1 or '期間内なし'}{'年' if f1 else ''}", f"{n0}→{n1}", f"{u0*100:.4f}→{u1*100:.4f}", f"{f(at('OFF',p,'real_gdp_trn'))}→{f(at('ON',p,'real_gdp_trn'))}",
           f"{f(at('OFF',p,'formation',src='inv'))}→{f(at('ON',p,'formation',src='inv'))}", f"{f(at('OFF',p,'capital_close',src='inv'))}→{f(at('ON',p,'capital_close',src='inv'))}",
           f"{f(cum('OFF',p,'real_gdp_trn'))}→{f(cum('ON',p,'real_gdp_trn'))}", f"{inv('OFF',p).formation.sum()/inv('OFF',p).depreciation.sum():.6f}→{inv('ON',p).formation.sum()/inv('ON',p).depreciation.sum():.6f}")
    for a_, b_ in zip(got, exp[p]):
        if a_ != b_: bad.append((p, a_, b_))
chk("C1", "独立", "PASS" if not bad else "FAIL", "報告表（拘束初年・年数・最低稼働率・2055年GDP/形成/期末資本・30年累積GDP・累積形成/減耗）を独立再集計し4桁表示で全一致", f"不一致={bad}")
# 本文の個別数値
D = M.set_index(["mode", "policy", "year"]); nb, nn = "B12-6基準(OFF)", "B12-8新信号(ON)"
bad = []
def near(nm, x, e, tol=RND4):
    if abs(x - e) > tol: bad.append((nm, round(float(x), 4), e))
for y, e in ((2034, -7.0583), (2035, -3.9167), (2036, -0.9029)): near(f"N3形成差{y}", D.loc[(nn, "N3", y), "total_formation"] - D.loc[(nb, "N3", y), "total_formation"], e)
near("N3中立希望2055", D.loc[(nn, "N3", 2055), "neutral_wanted"], 103.7968); near("N3弱化控除2055", D.loc[(nn, "N3", 2055), "neutral_wanted"] - D.loc[(nn, "N3", 2055), "wanted"], 2.2971)
near("N3希望2055", D.loc[(nn, "N3", 2055), "wanted"], 101.4997); near("N3減耗2055", D.loc[(nn, "N3", 2055), "maintenance_need"], 117.0581)
near("N3通常納入のみの不足2055", D.loc[(nn, "N3", 2055), "maintenance_need"] - D.loc[(nn, "N3", 2055), "ordinary_delivered"] - D.loc[(nn, "N3", 2055), "transfer"], 15.5584)
near("N3全形成の不足2055", D.loc[(nn, "N3", 2055), "total_formation_gap"], 12.8104); near("SQ全形成不足2055", D.loc[(nn, "SQ", 2055), "total_formation_gap"], 6.6578); near("F全形成不足2055", D.loc[(nn, "F", 2055), "total_formation_gap"], 5.4056)
near("N3消費差", at("ON", "N3", "consumption_real_trn") - at("OFF", "N3", "consumption_real_trn"), -0.4136); near("N3家計資源差", at("ON", "N3", "household_real_resources") - at("OFF", "N3", "household_real_resources"), -0.8111)
near("N3 PB差", at("ON", "N3", "gg_pb") - at("OFF", "N3", "gg_pb"), 0.3021); near("F PB差", at("ON", "F", "gg_pb") - at("OFF", "F", "gg_pb"), -1.0615)
near("F未充当差", at("ON", "F", "central_uncovered_need") - at("OFF", "F", "central_uncovered_need"), 0.8457)
near("SQ形成差2055", D.loc[(nn, "SQ", 2055), "total_formation"] - D.loc[(nb, "SQ", 2055), "total_formation"], 0.6085); near("SQ期末資本差2055", D.loc[(nn, "SQ", 2055), "capital_close"] - D.loc[(nb, "SQ", 2055), "capital_close"], -63.9925)
chk("C2", "独立", "PASS" if not bad else "FAIL", "報告本文の個別数値（N3形成差2034-36、2055年の中立希望・弱化控除・希望・減耗・不足、SQ/F不足、N3消費・資源・PB、F PB・未充当、SQ形成・期末資本差）を再計算", f"不一致={bad}")
oldpos = {p: int((raw("OFF", p).b5_b10_prevailing_expansion.iloc[1:] > 1e-12).sum()) for p in POLS}; oldcap = {p: int((raw("OFF", p).b5_b10_prevailing_expansion.iloc[1:] >= 0.05 - 1e-12).sum()) for p in POLS}
chk("C3", "独立", "PASS" if oldpos == {"SQ": 24, "F": 27, "N3": 7} and oldcap == {"SQ": 13, "F": 19, "N3": 4} else "FAIL", "報告本文『旧対照で拡張加算が正だった年: SQ24/F27/N3 7、上限到達13/19/4年』を再集計", f"正={oldpos} 上限={oldcap}")
chk("C4", "独立", "PASS" if all(max(0., (raw("OFF", p).b5_b10_ordinary_wanted - raw("OFF", p).b5_b10_ordinary_authorized).max()) < 1e-9 and max(0., (raw("ON", p).b5_b10_ordinary_wanted - raw("ON", p).b5_b10_ordinary_authorized).max()) < 1e-9 for p in POLS) else "FAIL", "報告本文『代表90年次でも希望額が資金上限を超えた年はゼロ』（ON・OFF）", "")
# SQの需要拘束消失の識別
sq6, sq8 = raw("OFF", "SQ"), raw("ON", "SQ"); dd = []
for y in range(2052, 2056):
    dd.append(dict(year=y, binding_B126=ann("OFF", "SQ").binding[y], binding_B128=ann("ON", "SQ").binding[y], d_capacity=sq8.supply_potential_real_trn[y] - sq6.supply_potential_real_trn[y], d_desired=sq8.desired_real_trn[y] - sq6.desired_real_trn[y], d_gdp=sq8.real_gdp_trn[y] - sq6.real_gdp_trn[y],
                   utilization_B126=sq6.real_gdp_trn[y] / sq6.supply_potential_real_trn[y], utilization_B128=sq8.real_gdp_trn[y] / sq8.supply_potential_real_trn[y], d_capital_open=inv("ON", "SQ").capital_open[y] - inv("OFF", "SQ").capital_open[y]))
pd.DataFrame(dd).to_csv(os.path.join(OUT, "SQ_Demand_Binding_Disappearance.csv"), index=False)
dsq = pd.DataFrame(dd).set_index("year")
chk("C5", "独立", "PASS" if ann("ON", "SQ").binding.iloc[1:].eq("SUPPLY").all() and (dsq.d_capacity < 0).all() and (dsq.d_capital_open < 0).all() else "FAIL",
    "SQの需要拘束消失(2052〜)は、希望需要の増加ではなく供給能力の低下（資本が減り供給が希望需要を下回る）による: 2052-55年で供給能力差が負・期首資本差が負・全年供給拘束", dsq.round(3).to_json(force_ascii=False))
chk("C6", "INFO", "INFO", "SQの需要拘束消失は『見かけの改善』: 稼働率は100%に戻るが実質GDP・供給能力・期末資本はいずれもB12-6より低い（2055年 GDP −3.65、資本 −63.99）。経済構造として改善と解釈できない", f"2055 d_gdp={dsq.d_gdp[2055]:+.3f} d_cap={dsq.d_capacity[2055]:+.3f} d_desired={dsq.d_desired[2055]:+.3f}")
# 比較CSV（自前再構成）
cm = pd.read_csv(P("T", "Comparison.csv")); mcm = 0.; ncm = 0
for p in POLS:
    c = cm[cm.policy == p].set_index("year")
    for col, ref in (("real_gdp_trn", ann("ON", p).real_gdp_trn), ("consumption_real_trn", ann("ON", p).consumption_real_trn), ("gg_pb", ann("ON", p).gg_pb), ("capital_close", inv("ON", p).capital_close), ("formation", inv("ON", p).formation)):
        mcm = max(mcm, (c[col + "_ON"] - ref).abs().max()); ncm += len(ref)
ok("K1", "独立", mcm, LV, "Comparison.csv(ON列)を自前の台帳読取と照合", f"セル={ncm}")
idc = pd.read_csv(P("T", "Investment_Decisions.csv")); idc = idc[idc.phase == "BASE"]; mid = 0.; nid = 0
for p in POLS:
    g = idc[idc.policy == p].set_index("year")
    for col, ref in (("current_signal", DEC[DEC.policy == p].set_index("year").new_signal), ("old_signal_at_same_state", DEC[DEC.policy == p].set_index("year").old_signal), ("wanted", DEC[DEC.policy == p].set_index("year").wanted), ("neutral_wanted", DEC[DEC.policy == p].set_index("year").neutral)):
        mid = max(mid, (g[col] - ref).abs().max()); nid += len(ref)
ok("K2", "独立", mid, LV, "Investment_Decisions.csv(BASE 90行)の信号・旧信号・中立希望・希望を自前再計算と照合", f"セル={nid}")
# 政策横断2055と会計（B12-8 ON vs 基準）
X = []
for p in POLS:
    for c, src in (("real_gdp_trn", "ann"), ("consumption_real_trn", "ann"), ("household_real_resources", "ann"), ("gg_pb", "ann"), ("central_uncovered_need", "ann"), ("formation", "inv"), ("depreciation", "inv"), ("capital_close", "inv")):
        X.append(dict(policy=p, item=c, ON_minus_B126_2055=at("ON", p, c, src=src) - at("OFF", p, c, src=src), ON_minus_B126_cum=cum("ON", p, c, src) - cum("OFF", p, c, src)))
pd.DataFrame(X).to_csv(os.path.join(OUT, "Cross_Policy_B128_minus_B126.csv"), index=False)
chk("X1", "INFO", "INFO", "政策横断（2055年 B12-8−B12-6）: GDP・消費・家計資源・PB・形成・資本。差は新信号の直接効果ではなく、拡張信号の置換で旧信号の供給不足由来の拡張加算が除かれたことによる経路差（単独ショック因果ではない）", pd.DataFrame(X).pivot(index="item", columns="policy", values="ON_minus_B126_2055").round(3).to_json())
chk("X2", "INFO", "INFO", "FのVAT補助計算（内部VAT_OFFにも同一構造を適用）の効果は共通式・信号置換・パイロット整合化と分離できず留保（V4を維持）", "")
chk("L1", "未検証", "未検証", "需要拘束下で新信号が実際に正になる経路での動学（持続的受注超過に対する拡張反応・資本再生産・翌期供給）は、代表3経路で信号が全年ゼロのためネイティブ実計算では未観測。模式試験(Z9)は静的算術に限る。一般安定性・長期は未検証", "")
chk("H1", "INFO", "INFO", "既存所見の維持: B12-5 C5（報告表の丸め）とB12-6 F3-1（N3 2035年稼働率の転記差）はFinding Closeしない。本検算でB12-8報告の4桁表示は全一致(C1,C2)", "")
pd.DataFrame(rows).to_csv(os.path.join(OUT, "Checks.csv"), index=False); pd.DataFrame(rep).to_csv(os.path.join(OUT, "Reproduction_Comparison.csv"), index=False)
c = pd.DataFrame(rows); print(c.groupby(["kind", "status"]).size()); print("FAIL:", list(c[c.status == "FAIL"].id)); print("INFO:", int((c.status == "INFO").sum()), "未検証:", int((c.status == "未検証").sum()))
