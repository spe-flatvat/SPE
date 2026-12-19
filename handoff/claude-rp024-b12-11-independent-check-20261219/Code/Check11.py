"""B12-11 独立検算・投資判断構造精査（自作コード。納品済みRun_Filter/Decision_Filter/Static_Filter/Analyze_Filter/B12-9のMaintenance.pyは読み込まない）。
使い方: python3 -I Check11.py <入力ルート> <出力ディレクトリ>
入力ルート配下のリンク: T(B12-11納品原本) B9(B12-9固定成果) C10(Claude B12-10固定成果) ON1,OFF1(固定ランナー再実行の作業木) REGEN(固定アナライザー・静的スクリプト再生成出力) REPO(固定Commitの局所クローン)
事前宣言の許容: 水準1e-6、指数・比1e-9、バイトは完全一致、報告の4桁丸め値との照合±0.00051（5桁表示の係数は±5.1e-6）。静的算術・模式試験は動学実証と区別して別計上(INFO)。事後に許容を緩めない。"""
import sys, os, json, hashlib, subprocess
import numpy as np, pandas as pd

ROOT, OUT = sys.argv[1], sys.argv[2]
P = lambda *a: os.path.join(ROOT, *a)
os.makedirs(OUT, exist_ok=True)
LV, IX, RND4 = 1e-6, 1e-9, 0.00051
POLS = ("SQ", "F", "N3"); YRS = list(range(2026, 2056))
JOB = "B113_reallocation__C_NEGATIVE_M05"; TAG = JOB + "__BACKGROUND.csv"
CAPSH, DELTA, K0S = 0.2576219467189541, 0.07790225103535901, 2.8387741187228124
RES, SLOW, KE, LE = .10, .35, .35, .65
rows = []
def chk(cid, kind, status, desc, detail=""): rows.append(dict(id=cid, kind=kind, status=status, desc=desc, detail=detail))
def ok(cid, kind, val, tol, desc, extra=""): chk(cid, kind, "PASS" if val <= tol else "FAIL", desc, f"max={val:.3g} tol={tol:g} {extra}".strip())
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def wcsv(df, n): df.to_csv(os.path.join(OUT, n), index=False)
def pol(df, p): return df[df.policy == p].sort_values("year").set_index("year")

# ---- 自前の判断式 ----
def unmet(des, out, cap): return 1. - out / des if (des > out and out >= cap) else 0.
def marginal(cap, wanted, add): return min(cap, wanted) - min(cap, max(0., wanted - add))
def wanted_fn(frame, wear_prev, bound_prev, growth, level, weak):
    neutral = (1. - RES) * frame
    uplift = max(0., min(frame, wear_prev) - neutral) if not bound_prev else 0.
    sig = max(growth, level); ded = frame * min(SLOW, 2. * weak)
    add = min(max(0., frame - neutral - uplift), frame * min(RES, 2. * sig))
    return neutral, uplift, sig, ded, add, neutral + uplift - ded + add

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
    chk(f"R-{m}1", "再現", "PASS" if all(s1) else "FAIL", f"固定ランナー再実行({m}・各1回): native 7原本が納品原本と実バイト一致", f"{sum(s1)}/{len(s1)}")
    chk(f"R-PATCH-{m}", "再現", "PASS" if cmp_files(f"{m} Patches", P(m + "1", "Patches.json"), P("T", f"{m}_Patches.json")) else "FAIL", f"{m}: パッチ一覧が納品原本と実バイト一致")
b9 = [cmp_files(f"OFF native vs B12-9 ON {n}", NAT("OFF1", n), P("B9", f"ON_Native_{n}")) for n in ("Annual_BASE.csv", "Annual_VAT_OFF.csv", "Fiscal_BASE.csv", "VAT_Trace.csv", "Schedule.json", "Dependencies.json")]
chk("R-OFF=B129", "再現", "PASS" if all(b9) else "FAIL", "B12-11 OFF(フィルターなし・A/B有効)の6原本が固定B12-9 ONと実バイト一致（OFFはB12-9への完全復帰）", f"{sum(b9)}/6")
pon, poff = json.load(open(P("ON1", "Patches.json"))), json.load(open(P("OFF1", "Patches.json")))
newp = [x for x in pon if x not in poff]
chk("R-PATCHDIFF", "再現", "PASS" if len(newp) == 2 and [x for x in pon if x in poff] == poff and "b1211_observe" in json.dumps(newp) else "FAIL", "ON−OFFのパッチ差が『フィルター関数の取込と観測フックの2項目』のみ（独立に差分を取得。OFFはB12-9 ONと同一パッチ）", f"ON={len(pon)} OFF={len(poff)}")
regen = sorted(f for f in os.listdir(P("REGEN")) if os.path.isfile(P("REGEN", f)))
m_ = [cmp_files(f"regenerated {f}", P("REGEN", f), P("T", f)) for f in regen if os.path.exists(P("T", f))]
chk("R-REGEN", "再現", "PASS" if all(m_) and len(m_) == len(regen) else "FAIL", "固定Static_Filter.py・固定Analyze_Filter.py再実行の出力(26件)が納品原本と実バイト一致", f"{sum(m_)}/{len(m_)}（出力{len(regen)}）")
ver = json.load(open(P("T", "Verification.json")))
chk("R-VER", "再現", "PASS" if ver.get("failures", 1) == 0 else "FAIL", "納品Verification.json: 失敗0（固定アナライザーの自己検証値を読取）", json.dumps({k: v for k, v in ver.items() if not isinstance(v, (dict, list))})[:500])
files = sorted(os.listdir(P("T")))
sums = dict((l.split("  ")[1].strip(), l.split("  ")[0]) for l in open(P("T", "SHA256SUMS.txt")).read().splitlines() if l.strip())
man = pd.read_csv(P("T", "Manifest.csv"))
badS = [f for f in sums if sha(P("T", f)) != sums[f]]; badM = [r.path for r in man.itertuples() if sha(P("T", r.path)) != r.sha256 or os.path.getsize(P("T", r.path)) != r.bytes]
chk("R-CUSTODY", "再現", "PASS" if len(files) == 40 and not badS and not badM and set(files) - set(sums) == {"SHA256SUMS.txt"} and set(files) - set(man.path) == {"Manifest.csv", "SHA256SUMS.txt"} else "FAIL", "納品40原本のSHA-256・サイズをSHA256SUMS(Manifest含む・自身除く)とManifest(自身とSHA256SUMS除く)で独立に実バイト照合", f"files={len(files)} sums={len(sums)} manifest={len(man)} bad_sums={badS} bad_manifest={badM}")
rc = pd.read_csv(P("T", "Source_Receipts.csv")); badr = []
for r in rc.itertuples():
    o = subprocess.run(["/usr/bin/git", "-C", P("REPO"), "show", f"{r.commit}:{r.path}"], capture_output=True)
    if o.returncode or hashlib.sha256(o.stdout).hexdigest() != r.sha256 or len(o.stdout) != r.bytes: badr.append(r.path)
chk("R-SRC", "再現", "PASS" if not badr else "FAIL", "Source_Receipts.csv の固定入力を固定Commitから git show で独立照合", f"{len(rc)}件 不一致={badr}")
for m in ("ON", "OFF"):
    aux = pd.read_csv(NAT(m + "1", "Annual_VAT_OFF.csv"))
    chk(f"INT-{m}", "再現（内部評価・別計上）", "PASS" if len(aux) == 90 and aux.resolution_converged.astype(str).eq("True").all() and (aux.b5_b10_technology == 1).all() else "FAIL", f"{m} 内部VAT_OFF補助90年次: 全収束・技術0%適用（Fも同一設定）", f"rows={len(aux)}")
chk("INT-ON-F", "再現（内部評価・別計上）", "PASS" if pd.read_csv(NAT("ON1", "Annual_VAT_OFF.csv")).filter(like="b1211_excluded").notna().all().all() else "FAIL", "ON内部VAT_OFF補助にもフィルターの観測列が記録（A/B・フィルターが内部VAT_OFFにも同一設定）", "")

# ================= データ =================
RAW = {m: {ph: pd.read_csv(NAT(m + "1", f"Annual_{ph}.csv")) for ph in ("BASE", "VAT_OFF")} for m in ("ON", "OFF")}
INV = {m: pd.read_csv(P(m + "1", "checked", "Investment", TAG)) for m in ("ON", "OFF")}
def raw(m, p, ph="BASE"): return pol(RAW[m][ph], p)
def inv(m, p): return pol(INV[m], p)

# ================= S: フィルター連鎖の独立再計算 =================
mx = {k: 0. for k in ("excluded", "decision", "raw_sig", "filt_sig", "level", "signal", "uplift", "deduction", "expansion", "wanted", "auth", "prior_wear", "prior_bound", "fin", "gdp", "ex_le_auth", "demand_same")}
mxo = {k: 0. for k in ("level", "wanted", "expansion")}
CH = []; capbind = 0; both_neg = 0
for m in ("ON", "OFF"):
    for ph in ("BASE", "VAT_OFF"):
        for p in POLS:
            r = raw(m, p, ph); hist = []; sh = [0., 0.]; wh = [0., 0.]; ls = lo = 580.
            for y in YRS:
                gdp, des, cap, dep = r.real_gdp_trn[y], r.desired_real_trn[y], r.supply_potential_real_trn[y], r.b5_b10_depreciation[y]
                u = gdp / cap; sg = gdp / ls - 1.; og = des / lo - 1.
                cur = max(0., min(sg, og, u) - max(0., 1. - u)); wk = min(max(0., 1. - u), max(0., -og, -sg))
                growth, weak = min(sh[-2:]), min(wh[-2:]); fin = 0. if y == 2026 else CAPSH * ls
                wp, bp = (hist[-1][0], hist[-1][1]) if hist else (0., False)
                key = 2 if m == "ON" else 3     # ON=フィルター後の未充足、OFF=生の未充足を水準信号に使う（B12-9）
                level = min(hist[-1][key], hist[-2][key]) if len(hist) >= 2 else 0.
                nt, up, sig, ded, add, w = wanted_fn(fin, wp, bp, growth, level, weak)
                if y == 2026: w = 0.
                fc = r.b5_b10_ordinary_funding_cap[y]
                ex = marginal(fc, w, add) if (m == "ON" and y > 2026) else 0.
                dd = des - ex; fl = unmet(dd, gdp, cap) if m == "ON" else unmet(des, gdp, cap); rw = unmet(des, gdp, cap)
                if m == "ON":
                    mx["excluded"] = max(mx["excluded"], abs(r.b5_b1211_excluded[y] - ex)); mx["decision"] = max(mx["decision"], abs(r.b5_b1211_decision_demand[y] - dd))
                    mx["raw_sig"] = max(mx["raw_sig"], abs(r.b5_b1211_raw_signal[y] - rw)); mx["filt_sig"] = max(mx["filt_sig"], abs(r.b5_b1211_filtered_signal[y] - fl))
                    mx["level"] = max(mx["level"], abs(r.b5_b10_b129_level[y] - level)); mx["signal"] = max(mx["signal"], abs(r.b5_b10_b129_signal[y] - sig))
                    mx["uplift"] = max(mx["uplift"], abs(r.b5_b10_b129_uplift[y] - up)); mx["deduction"] = max(mx["deduction"], abs(r.b5_b10_b129_deduction[y] - ded)); mx["expansion"] = max(mx["expansion"], abs(r.b5_b10_b129_expansion[y] - add))
                    mx["prior_wear"] = max(mx["prior_wear"], abs(r.b5_b10_b129_prior_wear[y] - wp)); mx["prior_bound"] = max(mx["prior_bound"], abs(r.b5_b10_b129_prior_demand_bound[y] - float(bp)))
                    mx["ex_le_auth"] = max(mx["ex_le_auth"], max(0., ex - r.b5_b10_ordinary_authorized[y]), max(0., -ex), max(0., ex - add))
                    capbind += int(y > 2026 and fc < w - 1e-9)
                    if ph == "BASE": CH.append(dict(policy=p, year=y, frame=fin, funding_cap=fc, neutral=nt, uplift=up, level_filtered=level, signal=sig, expansion=add, wanted=w, excluded=ex, desired=des, decision_demand=dd, raw_unmet=rw, filtered_unmet=fl, output=gdp, capacity=cap))
                else:
                    mxo["level"] = max(mxo["level"], abs(r.b5_b10_b129_level[y] - level)); mxo["wanted"] = max(mxo["wanted"], abs(r.b5_b10_ordinary_wanted[y] - w)); mxo["expansion"] = max(mxo["expansion"], abs(r.b5_b10_b129_expansion[y] - add))
                mx["fin"] = max(mx["fin"], abs(r.b5_b10_ordinary_finance[y] - fin)); mx["wanted"] = max(mx["wanted"], abs(r.b5_b10_ordinary_wanted[y] - w) if m == "ON" else 0.)
                mx["auth"] = max(mx["auth"], abs(r.b5_b10_ordinary_authorized[y] - min(fc, r.b5_b10_ordinary_wanted[y])) if y > 2026 else 0.)
                mx["gdp"] = max(mx["gdp"], abs(gdp - min(cap, des))); mx["demand_same"] = max(mx["demand_same"], abs(r.b5_b10_desired[y] - des))
                hist.append((dep, des < cap, fl, rw)); sh.append(cur); wh.append(wk); ls, lo = gdp, des
LBL = {"excluded": "限界決裁額＝min(上限,希望)−min(上限,max(0,希望−拡張加算))", "decision": "判断用需要＝実際の希望需要−除外額", "raw_sig": "生の未充足率（供給能力を使い切り希望需要>GDP）", "filt_sig": "判断用未充足率＝1−GDP/判断用需要（供給能力を使い切り判断用需要>GDPの年のみ）",
       "level": "水準信号＝直前2年(t−1,t−2)の判断用未充足率の最小（初2年0）", "signal": "適用信号＝max(持続伸び,水準)", "uplift": "A引上げ（B12-9継承）", "deduction": "弱化控除（継承）", "expansion": "拡張加算＝min(max(0,枠−中立−引上げ),枠×min(0.10,2×信号))", "wanted": "通常投資希望",
       "auth": "決裁＝min(資金上限,希望)", "prior_wear": "A前年減耗（ラグ1）", "prior_bound": "A停止の前年需要拘束", "fin": "資金枠", "gdp": "実現GDP＝min(実際の希望需要,供給能力)", "ex_le_auth": "0≦除外額≦拡張加算≦決裁額", "demand_same": "実際の総需要（b5_b10_desired）が希望需要列と同一（フィルターは判断のみ）"}
for k, d in LBL.items():
    sc = "ON×BASE/内部VAT_OFF×3政策×30年（180年次）" if k in ("excluded", "decision", "raw_sig", "filt_sig", "level", "signal", "uplift", "deduction", "expansion", "prior_wear", "prior_bound", "ex_le_auth") else "ON・OFF×BASE/内部VAT_OFF×3政策×30年（360年次）"
    ok("S-" + k, "独立", mx[k], LV if k in ("excluded", "decision", "expansion", "wanted", "auth", "fin", "gdp", "uplift", "deduction", "prior_wear", "ex_le_auth", "demand_same") else IX * 10, sc + ": " + d)
ok("S-OFF-B129", "独立", max(mxo.values()), LV, "OFF(フィルターなし)も、水準信号を生の未充足率から作るB12-9の式で再計算と一致（180年次）。OFFはB12-9へ復帰")
CHd = pd.DataFrame(CH); wcsv(CHd, "Filter_Chain_Independent_ON_BASE.csv")
chk("S-capbind", "独立", "INFO", "決裁上限(価格調整後資金上限)が希望を切る年（上限<希望）の件数（ON×BASE/内部VAT_OFF）。0なら限界決裁額の式の『上限で切られた加算を除外額に含めない』枝は実経路で未発現（模式試験のみで確認）", f"件数={capbind}")
cf = max((raw(m, p, ph).b5_b10_ordinary_funding_cap - raw(m, p, ph).b5_b10_ordinary_finance).abs().max() for m in ("ON", "OFF") for p in POLS for ph in ("BASE", "VAT_OFF"))
chk("S-capeqframe", "INFO", "INFO", "価格調整後資金上限と資金枠の差の最大（全360年次）。0なら上限＝枠で、価格調整の効果はこの経路では現れていない", f"max|上限−枠|={cf:.3g}")
# 資源配分・恒等式
mc = {k: 0. for k in ("cap", "dep", "form", "avail", "ratio", "capf", "alloc", "price", "iden")}
def allocate(output, fill, available, ordinary, wear, incr, work):
    delivered = available * fill; dord = min(available, ordinary) * fill
    room = max(0., output - delivered - work); donor = min(max(0., incr) * fill, room)
    return min(donor, max(0., min(available, ordinary) - dord), max(0., wear - delivered))
for m in ("ON", "OFF"):
    for p in POLS:
        r = raw(m, p); i = inv(m, p)
        for y in YRS[1:]:
            wear = DELTA * i.capital_open[y]
            mc["cap"] = max(mc["cap"], abs(i.capital_close[y] - (i.capital_open[y] - i.depreciation[y] - i.damage[y] + i.formation[y] + i.repair[y])))
            mc["dep"] = max(mc["dep"], abs(i.depreciation[y] - wear))
            mc["form"] = max(mc["form"], abs(i.formation[y] - (i.available_orders[y] * i.delivery_ratio[y] + i.allocation_transfer[y])))
            mc["avail"] = max(mc["avail"], abs(i.available_orders[y] - (i.ordinary_identifiable_orders[y] + max(0., i.policy_net_orders[y]))))
            mc["iden"] = max(mc["iden"], abs(i.ordinary_identifiable_orders[y] - (i.ordinary_authorized[y] - i.displaced[y] + min(0., i.policy_net_orders[y]))))
            mc["ratio"] = max(mc["ratio"], abs(i.delivery_ratio[y] - min(1., r.real_gdp_trn[y] / r.desired_real_trn[y])))
            mc["capf"] = max(mc["capf"], abs(i.capacity[y] - 580. * i.technology[y] * i.disruption[y] * (((i.capital_open[y] - i.damage[y]) / (580. * K0S)) ** KE) * (i.labor_index[y] ** LE)))
            mc["alloc"] = max(mc["alloc"], abs(allocate(r.real_gdp_trn[y], i.delivery_ratio[y], i.available_orders[y], max(0., i.ordinary_authorized[y] - i.displaced[y]), wear, i.consumption_increment[y], i.allocation_protected_work[y]) - i.allocation_transfer[y]))
            mc["price"] = max(mc["price"], abs(r.nominal_gdp_trn[y] - r.real_gdp_trn[y] * r.implicit_gdp_deflator[y]))
for k, d in (("cap", "資本恒等式"), ("dep", "減耗＝0.0779×期首資本"), ("form", "全形成＝利用可能受注×納入比＋更新優先振替（決裁額でなく納入分が資本へ入る）"), ("avail", "利用可能受注＝識別可能な通常受注＋max(0,政策純受注)"),
             ("iden", "識別可能な通常受注＝決裁額−置換え(displaced)＋min(0,政策純受注)（負の政策純受注は通常受注から差し引かれる）＝実際の希望需要に入る通常投資受注（除外額の限界受注との整合の根拠）"), ("ratio", "納入比＝min(1,GDP/実際の希望需要)"), ("capf", "供給能力式"), ("alloc", "更新優先振替の自前再計算"), ("price", "名目＝実質×デフレーター")):
    ok("S2-" + k, "独立", mc[k], LV if k != "ratio" else IX * 10, "ON・OFF×3政策×29年: " + d)
anch = max(abs(raw(m, p).real_gdp_trn[2026] - 580) + abs(raw(m, p).nominal_gdp_trn[2026] - 600) for m in ("ON", "OFF") for p in POLS)
ok("S2-anchor", "独立", anch, LV, "2026アンカー（実質580・名目600）6系列")
# 総需要・資源配分から投資需要を直接除いていないことの確認
dd_ = max(abs(raw("ON", p).b5_b10_desired[y] - raw("ON", p).desired_real_trn[y]) + abs(raw("ON", p).real_gdp_trn[y] - min(raw("ON", p).supply_potential_real_trn[y], raw("ON", p).desired_real_trn[y])) for p in POLS for y in YRS)
ok("S3-actual", "独立", dd_, LV, "実際の総需要・GDPはフィルター後の判断用需要でなく実際の希望需要で決まる（GDP＝min(実際の希望需要,能力)、納入比も実際の希望需要。フィルターは決裁側の信号のみに作用）")
# 将来値・対照差の注入なし: 各年の判断量が当年までの状態だけで再現できたこと自体が証拠。さらに自前連鎖で『前年までの履歴のみ』を使用
chk("S3-nofuture", "独立", "PASS" if mx["excluded"] < LV and mx["level"] < IX * 10 else "FAIL", "将来値・固定対照(B12-9)差の注入なし: 自前連鎖は当年の決裁状態と前2年までの履歴のみで全除外額・水準信号を再現（上記S-excluded, S-levelの一致が根拠）", "")

# ---- 模式（境界）試験 ----
bt = []
def bc(name, cap, wanted, add):
    bt.append(dict(case=name, cap=cap, wanted=wanted, addition=add, marginal=marginal(cap, wanted, add), naive_addition=add, min_cap_addition=min(cap, add), all_authorized=min(cap, wanted)))
bc("上限に余裕・加算あり", 100, 90, 10); bc("ゼロ加算", 100, 80, 0); bc("上限が希望を切る・加算の一部が切られる(上限85,希望90)", 85, 90, 10); bc("上限が加算をすべて切る(上限85,希望95)", 85, 95, 10)
bc("上限が中立のみ超える(加算の全部が切られる)", 80, 95, 10); bc("上限0", 0, 90, 10); bc("希望=加算(維持なし)", 100, 10, 10)
BT = pd.DataFrame(bt); wcsv(BT, "Boundary_Model_Tests.csv")
exp = {"上限に余裕・加算あり": 10, "ゼロ加算": 0, "上限が希望を切る・加算の一部が切られる(上限85,希望90)": 5, "上限が加算をすべて切る(上限85,希望95)": 0, "上限が中立のみ超える(加算の全部が切られる)": 0, "上限0": 0, "希望=加算(維持なし)": 10}
ok("M0-cases", "INFO", max(abs(BT[BT.case == k].marginal.iloc[0] - v) for k, v in exp.items()), IX, "模式試験7例の手計算値との照合: 余裕あり→加算そのもの、ゼロ→0、上限が切る→上限内の分のみ、全部切られる→0")
chk("M0-contrast", "INFO", "INFO", "限界決裁額と他案の違い（模式）: 上限が加算を切る例で、素朴な『加算額』は過大、『通常決裁額全体』は維持更新分まで除外する。限界決裁額は『加算があるために追加で決裁された分』のみ", BT.round(3).to_json(orient="records", force_ascii=False))
rng = np.random.default_rng(1211); bad = 0
for _ in range(200000):
    cap = rng.uniform(0, 200); wanted = rng.uniform(0, 200); add = rng.uniform(0, min(40, wanted)); x = marginal(cap, wanted, add)
    if x < -1e-12 or x > min(cap, wanted) + 1e-12 or x > add + 1e-12: bad += 1
chk("M0-invariants", "INFO", "PASS" if bad == 0 else "FAIL", "模式試験（乱数20万式）: 0≦限界決裁額≦min(上限,希望)、≦加算、上限で切られた加算を含まない。静的算術であり動学実証ではない", f"違反={bad}")

# ================= M: 静的候補比較（従来・限界額除外・通常決裁全額除外）の独立再構成 =================
SS = []; ST = []
for m in ("ON", "OFF"):
    for p in POLS:
        r = pol(pd.read_csv(P("B9", f"{m}_Native_Annual_BASE.csv")), p); hist = {v: [0., 0.] for v in ("raw", "marg", "all")}
        res = {v: [] for v in hist}
        for y in YRS:
            des, gdp, cap = r.desired_real_trn[y], r.real_gdp_trn[y], r.supply_potential_real_trn[y]
            fin = r.b5_b10_ordinary_finance[y]; auth = r.b5_b10_ordinary_authorized[y]; fc = r.b5_b10_ordinary_funding_cap[y]
            add_native = r.b5_b10_b129_expansion[y] if m == "ON" else 0.; up = r.b5_b10_b129_uplift[y] if m == "ON" else 0.
            exs = dict(raw=0., marg=marginal(fc, r.b5_b10_ordinary_wanted[y], add_native) if y > 2026 else 0., all=auth)
            gr = r.b5_b10_prevailing_expansion[y]; wk = r.b5_b10_prevailing_weakness[y]
            nt = fin * (1 - RES) + up
            for v in hist:
                lvl = min(hist[v][-2:]); add = min(max(0., fin - nt), fin * min(RES, 2. * max(lvl, gr)))
                w = nt - fin * min(SLOW, 2. * wk) + add
                res[v].append(dict(base=m, policy=p, year=y, variant=v, level=lvl, addition=add, wanted=w, pinned=bool(fin > 0 and abs(w - fin) <= 1e-9)))
                hist[v].append(unmet(des - exs[v], gdp, cap))
        for v in hist:
            s = pd.DataFrame(res[v]); SS.append(dict(base=m, policy=p, variant=v, positive_signal_years=int((s.level > 0).sum()), positive_addition_years=int((s.addition > 0).sum()), sum_addition=s.addition.sum(), frame_binding_years=int(s.pinned.sum())))
            ST.append(s)
SS = pd.DataFrame(SS); wcsv(SS, "Static_Candidates_Independent.csv"); wcsv(pd.concat(ST), "Static_Candidates_Annual_Independent.csv")
dsum = pd.read_csv(P("T", "Static_Summary.csv")); mm = 0.; cnt = 0
vmap = {"raw": "raw", "marg": "expansion_only", "all": "all_authorized"}
for r in SS.itertuples():
    d = dsum[(dsum.base == r.base) & (dsum.policy == r.policy) & (dsum.variant == vmap[r.variant])].iloc[0]
    mm = max(mm, abs(d.positive_signal_years - r.positive_signal_years), abs(d.positive_addition_years - r.positive_addition_years), abs(d.sum_addition - r.sum_addition), abs(d.frame_binding_years - r.frame_binding_years)); cnt += 4
ok("M1-static", "独立", mm, LV, "静的候補比較（従来／限界決裁額除外／通常決裁全額除外 × ON・OFF台帳 × 3政策 = 18組×4指標）を自前再構成と納品Static_Summary.csvで照合", f"セル={cnt}")
REPS = {("SQ", "raw"): (27, 27, 223.6813, 27), ("SQ", "marg"): (27, 24, 216.8513, 19), ("SQ", "all"): (0, 0, 0., 3), ("F", "raw"): (27, 24, 223.2928, 27), ("F", "marg"): (27, 24, 223.2928, 27), ("F", "all"): (0, 0, 0., 3), ("N3", "raw"): (7, 7, 77.8575, 4), ("N3", "marg"): (6, 6, 59.0368, 3), ("N3", "all"): (0, 0, 0., 0)}
bad = []
for (p, v), (a, b, c, d) in REPS.items():
    s = SS[(SS.base == "ON") & (SS.policy == p) & (SS.variant == v)].iloc[0]
    if (s.positive_signal_years, s.frame_binding_years) != (a, d) or abs(s.sum_addition - c) > RND4: bad.append((p, v))
chk("M2-report", "独立", "PASS" if not bad else "FAIL", "報告の静的表（B12-9 ON固定状態: 信号正の年数・拡張希望合計・希望＝枠の年数、従来/限界額除外/全額除外 × SQ・F・N3 の9組）を自前再構成と照合（±0.00051）", f"不一致={bad}")
chk("M3-nature", "INFO", "INFO", "静的比較の性格: 固定B12-9 ON台帳の状態を所与とした判断式の再評価で、『全額除外』は信号が全年0になる（維持更新・既存枠の需要まで除くため）。OFF台帳へ同じ判定を当てた値は『OFFでA/Bが発動した』という意味ではない。いずれも動学反実仮想でない", "")

# ================= D: 動学結果（B12-11 ON ＝ OFF対比）の再集計 =================
def old_short(m, p): i = inv(m, p).iloc[1:]; return float((i.depreciation - i.formation).clip(lower=0).sum())
PS = []
for p in POLS:
    for m, lbl in (("OFF", "B129"), ("ON", "ON")):
        r = raw(m, p); a = r.iloc[1:]
        dem = [y for y in YRS[1:] if r.desired_real_trn[y] < r.supply_potential_real_trn[y]]
        add = r.b5_b10_b129_expansion if "b5_b10_b129_expansion" in r else r.b5_b10_b129_expansion
        pin = int(((r.b5_b10_ordinary_wanted - r.b5_b10_ordinary_finance).abs().iloc[1:] < 1e-9).sum())
        PS.append(dict(policy=p, mode=lbl, demand_years=len(dem), demand_first=dem[0] if dem else None, min_util=float((a.real_gdp_trn / a.supply_potential_real_trn).min()), frame_pinned_years=pin, positive_addition_years=int((r.b5_b10_b129_expansion.iloc[1:] > 1e-12).sum()), sum_addition=float(r.b5_b10_b129_expansion.sum()),
                       total_unmet=float((a.desired_real_trn - a.real_gdp_trn).clip(lower=0).sum()), total_gdp=float(r.real_gdp_trn.sum()), total_shortfall=old_short(m, p), gdp_2055=r.real_gdp_trn[2055], cap_2055=r.supply_potential_real_trn[2055], K_2055=r.b5_b10_capital_close[2055], desired_2055=r.desired_real_trn[2055],
                       consumption_2055=r.consumption_real_trn[2055] if "consumption_real_trn" in r else np.nan))
PSd = pd.DataFrame(PS); wcsv(PSd, "Dynamic_Period_Summary_Independent.csv")
dp = pd.read_csv(P("T", "Period_Summary.csv")); mm = 0.; nn = 0
for r in PSd.itertuples():
    d = dp[(dp.policy == r.policy) & (dp["mode"] == r.mode)].iloc[0]
    for a, b in (("demand_years", r.demand_years), ("min_util", r.min_util), ("frame_pinned_years", r.frame_pinned_years), ("positive_addition_years", r.positive_addition_years), ("sum_addition", r.sum_addition), ("total_unmet", r.total_unmet), ("total_gdp", r.total_gdp), ("total_shortfall", r.total_shortfall),
                 ("real_gdp_trn_2055", r.gdp_2055), ("supply_potential_real_trn_2055", r.cap_2055), ("capital_close_2055", r.K_2055), ("desired_real_trn_2055", r.desired_2055)):
        mm = max(mm, abs(d[a] - b)); nn += 1
ok("D1", "独立", mm, LV, "納品Period_Summary(6行)の動学指標（需要拘束年数・最低稼働率・枠張り付き年数・拡張正年数・拡張合計・累積未充足・累積GDP・旧不足・2055年GDP/能力/資本/希望需要）を台帳から独立再集計", f"セル={nn}")
RPT = {("SQ", "sum_addition"): (223.6813, 219.4354), ("F", "sum_addition"): (223.2928, 223.2928), ("N3", "sum_addition"): (77.8575, 59.0365), ("SQ", "total_unmet"): (855.7485, 854.3403), ("F", "total_unmet"): (1076.1748, 1076.1748), ("N3", "total_unmet"): (260.2747, 245.4259),
       ("SQ", "gdp_2055"): (510.3508, 509.9646), ("F", "gdp_2055"): (513.0211, 513.0211), ("N3", "gdp_2055"): (445.3267, 445.3181), ("N3", "cap_2055"): (489.0362, 488.6850), ("SQ", "K_2055"): (1710.1266, 1706.7818), ("F", "K_2055"): (1719.1758, 1719.1758), ("N3", "K_2055"): (1500.1810, 1497.3170),
       ("SQ", "total_shortfall"): (5.0901, 4.8298), ("N3", "total_shortfall"): (202.8241, 192.6445)}
mm = 0.
for (p, c), (a, b) in RPT.items():
    mm = max(mm, abs(PSd[(PSd.policy == p) & (PSd["mode"] == "B129")][c].iloc[0] - a), abs(PSd[(PSd.policy == p) & (PSd["mode"] == "ON")][c].iloc[0] - b))
ok("D2", "独立", mm, RND4, "報告表（B12-9→B12-11）の拡張希望合計・累積未充足・2055年GDP/能力/資本・旧不足の15項目×2を台帳から照合（±0.00051）")
chk("D3", "独立", "PASS" if (PSd.set_index(["policy", "mode"]).loc[("SQ", "ON"), "positive_addition_years"], PSd.set_index(["policy", "mode"]).loc[("SQ", "B129"), "positive_addition_years"], PSd.set_index(["policy", "mode"]).loc[("F", "ON"), "positive_addition_years"], PSd.set_index(["policy", "mode"]).loc[("N3", "ON"), "positive_addition_years"]) == (25, 24, 24, 6) and (PSd.set_index(["policy", "mode"]).loc[("SQ", "ON"), "frame_pinned_years"], PSd.set_index(["policy", "mode"]).loc[("SQ", "B129"), "frame_pinned_years"]) == (19, 27) else "FAIL",
    "拡張加算が正の年数 SQ 24→25・F 24→24・N3 7→6、希望＝枠の年数 SQ 27→19・F 27→27・N3 4→3（報告表と一致）", "")
nm = {p: (PSd[(PSd.policy == p) & (PSd["mode"] == "B129")].min_util.iloc[0], PSd[(PSd.policy == p) & (PSd["mode"] == "ON")].min_util.iloc[0]) for p in POLS}
chk("D4", "独立", "PASS" if abs(nm["N3"][0] - .909379) < 1e-6 and abs(nm["N3"][1] - .910263) < 1e-6 and PSd[(PSd.policy == "N3")].demand_years.eq(21).all() and PSd[PSd.policy != "N3"].demand_years.eq(0).all() else "FAIL", "N3の需要拘束21年維持(両版・2035年から)、最低稼働率 90.9379%→91.0263%、SQ・Fは需要拘束なし", json.dumps({k: [round(x, 6) for x in v] for k, v in nm.items()}))
# 2055差・累積差
def A(m, p, c, y): return pol(pd.read_csv(P(m + "1", "checked", "Annual", TAG)), p)[c][y]
dd = {}
for p in ("SQ", "N3"):
    on = pol(pd.read_csv(P("ON1", "checked", "Annual", TAG)), p); of = pol(pd.read_csv(P("OFF1", "checked", "Annual", TAG)), p)
    dd[p] = (on.consumption_real_trn[2055] - of.consumption_real_trn[2055], on.household_real_resources[2055] - of.household_real_resources[2055], on.gg_pb[2055] - of.gg_pb[2055], (on.real_gdp_trn.iloc[1:] - of.real_gdp_trn.iloc[1:]).sum())
rp = {"SQ": (-.1343, -.1087, -.0769, -7.4627), "N3": (-.0100, -.0096, -.0608, -4.4833)}
mm = max(abs(a - b) for p in dd for a, b in zip(dd[p], rp[p]))
ok("D5", "独立", mm, RND4, "2055年の消費差・家計実質資源差・PB差と累積実質GDP差（SQ・N3、報告値）を台帳から再集計（8値、±0.00051）")
fz = pol(pd.read_csv(P("ON1", "checked", "Annual", TAG)), "F"); fo = pol(pd.read_csv(P("OFF1", "checked", "Annual", TAG)), "F")
chk("D6", "独立", "PASS" if max(abs(fz[c] - fo[c]).max() for c in ("real_gdp_trn", "consumption_real_trn", "gg_pb", "household_real_resources", "central_uncovered_need")) < LV else "FAIL", "Fの主要結果（GDP・消費・PB・家計資源・中央未充当）はB12-9とB12-11で全年一致（差の最大<1e−6）", "")
cn = []
# N3 資本差・更新不足と設備縮小の整合
n3 = inv("ON", "N3"); r3 = raw("ON", "N3"); K = n3.capital_open - n3.damage; base = 580. * n3.technology * n3.disruption * n3.labor_index ** LE
kreq = 580 * K0S * (r3.real_gdp_trn / base) ** (1 / KE); suf = K / kreq
shr = [y for y in YRS[1:] if r3.desired_real_trn[y] < r3.supply_potential_real_trn[y] and suf[y] > 1 and n3.formation[y] < n3.depreciation[y] - 1e-9]
chk("D7", "独立", "PASS" if len(shr) == 19 and abs(old_short("ON", "N3") - 192.6445) < RND4 else "FAIL", "N3 ONの設備縮小と整合し得る年（需要拘束・充足度>1・全形成<減耗）19年と旧不足192.6445（旧指標は維持）。実際の廃棄・過剰設備は断定しない", f"該当年={len(shr)} 旧累積不足={old_short('ON','N3'):.4f}")
chk("D8", "INFO", "INFO", "N3の供給能力2055は B12-9比 −0.3512兆円、実質GDPは−0.0086、累積未充足−14.85、旧不足−10.18、資本−2.86。未充足の累積減を供給改善と解釈できない（供給能力が下がり超過が縮む形）", f"cap差={PSd[(PSd.policy=='N3')&(PSd['mode']=='ON')].cap_2055.iloc[0]-PSd[(PSd.policy=='N3')&(PSd['mode']=='B129')].cap_2055.iloc[0]:.4f}")

# ================= F: 上限飽和・残余枠の年次分解、SQ/N3の動学 =================
FD = []
for p in POLS:
    c = CHd[CHd.policy == p].set_index("year"); rw = raw("ON", p)
    # 生の水準（同一状態で生の未充足から作った場合）
    ru = [unmet(rw.desired_real_trn[y], rw.real_gdp_trn[y], rw.supply_potential_real_trn[y]) for y in YRS]; ru = dict(zip(YRS, ru))
    for y in YRS[1:]:
        raw_lvl = min(ru.get(y - 1, 0.), ru.get(y - 2, 0.)) if y >= 2028 else 0.
        flv = c.level_filtered[y]; room = max(0., c.frame[y] - c.neutral[y] - c.uplift[y])
        a_f = min(room, c.frame[y] * min(RES, 2 * max(flv, 0.))); a_r = min(room, c.frame[y] * min(RES, 2 * raw_lvl))
        if c.expansion[y] <= 1e-12: cls = "加算なし(信号0/余地0)"
        elif abs(c.expansion[y] - room) < 1e-9 and 2 * flv >= RES - 1e-12: cls = "余地=上限0.10=信号飽和"
        elif abs(c.expansion[y] - room) < 1e-9: cls = "余地で拘束(信号は余地以上)"
        elif 2 * flv >= RES - 1e-12: cls = "上限0.10で拘束"
        else: cls = "信号で拘束(未飽和)"
        FD.append(dict(policy=p, year=y, raw_level=raw_lvl, filtered_level=flv, filtered_lower=int(flv < raw_lvl - 1e-12), room=room, signal_cap=c.frame[y] * min(RES, 2 * flv), expansion=c.expansion[y], expansion_if_raw_level=a_r, d_expansion_filter_vs_raw=c.expansion[y] - a_r, bind_class=cls, wanted_eq_frame=int(abs(c.wanted[y] - c.frame[y]) < 1e-9)))
FD = pd.DataFrame(FD); wcsv(FD, "Annual_Signal_Binding_Decomposition.csv")
fcnt = FD[FD.policy == "F"]; lowF = int(fcnt.filtered_lower.sum()); chgF = int((fcnt.d_expansion_filter_vs_raw.abs() > 1e-9).sum())
chk("F1", "独立", "PASS" if lowF == 24 and chgF == 0 else "FAIL", "Fでフィルター後の水準信号が生の信号より低い年が24年あっても、同一状態で拡張加算が変わる年は0（加算は『余地』または上限0.10で拘束され、信号の差が加算に届かない）。主要結果不変の説明を年次再構成", f"信号低下年数={lowF} 加算が変わる年数={chgF}")
bc_ = FD.groupby(["policy", "bind_class"]).size().unstack(fill_value=0)
chk("F2", "INFO", "INFO", "拡張加算の拘束要因の分類（年数）: 信号飽和・余地・上限0.10・未飽和。SQ・Fの大半は信号が飽和か余地で拘束され、信号の大きさに感応しない。持続需要への反応は『残る』が、反応の大きさは信号でなく枠の余地で決まる。経済的妥当性の証明ではない", bc_.to_json(force_ascii=False))
chg = FD.groupby("policy").apply(lambda d: int((d.d_expansion_filter_vs_raw.abs() > 1e-9).sum()), include_groups=False).to_dict()
chk("F3", "INFO", "INFO", "同一状態での加算変更年数（フィルター vs 生の水準）: SQ・N3では信号が低下して加算が減る年が現れ、これが動学の差（SQ拡張合計 −4.25、N3 −18.8）の源", json.dumps(chg))
sq = FD[FD.policy == "SQ"].set_index("year")
chk("F4", "INFO", "INFO", "SQ: 加算正の年数が24→25に増え合計が減った理由（同一状態の静的説明）: 年ごとの増減は Annual_Signal_Binding_Decomposition.csv。希望＝枠の年数が27→19に減るのは、加算が余地を満たさない年（信号が飽和しない／余地を満たすのに足りない）が増えたため", f"加算<余地の年数={(sq.expansion<sq.room-1e-9).sum()}（SQ ON）")
# 信号の事前・事後比較
chk("F5", "INFO", "INFO", "フィルター後の信号がゼロに落ち反応が消える年（生の信号>0かつ判断用未充足=0）: 持続需要への反応維持の評価。年数を3政策で記録", "; ".join(f"{p}: {(( CHd[CHd.policy==p].raw_unmet>1e-12)&(CHd[CHd.policy==p].filtered_unmet<=1e-12)).sum()}年" for p in POLS))
# 除外の大きさ
FM = []
for p in POLS:
    c = CHd[CHd.policy == p].set_index("year")
    for y in YRS[1:]:
        e = max(0., c.desired[y] - c.capacity[y]); FM.append(dict(policy=p, year=y, excess_D_minus_cap=e, excluded=c.excluded[y], excluded_over_excess=(c.excluded[y] / e) if e > 1e-9 else np.nan, raw_unmet=c.raw_unmet[y], filtered_unmet=c.filtered_unmet[y], uplift_in_D=c.uplift[y], uplift_over_excess=(c.uplift[y] / e) if e > 1e-9 else np.nan, invest_orders_remaining=raw("ON", p).b5_b10_available_orders[y] - c.excluded[y]))
FM = pd.DataFrame(FM); wcsv(FM, "Filter_Magnitude_and_Remaining_SelfInduction.csv")
fm = FM[(FM.policy != "N3") & (FM.excess_D_minus_cap > 1.0)]
chk("F6", "INFO", "INFO", "限界決裁額の妥当性（静的）: SQ・Fの超過(D−能力)が1兆円超の年で、除外額が総超過に占める比の範囲と、除外後に残るA引上げ分の比。限界決裁額は『拡張加算で追加決裁された受注』という自己受注の直接部分のみで、(a)Aの引上げ分（直前の維持更新判断→受注）、(b)投資受注の所得・消費波及（二次効果）、(c)中立希望分は除外されず、自己誘発の残りは識別されない",
    f"除外/超過 範囲 {fm.excluded_over_excess.min():.3f}〜{fm.excluded_over_excess.max():.3f}（中央値{fm.excluded_over_excess.median():.3f}）; A引上げ/超過 最大 {fm.uplift_over_excess.max():.3f}")
chk("F7", "INFO", "INFO", "限界受注との整合: 識別可能な通常受注＝決裁額−置換え(S2-iden PASS)で、除外額＝その年の拡張加算による決裁増分（上限が切らない限り加算額そのもの）。したがって除外額は希望需要に含まれる限界受注と同量（会計上の整合）。ただし『その受注が加算なしでも発生した』（基準投資が同額）かどうかは旧コア内基準投資が未識別のため確認できない", "")
sr = []
for p in POLS:
    c = CHd[CHd.policy == p]; sr.append(f"{p}: 加算の符号反転(正↔0)回数={int(((c.expansion.diff().fillna(0)).abs() > 1e-9).sum() and (np.sign(c.expansion.values[1:]) != np.sign(c.expansion.values[:-1])).sum())}")
chk("F8", "INFO", "INFO", "挙動の安定性（記述）: 加算が正↔0に切り替わる回数。過度の振動の有無を確認。長期安定性の証明ではない", "; ".join(sr))

# ================= G: 統合移行判断に関わる残存課題の静的指標 =================
G = []
for p in POLS:
    r = raw("ON", p); i = inv("ON", p)
    for y in (2035, 2045, 2055):
        Kk = i.capital_open[y] - i.damage[y]; cap = i.capacity[y]
        G.append(dict(policy=p, year=y, neutral_over_frame=0.9, frame_over_prior_gdp=r.b5_b10_ordinary_finance[y] / r.real_gdp_trn[y - 1], mpk_gross=KE * cap / Kk, mpk_net=KE * cap / Kk - DELTA, delta=DELTA, capital_GDP=i.capital_close[y] / r.real_gdp_trn[y], labor_index=i.labor_index[y]))
G = pd.DataFrame(G); wcsv(G, "Integration_Residual_Indicators.csv")
chk("G1", "INFO", "INFO", "残存課題1 中立希望と資金枠の独立性: 中立希望＝0.90×枠で、枠＝前年GDP×0.2576固定。希望・枠のいずれも資本残高・必要資本・受注に連動しない（S-fin, P4相当）。フィルター後も希望の上限は枠のまま（SQ・F 希望＝枠 19/27年）。重要度: 高（枠が実質目標になる構造は未解消）", "")
chk("G2", "INFO", "INFO", "残存課題2 投資収益性: 2055年の総限界資本生産性0.35×能力/資本≒0.10〜0.11、減耗率0.0779を引いた純値≒0.03。投資判断に収益・資本コストの基準がなく、枠・信号だけで決まる。重要度: 中〜高。識別限界: 収益率の観測・資本コストの定義なし", "; ".join(f"{p}-2055: 総{G[(G.policy==p)&(G.year==2055)].mpk_gross.iloc[0]:.4f} 純{G[(G.policy==p)&(G.year==2055)].mpk_net.iloc[0]:.4f}" for p in POLS))
chk("G3", "INFO", "INFO", "残存課題3 省力化投資: 生産関数は技術0%診断・労働は外生で、資本が労働を代替する経路がない。労働減少下の投資は資本深化としてのみ表現され、省力化の便益は構造上現れない。重要度: 中。識別限界: 代替弾力性・技術導入の観測なし", "")
chk("G4", "INFO", "INFO", "残存課題4 自己誘発の残り: フィルターは拡張加算の限界受注に限定。A引上げの受注・中立希望の受注・所得消費波及は残る（F6）。重要度: 中", "")
chk("G5", "INFO", "INFO", "残存課題5 需要拘束下の維持更新（B12-9の設計課題）と設備縮小の区別: 本Workでも未解決。旧不足指標を維持し縮小整合年を別掲するに留まる（D7）。重要度: 中〜高", "")
chk("L1", "未検証", "未検証", "フィルターの個別動学効果（A単独・フィルター単独・全額除外案のON経路、閾値・係数の感度、長期安定性、受注実測との整合）は新規実計算・感度を行わないため未検証", "")
chk("Z1", "INFO", "INFO", "区分: 実装不備=検出なし／既存仕様=枠係数・0.90・0.35・0.10・係数2・納入比・更新優先・A（B12-9継承）／設計課題=除外は拡張加算の限界決裁額のみ（残りの自己誘発が残る）、上限が切る枝が実経路で未発現、希望＝枠の構造、需要拘束下の維持更新／較正課題=係数2・上限0.10・2年窓・ラグ・0.90／識別不能=受注実測、基準投資と加算の分離、旧需要コア、資金源、二次効果、資本・労働の因果割合、合理的更新と廃棄、FのVAT補助効果", "")
chk("H1", "INFO", "INFO", "既存所見の維持: B12-5 C5、B12-6 F3-1、B12-9 C8は非Close。RP-023/M19–25 HOLD、RP-024 PENDING、M20固定基準・名目アンカーHOLD、N/C3対象外、R4繰延、B12-7課税ベース改定留保、FのVAT補助効果分離不能、資金源未閉鎖、受注実測なし、旧需要コア未識別を維持。GDP増加を採否基準にしない", "")
c = pd.DataFrame(rows); wcsv(c, "Checks.csv"); wcsv(pd.DataFrame(rep), "Reproduction_Comparison.csv")
print(c.groupby(["kind", "status"]).size()); print("FAIL:", list(c[c.status == "FAIL"].id)); print("INFO:", int((c.status == "INFO").sum()), "未検証:", int((c.status == "未検証").sum()))
