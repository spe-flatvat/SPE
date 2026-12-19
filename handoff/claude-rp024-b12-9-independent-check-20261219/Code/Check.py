"""B12-9 独立検算・投資判断構造精査（自作コード。納品済みRun_Maintenance/Analyze_Maintenance/Maintenance.pyは読み込まない）。
使い方: python3 -I Check.py <入力ルート> <出力ディレクトリ>
入力ルート配下のリンク: T(B12-9納品原本) B128(B12-8納品原本) ON1,OFF1,ON2,OFF2(固定ランナー再実行の作業木) REGEN(固定Analyze再生成出力) B126(B12-6固定成果、なくてもよい) REPO(固定Commitの局所クローン)
事前宣言の許容: 水準1e-6、指数・比1e-9、バイトは完全一致、報告の4桁丸め値との照合±0.00051。静的算術・模式試験は動学実証と区別して別計上(INFO)。事後に許容を緩めない。"""
import sys, os, json, hashlib, subprocess
import numpy as np, pandas as pd

ROOT, OUT = sys.argv[1], sys.argv[2]
P = lambda *a: os.path.join(ROOT, *a)
os.makedirs(OUT, exist_ok=True)
LV, IX, RND4 = 1e-6, 1e-9, 0.00051
POLS = ("SQ", "F", "N3"); YRS = list(range(2026, 2056))
JOB = "B113_reallocation__C_NEGATIVE_M05"; TAG = JOB + "__BACKGROUND.csv"
CAPSH, DELTA, K0S = 0.2576219467189541, 0.07790225103535901, 2.8387741187228124
RES, SLOW, K_ELAS, L_ELAS = .10, .35, .35, .65
rows = []
def chk(cid, kind, status, desc, detail=""): rows.append(dict(id=cid, kind=kind, status=status, desc=desc, detail=detail))
def ok(cid, kind, val, tol, desc, extra=""): chk(cid, kind, "PASS" if val <= tol else "FAIL", desc, f"max={val:.3g} tol={tol:g} {extra}".strip())
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def pol(df, p): return df[df.policy == p].sort_values("year").set_index("year")
def wcsv(df, name): df.to_csv(os.path.join(OUT, name), index=False)

# ---- 自前の判断式（A: 維持更新の引上げ、B: 持続需要水準信号） ----
def unmet(des, out, cap): return 1. - out / des if (des > out and out >= cap) else 0.
def wanted_fn(frame, wear_prev, bound_prev, growth, level, weak, a, b):
    neutral = (1. - RES) * frame
    uplift = max(0., min(frame, wear_prev) - neutral) if (a and not bound_prev) else 0.
    sig = max(growth, level) if b else growth
    ded = frame * min(SLOW, 2. * weak)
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
    chk(f"R-{m}1", "再現", "PASS" if all(s1) else "FAIL", f"固定ランナー再実行({m}): native 7原本が納品原本と実バイト一致", f"{sum(s1)}/{len(s1)}")
    s2 = [cmp_files(f"{m} 実行1 vs 実行2 {n}", NAT(m + "1", n), NAT(m + "2", n)) for n in SUF + ("Social_Contributions.csv", "Cash_Sources_BASE.csv")]
    chk(f"R-{m}2", "再現", "PASS" if all(s2) else "FAIL", f"{m}: 2回の独立実行で9原本が実バイト一致（決定的）", f"{sum(s2)}/{len(s2)}")
    chk(f"R-PATCH-{m}", "再現", "PASS" if cmp_files(f"{m} Patches", P(m + "1", "Patches.json"), P("T", f"{m}_Patches.json")) else "FAIL", f"{m}: 固定ランナーのパッチ一覧が納品原本と実バイト一致")
    chk(f"R-PATCH-{m}-12", "再現", "PASS" if cmp_files(f"{m} Patches 実行1 vs 2", P(m + "1", "Patches.json"), P(m + "2", "Patches.json")) else "FAIL", f"{m}: パッチ一覧が2回の実行で一致")
pon, poff = json.load(open(P("ON1", "Patches.json"))), json.load(open(P("OFF1", "Patches.json")))
new = [x for x in pon if x not in poff]
chk("R-PATCHDIFF", "再現", "PASS" if len(new) == 3 and [x for x in pon if x in poff] == poff else "FAIL",
    "ON−OFFのパッチ差が『A/B導入用の3項目（モジュール取込・希望額式置換・履歴記録）』のみ（独立に差分を取得。OFFは固定B12-8ONと同一パッチ）", f"ON={len(pon)} OFF={len(poff)} 差={len(new)}")
regen = sorted(f for f in os.listdir(P("REGEN")) if os.path.isfile(P("REGEN", f)))
m_ = [cmp_files(f"regenerated {f}", P("REGEN", f), P("T", f)) for f in regen if os.path.exists(P("T", f))]
chk("R-REGEN", "再現", "PASS" if all(m_) and len(m_) == len(regen) else "FAIL", "固定Analyze_Maintenance再実行の出力が納品原本と実バイト一致", f"{sum(m_)}/{len(m_)}（出力{len(regen)}）")
ver = json.load(open(P("T", "Verification.json")))
chk("R-VER", "再現", "PASS" if ver.get("failures", 1) == 0 else "FAIL", "納品Verification.json: 失敗0（固定アナライザーの自己検証値を読取）", json.dumps({k: v for k, v in ver.items() if not isinstance(v, (dict, list))})[:600])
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
chk("R-SRC", "再現", "PASS" if not badr else "FAIL", "Source_Receipts.csv の固定入力を固定Commitから git show で独立照合", f"{len(rc)}件 不一致={badr}")
b8 = [cmp_files(f"OFF native vs B12-8 ON {n}", NAT("OFF1", n), P("B128", f"ON_Native_{n}")) for n in ("Annual_BASE.csv", "Annual_VAT_OFF.csv", "Fiscal_BASE.csv", "VAT_Trace.csv")]
chk("R-OFF=B128", "再現", "PASS" if all(b8) else "FAIL", "B12-9 OFF(A/B無効)の4台帳が、固定B12-8 ONと実バイト一致（OFFは既存仕様＋B12-8新拡張信号への完全復帰）", f"{sum(b8)}/4")
for m in ("ON", "OFF"):
    aux = pd.read_csv(NAT(m + "1", "Annual_VAT_OFF.csv"))
    chk(f"INT-{m}", "再現（内部評価・別計上）", "PASS" if len(aux) == 90 and aux.resolution_converged.astype(str).eq("True").all() and aux.b5_b125_earned_core.notna().all() and (aux.b5_b10_technology == 1).all() else "FAIL",
        f"{m} 内部VAT_OFF補助90年次: 全収束・共通所得構造・技術0%適用", f"rows={len(aux)}")
chk("INT-ON-AB", "再現（内部評価・別計上）", "PASS" if pd.read_csv(NAT("ON1", "Annual_VAT_OFF.csv")).filter(like="b129_signal").notna().all().all() else "FAIL", "ON内部VAT_OFF補助90年次にもA/B信号列が記録されている（A/Bが内部VAT_OFFにも適用）", "")

# ================= データ読込 =================
RAW = {}; ANN = {}; INV = {}; FIS = {}
for m in ("ON", "OFF"):
    RAW[m] = {ph: pd.read_csv(NAT(m + "1", f"Annual_{ph}.csv")) for ph in ("BASE", "VAT_OFF")}
    ANN[m] = pd.read_csv(P(m + "1", "checked", "Annual", TAG)); INV[m] = pd.read_csv(P(m + "1", "checked", "Investment", TAG)); FIS[m] = pd.read_csv(NAT(m + "1", "Fiscal_BASE.csv"))
def raw(m, p, ph="BASE"): return pol(RAW[m][ph], p)
def ann(m, p): return pol(ANN[m], p)
def inv(m, p): return pol(INV[m], p)

# ================= S: A/B判断連鎖の独立再計算 =================
mx = {k: 0. for k in ("prior_wear", "prior_bound", "level", "signal", "uplift", "deduction", "expansion", "wanted", "auth", "growth", "fin", "cur_sig", "weak", "cap_id", "gdp", "tech")}
CHAIN = []; ntie = 0; mutual = 0
for m in ("ON", "OFF"):
    for ph in ("BASE", "VAT_OFF"):
        for p in POLS:
            r = raw(m, p, ph); hist = []; sh = [0., 0.]; wh = [0., 0.]; ls = lo = 580.
            for y in YRS:
                gdp, des, cap, dep = r.real_gdp_trn[y], r.desired_real_trn[y], r.supply_potential_real_trn[y], r.b5_b10_depreciation[y]
                u = gdp / cap; sg = gdp / ls - 1.; og = des / lo - 1.
                cur = max(0., min(sg, og, u) - max(0., 1. - u)); weak_c = min(max(0., 1. - u), max(0., -og, -sg))
                growth, weak = min(sh[-2:]), min(wh[-2:])
                fin = 0. if y == 2026 else CAPSH * ls
                wear_prev, bound_prev = (hist[-1][0], hist[-1][1]) if hist else (0., False)
                level = min(hist[-1][2], hist[-2][2]) if len(hist) >= 2 else 0.
                A = B = (m == "ON")
                nt, up, sig, ded, add, w = wanted_fn(fin, wear_prev, bound_prev, growth, level, weak, A, B)
                if y == 2026: w = 0.
                mx["fin"] = max(mx["fin"], abs(r.b5_b10_ordinary_finance[y] - fin)); mx["growth"] = max(mx["growth"], abs(r.b5_b10_prevailing_expansion[y] - growth))
                mx["cur_sig"] = max(mx["cur_sig"], abs(r.b5_b102_current_expansion[y] - cur)); mx["weak"] = max(mx["weak"], abs(r.b5_b10_prevailing_weakness[y] - weak))
                mx["wanted"] = max(mx["wanted"], abs(r.b5_b10_ordinary_wanted[y] - w))
                mx["auth"] = max(mx["auth"], abs(r.b5_b10_ordinary_authorized[y] - min(r.b5_b10_ordinary_funding_cap[y], r.b5_b10_ordinary_wanted[y])) if y > 2026 else 0.)
                mx["gdp"] = max(mx["gdp"], abs(gdp - min(cap, des))); mx["tech"] = max(mx["tech"], abs(r.b5_b10_technology[y] - 1))
                if m == "ON":
                    mx["prior_wear"] = max(mx["prior_wear"], abs(r.b5_b10_b129_prior_wear[y] - wear_prev)); mx["prior_bound"] = max(mx["prior_bound"], abs(r.b5_b10_b129_prior_demand_bound[y] - float(bound_prev)))
                    mx["level"] = max(mx["level"], abs(r.b5_b10_b129_level[y] - level)); mx["signal"] = max(mx["signal"], abs(r.b5_b10_b129_signal[y] - sig))
                    mx["uplift"] = max(mx["uplift"], abs(r.b5_b10_b129_uplift[y] - up)); mx["deduction"] = max(mx["deduction"], abs(r.b5_b10_b129_deduction[y] - ded)); mx["expansion"] = max(mx["expansion"], abs(r.b5_b10_b129_expansion[y] - add))
                    if (up > 1e-12 and ded > 1e-12) or (add > 1e-12 and ded > 1e-12 and False): mutual += 1
                if abs(gdp - cap) < 1e-6 and gdp != cap: ntie += 1
                if m == "ON" and ph == "BASE":
                    CHAIN.append(dict(policy=p, year=y, frame=fin, neutral=nt, prior_wear=wear_prev, prior_demand_bound=int(bound_prev), level=level, growth=growth, signal=sig, uplift=up, weak_deduction=ded, expansion_add=add, wanted=w, authorized=r.b5_b10_ordinary_authorized[y], depreciation=dep, wear_minus_neutral=wear_prev - nt, frame_minus_wear=fin - wear_prev))
                hist.append((dep, des < cap, unmet(des, gdp, cap))); sh.append(cur); wh.append(weak_c); ls, lo = gdp, des
LBL = {"fin": "資金枠＝0.2576219×前年実質GDP", "growth": "持続伸び信号(直前2年最小)＝0（全年）", "cur_sig": "当年の新拡張信号(B12-8式)", "weak": "弱化の直前2年最小値", "wanted": "通常投資希望＝中立希望＋A引上げ−弱化控除＋拡張加算（ON）／B12-8式（OFF）",
       "auth": "決裁＝min(資金上限,希望)", "gdp": "実現GDP＝min(希望需要,供給能力)", "tech": "技術指数＝1（0%診断）", "prior_wear": "A: 前年モデル減耗（ラグ1年・初年0）", "prior_bound": "A: 前年が需要拘束（希望需要<供給能力）",
       "level": "B: 直前2年の供給限界時未充足(1−GDP/希望需要)の最小値（初2年0）", "signal": "適用信号＝max(持続伸び,持続水準)", "uplift": "A: 引上げ＝max(0,min(枠,前年減耗)−中立希望)（前年需要拘束なら0）", "deduction": "弱化控除＝枠×min(0.35,2×弱化)", "expansion": "拡張加算＝min(max(0,枠−中立−引上げ),枠×min(0.10,2×信号))"}
for k, d in LBL.items():
    n_ = {"ON": "ON・OFF", "OFF": "ON・OFF"}
    sc = "ON・OFF×BASE/内部VAT_OFF×3政策×30年（計360年次）" if k in ("fin", "growth", "cur_sig", "weak", "wanted", "auth", "gdp", "tech") else "ON×BASE/内部VAT_OFF×3政策×30年（計180年次）"
    ok("S-" + k, "独立", mx[k], LV if k in ("fin", "wanted", "auth", "gdp", "prior_wear", "uplift", "deduction", "expansion") else IX * 10, sc + ": " + d)
wcsv(pd.DataFrame(CHAIN), "AB_Chain_Independent_ON_BASE.csv")
chk("S-tie", "独立", "PASS" if ntie == 0 else "FAIL", "供給能力との同値境界(|GDP−能力|<1e-6かつ不一致)の曖昧年次が無い（需要拘束・未充足の厳密不等式判定が一意）", f"曖昧年次={ntie}")
CH = pd.DataFrame(CHAIN)
# 他の連鎖
mc = {k: 0. for k in ("cap", "dep", "form", "avail", "ratio", "capf", "alloc", "price")}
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
            mc["ratio"] = max(mc["ratio"], abs(i.delivery_ratio[y] - min(1., r.real_gdp_trn[y] / r.desired_real_trn[y])))
            capf = 580. * i.technology[y] * i.disruption[y] * (((i.capital_open[y] - i.damage[y]) / (580. * K0S)) ** K_ELAS) * (i.labor_index[y] ** L_ELAS)
            mc["capf"] = max(mc["capf"], abs(i.capacity[y] - capf) / 1.)
            mc["alloc"] = max(mc["alloc"], abs(allocate(r.real_gdp_trn[y], i.delivery_ratio[y], i.available_orders[y], max(0., i.ordinary_authorized[y] - i.displaced[y]), wear, i.consumption_increment[y], i.allocation_protected_work[y]) - i.allocation_transfer[y]))
            mc["price"] = max(mc["price"], abs(r.nominal_gdp_trn[y] - r.real_gdp_trn[y] * r.implicit_gdp_deflator[y]))
for k, d in (("cap", "資本恒等式 K＝期首−減耗−損傷＋形成＋修復"), ("dep", "減耗＝0.0779022510×期首資本"), ("form", "全形成＝利用可能受注×納入比＋更新優先振替"), ("avail", "利用可能受注＝識別可能な通常受注＋max(0,政策純受注)"),
             ("ratio", "納入比＝min(1,実現GDP/希望需要)（需要拘束年は1）"), ("capf", "供給能力＝580×技術×攪乱×((期首資本−損傷)/K0)^0.35×労働指数^0.65"), ("alloc", "更新優先振替＝min(寄与者,未納通常受注,減耗不足)を自前実装で再計算"), ("price", "名目GDP＝実質GDP×デフレーター")):
    ok("S2-" + k, "独立", mc[k], LV if k not in ("ratio",) else IX * 10, "ON・OFF×3政策×29年（計174年次）: " + d)
anch = max(abs(raw(m, p).real_gdp_trn[2026] - 580) + abs(raw(m, p).nominal_gdp_trn[2026] - 600) + abs(ann(m, p).consumption_real_trn[2026] - 348) for m in ("ON", "OFF") for p in POLS)
ok("S2-anchor", "独立", anch, LV, "2026年アンカー（実質GDP580・名目GDP600・消費348）6系列")
# 予算上限・二重加算・弱化控除の非転用
viol = {k: 0 for k in ("over_frame", "over_cap", "neg", "double", "diverted")}
for m in ("ON", "OFF"):
    for ph in ("BASE", "VAT_OFF"):
        for p in POLS:
            r = raw(m, p, ph)
            for y in YRS[1:]:
                f, w, a = r.b5_b10_ordinary_finance[y], r.b5_b10_ordinary_wanted[y], r.b5_b10_ordinary_authorized[y]
                viol["over_frame"] += int(w > f + 1e-9); viol["over_cap"] += int(a > r.b5_b10_ordinary_funding_cap[y] + 1e-9); viol["neg"] += int(min(w, a) < -1e-12)
                if m == "ON":
                    nt = (1 - RES) * f; up, ad, de = r.b5_b10_b129_uplift[y], r.b5_b10_b129_expansion[y], r.b5_b10_b129_deduction[y]
                    viol["double"] += int(nt + up + ad > f + 1e-9)
                    viol["diverted"] += int(abs(w - (nt + up + ad - de)) > 1e-6)
chk("S3-envelope", "独立", "PASS" if viol["over_frame"] == 0 and viol["over_cap"] == 0 and viol["neg"] == 0 else "FAIL", "共有資金枠: 希望・決裁が資金枠（0.2576×前年GDP）を超えず、決裁が資金上限を超えず、負でない（ON・OFF×BASE/内部VAT_OFF×3政策×29年）", json.dumps(viol))
chk("S3-nodouble", "独立", "PASS" if viol["double"] == 0 else "FAIL", "二重加算なし: 中立希望＋A引上げ＋拡張加算が常に枠以下（ON×BASE/内部VAT_OFF 174年次）", f"違反={viol['double']}")
chk("S3-weakness", "独立", "PASS" if viol["diverted"] == 0 else "FAIL", "弱化控除は中立希望＋引上げ＋拡張から差し引くのみ（希望＝中立＋引上げ−控除＋拡張が全年成立し、控除を拡張の新規余地へ転用していない）", f"違反={viol['diverted']}")
# 拡張余地と控除の関係: 控除正かつ拡張正の年は？
both = [(p, y) for p in POLS for y in YRS[1:] if raw("ON", p).b5_b10_b129_deduction[y] > 1e-12 and raw("ON", p).b5_b10_b129_expansion[y] > 1e-12]
chk("S3-excl", "独立", "INFO", "弱化控除と拡張加算が同年に共存する年次（BASE）: 共存は構造上は可能だが実経路での件数を記録", f"共存年数={len(both)} {both[:6]}")

# ---- A条件の分類（ON BASE） ----
cls = []
for p in POLS:
    c = CH[CH.policy == p].set_index("year")
    for y in YRS[1:]:
        r = c.loc[y]
        if r.prior_demand_bound == 1: k = "A停止(前年需要拘束)"
        elif r.prior_wear <= 0: k = "初年又は前年減耗0"
        elif r.prior_wear <= r.neutral + 1e-12: k = "減耗≦中立希望(引上げ無し)"
        elif r.prior_wear >= r.frame: k = "減耗≧枠(枠まで引上げ)"
        else: k = "減耗が中立と枠の間(減耗まで引上げ)"
        cls.append(dict(policy=p, year=y, A_class=k, uplift=r.uplift))
cls = pd.DataFrame(cls); wcsv(cls, "A_Condition_Classes.csv")
sm = cls.groupby(["policy", "A_class"]).size().unstack(fill_value=0); wcsv(sm.reset_index(), "A_Condition_Class_Counts.csv")
ok("S3-Aclass", "独立", float(((cls.uplift > 1e-12) != cls.A_class.isin(["減耗が中立と枠の間(減耗まで引上げ)", "減耗≧枠(枠まで引上げ)"])).sum()), 0, "A引上げが正の年と、条件分類（前年非拘束かつ減耗>中立）が全87年次で一致")
# ラグの識別力: 別ラグを仮定した再計算が観測と不一致になるか
lagtest = {}
for lag in (0, 1, 2):
    bad = 0
    for p in POLS:
        r = raw("ON", p); c = CH[CH.policy == p].set_index("year")
        for y in YRS[1:]:
            d = r.b5_b10_depreciation; w = d[y - lag] if (y - lag) in d.index else 0.
            bnd = (r.desired_real_trn[y - 1] < r.supply_potential_real_trn[y - 1]) if y > 2026 else False
            nt = c.neutral[y]; up = max(0., min(c.frame[y], w) - nt) if not bnd else 0.
            bad += int(abs(up - r.b5_b10_b129_uplift[y]) > 1e-9)
    lagtest[lag] = bad
chk("S3-Alag", "独立", "PASS" if lagtest[1] == 0 and lagtest[0] > 0 and lagtest[2] > 0 else "FAIL", "Aのラグが『前年(1年前)減耗』であることの識別: ラグ1のみ全年一致、ラグ0・ラグ2では不一致年が生じる（検定の識別力あり）", f"不一致年数 ラグ0={lagtest[0]} ラグ1={lagtest[1]} ラグ2={lagtest[2]}")
lt2 = {}
for variant in ("lag1", "lag2", "lag0"):
    bad = 0
    for p in POLS:
        r = raw("ON", p); c = CH[CH.policy == p].set_index("year")
        for y in YRS[1:]:
            lag = {"lag1": 1, "lag2": 2, "lag0": 0}[variant]; yy = y - lag
            bnd = (r.desired_real_trn[yy] < r.supply_potential_real_trn[yy]) if yy >= 2026 else False
            bad += int(int(bnd) != int(c.prior_demand_bound[y]))
    lt2[variant] = bad
chk("S3-Bound-lag", "独立", "PASS" if lt2["lag1"] == 0 else "FAIL", "A停止条件のラグ: 前年の需要拘束のみ参照（ラグ1が全年一致）。ラグ0・2との差異は需要拘束への移行が1回(N3 2035)のため識別力は限定的（参考）", json.dumps(lt2))
# Bのラグ・境界
lv_bad = {}
for lagset in ((1, 2), (0, 1), (2, 3)):
    bad = 0
    for p in POLS:
        r = raw("ON", p); c = CH[CH.policy == p].set_index("year")
        un = {y: unmet(r.desired_real_trn[y], r.real_gdp_trn[y], r.supply_potential_real_trn[y]) for y in YRS}
        for y in YRS[1:]:
            a, b = y - lagset[0], y - lagset[1]
            lv = min(un.get(a, 0.) if a >= 2026 else 0., un.get(b, 0.) if b >= 2026 else 0.) if (y - lagset[1]) >= 2026 or lagset[1] <= 2 else 0.
            lv = min(un[a], un[b]) if (a >= 2026 and b >= 2026) else 0.
            bad += int(abs(lv - r.b5_b10_b129_level[y]) > 1e-9)
    lv_bad[lagset] = bad
chk("S3-Blag", "独立", "PASS" if lv_bad[(1, 2)] == 0 and lv_bad[(0, 1)] > 0 else "FAIL", "Bのラグ: 直前2年(t−1,t−2)の最小値のみが全年一致、(t,t−1)や(t−2,t−3)では不一致（識別力あり）。初年・第2年は履歴不足で0", json.dumps({str(k): v for k, v in lv_bad.items()}))
chk("S3-Bmax", "独立", "INFO", "B: 適用信号=max(持続伸び,持続水準)。実経路では持続伸び信号が全年0のため、max採用で伸びが勝つ分岐は実経路に現れない（水準信号が常に採用）。max分岐は自前模式試験でのみ確認", f"持続伸び>0の年数={(CH.growth > 1e-12).sum()} 水準>0の年数={(CH.level > 1e-12).sum()}")
sat = CH[(CH.level > 0.05) & (CH.policy != 'N3')]
chk("S3-Bsat", "INFO", "INFO", "Bの飽和: 2×水準が0.10以上(水準≧0.05)の年は拡張加算が上限0.10×枠に達する。各政策で水準≧0.05の年数を記録（飽和下ではBは水準の大きさでなく有無のスイッチとして働く）", f"SQ={(CH[(CH.policy=='SQ')].level>=0.05).sum()} F={(CH[(CH.policy=='F')].level>=0.05).sum()} N3={(CH[(CH.policy=='N3')].level>=0.05).sum()}")

# ---- 模式（境界）試験: 自前関数、動学の実証ではない ----
bt = []
def bcase(name, **kw):
    nt, up, sg, de, ad, w = wanted_fn(**kw); bt.append(dict(case=name, **kw, neutral=nt, uplift=up, signal=sg, deduction=de, expansion=ad, wanted=w))
bcase("初年(履歴なし・前年減耗0)", frame=100, wear_prev=0, bound_prev=False, growth=0, level=0, weak=0, a=True, b=True)
bcase("前年減耗ゼロ", frame=100, wear_prev=0, bound_prev=False, growth=0, level=.07, weak=0, a=True, b=True)
bcase("A: 減耗が中立と枠の間", frame=100, wear_prev=95, bound_prev=False, growth=0, level=0, weak=0, a=True, b=False)
bcase("A: 減耗＞枠(枠超過)", frame=100, wear_prev=130, bound_prev=False, growth=0, level=0, weak=0, a=True, b=False)
bcase("A: 前年需要拘束なら停止", frame=100, wear_prev=95, bound_prev=True, growth=0, level=0, weak=0, a=True, b=False)
bcase("A: 減耗≦中立(引上げ無し)", frame=100, wear_prev=85, bound_prev=False, growth=0, level=0, weak=0, a=True, b=False)
bcase("Bのみ: 水準0.03", frame=100, wear_prev=95, bound_prev=False, growth=0, level=.03, weak=0, a=False, b=True)
bcase("Bのみ: 水準0.08(飽和)", frame=100, wear_prev=95, bound_prev=False, growth=0, level=.08, weak=0, a=False, b=True)
bcase("max: 伸び0.04＞水準0.02", frame=100, wear_prev=0, bound_prev=False, growth=.04, level=.02, weak=0, a=False, b=True)
bcase("max: 水準0.04＞伸び0.01", frame=100, wear_prev=0, bound_prev=False, growth=.01, level=.04, weak=0, a=False, b=True)
bcase("B無効: 水準を無視", frame=100, wear_prev=0, bound_prev=False, growth=.01, level=.09, weak=0, a=False, b=False)
bcase("共有枠: A満額後はBの余地なし", frame=100, wear_prev=100, bound_prev=False, growth=0, level=.09, weak=0, a=True, b=True)
bcase("共有枠: A中程度後のB余地", frame=100, wear_prev=93, bound_prev=False, growth=0, level=.09, weak=0, a=True, b=True)
bcase("弱化控除(0.35上限)と併存", frame=100, wear_prev=95, bound_prev=False, growth=0, level=.09, weak=.3, a=True, b=True)
bcase("需要拘束下(A停止・B水準0): 中立−控除のみ", frame=100, wear_prev=95, bound_prev=True, growth=0, level=0, weak=.1, a=True, b=True)
BT = pd.DataFrame(bt); wcsv(BT, "Boundary_Model_Tests.csv")
rng = np.random.default_rng(20261219); bad = 0
for _ in range(200000):
    f = rng.uniform(1, 200); wr = rng.uniform(0, 2 * f) * (rng.random() > .1); bd = rng.random() < .3; g = rng.uniform(0, .2) * (rng.random() > .5); lv = rng.uniform(0, .2) * (rng.random() > .3); wk = rng.uniform(0, .3) * (rng.random() > .5)
    for a, b in ((1, 1), (1, 0), (0, 1), (0, 0)):
        nt, up, sg, de, ad, w = wanted_fn(f, wr, bd, g, lv, wk, bool(a), bool(b))
        if nt + up + ad > f + 1e-9 or w < nt - de - 1e-9 or up < -1e-12 or ad < -1e-12 or (not a and up != 0) or (bd and up != 0) or (not b and sg != g): bad += 1
        if a and not b:
            _, _, _, _, ad0, _ = wanted_fn(f, wr, bd, g, 0., wk, True, False)
            if abs(ad0 - ad) > 1e-12: bad += 1
chk("M0-invariants", "INFO", "PASS" if bad == 0 else "FAIL", "模式試験（自前関数・乱数80万式評価）: 中立+引上げ+拡張≦枠、希望≧中立−控除、Aスイッチ無効/前年拘束で引上げ0、B無効で信号=伸び、B水準はAのみの結果に影響しない。静的算術であり動学実証ではない", f"違反={bad}")
exp_cases = {"初年(履歴なし・前年減耗0)": (0, 0, 90 + 0), "A: 減耗＞枠(枠超過)": (10, 0, 100), "A: 前年需要拘束なら停止": (0, 0, 90), "A: 減耗が中立と枠の間": (5, 0, 95),
             "共有枠: A満額後はBの余地なし": (10, 0, 100), "需要拘束下(A停止・B水準0): 中立−控除のみ": (0, 0, 90 - 20), "Bのみ: 水準0.08(飽和)": (0, 10, 100)}
mm = max(abs((BT[BT.case == k].uplift.iloc[0], BT[BT.case == k].expansion.iloc[0], BT[BT.case == k].wanted.iloc[0])[i] - v[i]) for k, v in exp_cases.items() for i in range(3))
ok("M0-cases", "INFO", mm, IX, "模式試験の手計算値との照合（初年0、枠超過で枠まで、前年拘束で停止、共有枠、需要拘束下は中立−控除など）7例×3量")

# ================= M: 静的算術（A単独・B単独・A/B同時）の再構成 =================
STAT = []
for p in POLS:
    for ph in ("BASE", "VAT_OFF"):
        r = raw("OFF", p, ph); hist = []; sh = [0., 0.]; wh = [0., 0.]; ls = lo = 580.
        for y in YRS:
            gdp, des, cap, dep = r.real_gdp_trn[y], r.desired_real_trn[y], r.supply_potential_real_trn[y], r.b5_b10_depreciation[y]
            u = gdp / cap; sg = gdp / ls - 1.; og = des / lo - 1.
            growth, weak = min(sh[-2:]), min(wh[-2:]); fin = 0. if y == 2026 else CAPSH * ls
            wp, bp = (hist[-1][0], hist[-1][1]) if hist else (0., False)
            lv = min(hist[-1][2], hist[-2][2]) if len(hist) >= 2 else 0.
            base_w = 0. if y == 2026 else fin * (1 - RES - min(SLOW, 2 * weak) + min(RES, 2 * growth))
            res = {k: (0. if y == 2026 else wanted_fn(fin, wp, bp, growth, lv, weak, a, b)[5]) for k, (a, b) in {"A": (1, 0), "B": (0, 1), "AB": (1, 1)}.items()}
            STAT.append(dict(phase=ph, policy=p, year=y, binding=("ANCHOR" if y == 2026 else "DEMAND" if des < cap else "SUPPLY"), frame=fin, wear_prev=wp, prior_bound=int(bp), level=lv, weak=weak, wanted_B128=r.b5_b10_ordinary_wanted[y], base_check=base_w,
                             A_only_wanted=res["A"], B_only_wanted=res["B"], AB_wanted=res["AB"], dA=res["A"] - base_w, dB=res["B"] - base_w, dAB=res["AB"] - base_w))
            cur = max(0., min(sg, og, u) - max(0., 1. - u)); wc = min(max(0., 1. - u), max(0., -og, -sg))
            hist.append((dep, des < cap, unmet(des, gdp, cap))); sh.append(cur); wh.append(wc); ls, lo = gdp, des
ST = pd.DataFrame(STAT); wcsv(ST, "Static_AB_Independent.csv")
ok("M1-base", "独立", float((ST.wanted_B128 - ST.base_check).abs().max()), LV, "静的再構成の基準式: B12-8固定ON台帳の希望額（BASE・内部VAT_OFF）を自前式で再現")
dl = pd.read_csv(P("T", "Static_AB_D.csv")); mdl = 0.
for p in POLS:
    s = ST[(ST.phase == "BASE") & (ST.policy == p)].set_index("year")
    d = dl[(dl.policy == p) & (dl.scenario == "BASE")].set_index("year")
    for a, b in (("A_only_wanted", "A_only_wanted"), ("B_only_wanted", "B_only_wanted"), ("AB_wanted_same_state", "AB_wanted")):
        mdl = max(mdl, float((d[a] - s[b]).abs().max()))
ok("M2-delivered", "独立", mdl, LV, "納品Static_AB_D.csv（BASE 90行）のA単独/B単独/A・B同時の希望額を自前の静的再構成と照合")
REPS = {"SQ": ((17, 79.0753), (27, 248.9486), (27, 328.0239)), "F": ((17, 85.9354), (27, 313.2970), (27, 376.9291)), "N3": ((0, 0.0), (7, 64.1665), (7, 64.1665))}
rr = []
for p in POLS:
    s = ST[(ST.phase == "BASE") & (ST.policy == p)]
    for (lbl, col), (n_, v_) in zip((("A", "dA"), ("B", "dB"), ("AB", "dAB")), REPS[p]):
        n = int((s[col] > 1e-9).sum()); v = float(s[col].clip(lower=0).sum())
        rr.append(dict(policy=p, case=lbl, n_years=n, sum_wanted_increase=v, report_n=n_, report_sum=v_, ok=(n == n_ and abs(v - v_) <= RND4)))
RR = pd.DataFrame(rr); wcsv(RR, "Static_AB_Report_Recount.csv")
chk("M3-recount", "独立", "PASS" if RR.ok.all() else "FAIL", "報告の静的表（A単独/B単独/A・B同時の年数と年次希望差合計、SQ・F・N3）9組を自前再集計と照合（±0.00051）", f"{int(RR.ok.sum())}/9")
chk("M4-nature", "INFO", "INFO", "静的算術の性格: 希望額差の合計は『固定B12-8の状態を所与とした年次の希望額の差』であり、投資→資本→翌年需要の更新を含まない。動学の増分（ON−OFF）とは別物で、A/Bの個別動学効果は本検算でも新規実行をしないため識別しない", "")
pair = ST[(ST.phase == "BASE")].copy(); pair["sub"] = pair.dAB - pair.dA - pair.dB
chk("M5-interact", "INFO", "INFO", "静的に見たA・Bの相互作用: dAB−dA−dB<0は共有枠で上限が掛かる年。共有枠が効く年数と合計を記録（A・Bの単純加算は成立しない）", "; ".join(f"{p}: 年数={(pair[(pair.policy==p)]['sub']<-1e-9).sum()} 合計={pair[(pair.policy==p)]['sub'].sum():.4f}" for p in POLS))

# ================= C: 件数・累積不足の再集計 =================
def wear_of(m, p): return inv(m, p).depreciation
def shortfall(m, p):
    i = inv(m, p).iloc[1:]; return (i.depreciation - i.formation).clip(lower=0.)
REPC = {"SQ": dict(n=(21, 4), s=(72.9795, 5.0901)), "F": dict(n=(15, 2), s=(44.0078, 2.8243)), "N3": dict(n=(22, 21), s=(174.1733, 202.8241))}
cr = []
for p in POLS:
    so, sn = shortfall("OFF", p), shortfall("ON", p)
    ncnt = (int((so > 1e-9).sum()), int((sn > 1e-9).sum())); sums = (float(so.sum()), float(sn.sum()))
    cr.append(dict(policy=p, years_OFF=ncnt[0], years_ON=ncnt[1], cum_OFF=sums[0], cum_ON=sums[1], report_years=REPC[p]["n"], report_cum=REPC[p]["s"], ok=(ncnt == REPC[p]["n"] and abs(sums[0] - REPC[p]["s"][0]) <= RND4 and abs(sums[1] - REPC[p]["s"][1]) <= RND4),
                   cum_ON_gt_1e6=int((sn > 1e-6).sum())))
CR = pd.DataFrame(cr); wcsv(CR, "Cumulative_Shortfall_Recount.csv")
chk("C1", "独立", "PASS" if CR.ok.all() else "FAIL", "全形成<減耗の年数と累積更新不足（SQ 21→4・72.9795→5.0901、F 15→2・44.0078→2.8243、N3 22→21・174.1733→202.8241）を台帳から独立再集計", CR.round(4).to_json(orient="records", force_ascii=False))
n3on, n3off = inv("ON", "N3"), inv("OFF", "N3")
# N3 需要拘束
bn = {m: [y for y in YRS[1:] if raw(m, "N3").desired_real_trn[y] < raw(m, "N3").supply_potential_real_trn[y]] for m in ("ON", "OFF")}
chk("C2", "独立", "PASS" if bn["ON"] == list(range(2035, 2056)) and bn["OFF"] == list(range(2035, 2056)) else "FAIL", "N3の需要拘束は ON・OFF とも2035年から2055年の21年連続（供給拘束へ復帰しない）", f"ON={bn['ON'][0]}-{bn['ON'][-1]}({len(bn['ON'])}年) OFF={bn['OFF'][0]}-{bn['OFF'][-1]}({len(bn['OFF'])}年)")
upl = CH[CH.policy == "N3"].uplift.sum(); upc = {p: int((CH[CH.policy == p].uplift > 1e-12).sum()) for p in POLS}; exc = {p: int((CH[CH.policy == p].expansion_add > 1e-12).sum()) for p in POLS}
chk("C3", "独立", "PASS" if upl == 0 and upc == {"SQ": 20, "F": 20, "N3": 0} and exc == {"SQ": 24, "F": 24, "N3": 7} else "FAIL", "A引上げが正の年数 SQ20・F20・N3 0、拡張加算が正の年数 SQ24・F24・N3 7（報告表と一致）、N3でAは全期間0", f"uplift年数={upc} 拡張年数={exc}")
fu = {p: (int(CH[(CH.policy == p) & (CH.uplift > 1e-12)].year.min()) if upc[p] else None, int(CH[(CH.policy == p) & (CH.expansion_add > 1e-12)].year.min())) for p in POLS}
chk("C4", "独立", "PASS" if fu == {"SQ": (2036, 2029), "F": (2036, 2029), "N3": (None, 2029)} else "FAIL", "A初年は SQ・F=2036年、N3=なし。拡張加算の初年は3政策とも2029年", json.dumps(fu))
mu = {p: (float((raw("OFF", p).real_gdp_trn / raw("OFF", p).supply_potential_real_trn).iloc[1:].min()), float((raw("ON", p).real_gdp_trn / raw("ON", p).supply_potential_real_trn).iloc[1:].min())) for p in POLS}
chk("C5-minutil", "独立", "PASS" if abs(mu["N3"][0] - .910856) < 1e-6 and abs(mu["N3"][1] - .909379) < 1e-6 and abs(mu["SQ"][1] - 1.) < 1e-12 else "FAIL", "N3最低稼働率 91.0856%→90.9379%（低下）、SQ・Fは100%", json.dumps({k: [round(x, 6) for x in v] for k, v in mu.items()}))
# 2055 値の照合
REP55 = {"SQ": dict(gdp=(496.5374, 510.3508), K=(1573.5095, 1710.1267), KY=(3.1690, 3.3509)), "F": dict(gdp=(501.4146, 513.0211), K=(1602.4812, 1719.1758), KY=(3.1959, 3.3511)), "N3": dict(gdp=(444.6481, 445.3267), K=(1489.8174, 1500.1810), KY=(3.3505, 3.3687))}
m55 = 0.
for p in POLS:
    for i_, m in enumerate(("OFF", "ON")):
        g = raw(m, p).real_gdp_trn[2055]; K = inv(m, p).capital_close[2055]
        m55 = max(m55, abs(g - REP55[p]["gdp"][i_]), abs(K - REP55[p]["K"][i_]), abs(K / g - REP55[p]["KY"][i_]))
ok("C6", "独立", m55, RND4, "2055年の実質GDP・期末資本・資本/GDPの報告表（3政策×B12-8/ON）18値を台帳から照合（±0.00051）")
n3 = {}
for m in ("OFF", "ON"):
    i = inv(m, "N3"); n3[m] = (i.depreciation[2055], i.formation[2055], i.depreciation[2055] - i.formation[2055])
okn3 = abs(n3["ON"][0] - 117.9198) < RND4 and abs(n3["ON"][1] - 104.4115) < RND4 and abs(n3["ON"][2] - 13.5083) < RND4
dcap = raw("ON", "N3").supply_potential_real_trn[2055] - raw("OFF", "N3").supply_potential_real_trn[2055]; ddes = raw("ON", "N3").desired_real_trn[2055] - raw("OFF", "N3").desired_real_trn[2055]
chk("C7", "独立", "PASS" if okn3 and abs(dcap - 1.2554) < RND4 and abs(ddes - 0.6785) < RND4 else "FAIL", "N3 2055年: 減耗117.9198、全形成104.4115、全体不足13.5083、供給能力差+1.2554、希望需要差+0.6785", f"減耗={n3['ON'][0]:.4f} 形成={n3['ON'][1]:.4f} 不足={n3['ON'][2]:.4f} Δ能力={dcap:.4f} Δ需要={ddes:.4f}")
ff = {}
for p in ("SQ", "F"):
    i = inv("ON", p); ff[p] = (((i.capital_open[2055] - i.damage[2055]) / (580 * K0S)) ** K_ELAS, i.labor_index[2055] ** L_ELAS)
chk("C8", "独立", "PASS" if abs(ff["SQ"][0] - 1.01349) < 5.1e-6 and abs(ff["F"][0] - 1.01524) < 5.1e-6 and abs(ff["SQ"][1] - .86820) < 5.1e-6 and abs(ff["F"][1] - .87125) < 5.1e-6 else "FAIL", "SQ・F(ON) 2055年の資本寄与係数1.01349・1.01524、労働寄与係数0.86820・0.87125（2026年基準1）", json.dumps({k: [round(x, 5) for x in v] for k, v in ff.items()}))

# ================= D: 年次分解（ON−OFF）と資本差・累積不足の関係 =================
DEC = []
for p in POLS:
    a, b = inv("ON", p), inv("OFF", p); ra, rb = raw("ON", p), raw("OFF", p)
    cum = 0.
    for y in YRS[1:]:
        dfm = a.formation[y] - b.formation[y]; ddp = a.depreciation[y] - b.depreciation[y]; ddm = a.damage[y] - b.damage[y]; drp = a.repair[y] - b.repair[y]
        net = dfm - ddp - ddm + drp; cum += net
        DEC.append(dict(policy=p, year=y, d_wanted=ra.b5_b10_ordinary_wanted[y] - rb.b5_b10_ordinary_wanted[y], d_authorized=ra.b5_b10_ordinary_authorized[y] - rb.b5_b10_ordinary_authorized[y], d_ordinary_delivered=ra.b5_b10_ordinary_preallocation_delivered[y] - rb.b5_b10_ordinary_preallocation_delivered[y],
                        d_transfer=a.allocation_transfer[y] - b.allocation_transfer[y], d_policy_orders_delivered=(max(0., a.policy_net_orders[y]) * a.delivery_ratio[y]) - (max(0., b.policy_net_orders[y]) * b.delivery_ratio[y]), d_total_formation=dfm, d_depreciation=ddp, d_net_formation=dfm - ddp,
                        d_total_shortfall=max(0., a.depreciation[y] - a.formation[y]) - max(0., b.depreciation[y] - b.formation[y]), d_capital_close=a.capital_close[y] - b.capital_close[y], cum_net_formation_diff=cum,
                        binding_ON="DEMAND" if ra.desired_real_trn[y] < ra.supply_potential_real_trn[y] else "SUPPLY", wanted_ON=ra.b5_b10_ordinary_wanted[y], wanted_OFF=rb.b5_b10_ordinary_wanted[y], wear_ON=a.depreciation[y], wear_OFF=b.depreciation[y]))
DEC = pd.DataFrame(DEC); wcsv(DEC, "Year_Decomposition_ON_minus_OFF.csv")
ok("D1", "独立", float(max((DEC.d_capital_close - DEC.cum_net_formation_diff).abs().max(), 0.)), LV, "資本残高差(ON−OFF)＝形成差−減耗差−損傷差＋修復差の累積（3政策×29年。期首2026は共通）")
ok("D2", "独立", float((DEC.d_total_formation - (DEC.d_ordinary_delivered + DEC.d_transfer + DEC.d_policy_orders_delivered)).abs().max()), LV, "全形成差＝通常識別受注の納入差＋更新優先振替差＋正の政策純受注の納入差（年次分解の閉合）")
dsr = []
for p in POLS:
    for m in ("OFF", "ON"):
        i = inv(m, p).iloc[1:]; net = i.formation - i.depreciation
        dsr.append(dict(policy=p, version=m, sum_shortfall=float((-net).clip(lower=0).sum()), sum_surplus=float(net.clip(lower=0).sum()), sum_net_formation=float(net.sum()), K2026=inv(m, p).capital_close[2026], K2055=inv(m, p).capital_close[2055], dK=inv(m, p).capital_close[2055] - inv(m, p).capital_close[2026], sum_damage_minus_repair=float((inv(m, p).damage.iloc[1:] - inv(m, p).repair.iloc[1:]).sum())))
DSR = pd.DataFrame(dsr); wcsv(DSR, "Capital_Balance_vs_Cumulative_Shortfall.csv")
ok("D3", "独立", float((DSR.dK - (DSR.sum_net_formation - DSR.sum_damage_minus_repair)).abs().max()), LV, "資本残高の変化＝Σ(全形成−減耗)−Σ(損傷−修復)＝Σ余剰−Σ不足−Σ(損傷−修復)（累積不足の増減だけでは資本差を説明しない: 余剰側と損傷を含む）")
n3s = DSR[DSR.policy == "N3"].set_index("version")
chk("D4", "INFO", "INFO", "N3の資本残高: ON−OFF=+10.36兆円でも累積更新不足はON側が+28.65兆円大きい。両立する理由は不足が需要拘束後(2035〜)に集中し、2029〜2034年のB拡張加算による形成増(余剰側)が先行するため。年次分割は N3_Split.csv",
    f"累積不足 OFF={n3s.sum_shortfall['OFF']:.4f} ON={n3s.sum_shortfall['ON']:.4f}; 余剰 OFF={n3s.sum_surplus['OFF']:.4f} ON={n3s.sum_surplus['ON']:.4f}; ΔK={n3s.K2055['ON']-n3s.K2055['OFF']:.4f}")
sp = []
for lbl, ys in (("2027-2034(需要拘束前)", range(2027, 2035)), ("2035-2055(需要拘束後)", range(2035, 2056))):
    d = DEC[(DEC.policy == "N3") & (DEC.year.isin(list(ys)))]
    sp.append(dict(period=lbl, d_wanted=d.d_wanted.sum(), d_total_formation=d.d_total_formation.sum(), d_depreciation=d.d_depreciation.sum(), d_net_formation=d.d_net_formation.sum(), d_total_shortfall=d.d_total_shortfall.sum()))
SPL = pd.DataFrame(sp); wcsv(SPL, "N3_Split.csv")
ok("D5", "独立", abs(SPL.d_net_formation.sum() - (n3s.dK["ON"] - n3s.dK["OFF"])), LV, "N3: 前後2期間の純形成差合計＝資本残高差（+10.36）。期間分割が閉合")
# N3の不足増加の原因（需要拘束後の年次: 希望の方向）
d35 = DEC[(DEC.policy == "N3") & (DEC.year >= 2035)]
chk("D6", "INFO", "INFO", "N3需要拘束後(2035〜2055)の ON−OFF 合計: 希望差・全形成差は小さい一方、減耗差が大きく、不足差の主因は『希望の低下』ではなく『前期に積んだ資本による減耗の増加』。需要拘束後の希望は中立希望−弱化控除（枠は前年GDP連動）で、資本残高(減耗)には連動しない",
    f"Σd_wanted={d35.d_wanted.sum():.4f} Σd_formation={d35.d_total_formation.sum():.4f} Σd_depreciation={d35.d_depreciation.sum():.4f} Σd_shortfall={d35.d_total_shortfall.sum():.4f}")
ko = inv("ON", "N3").capital_open - inv("OFF", "N3").capital_open
ok("D7", "独立", abs(d35.d_depreciation.sum() - DELTA * float(ko.loc[2035:2055].sum())), LV, "N3需要拘束後の減耗差合計＝0.0779022510×期首資本差の合計（減耗は資本残高に比例。恒等式の独立確認）")
kk = n3on_k = inv("ON", "N3").capital_open; kf = inv("OFF", "N3").capital_open
chk("D8", "INFO", "INFO", "N3の資本差の時間推移: 期首資本差(ON−OFF)の2034・2035・2040・2055年。拡張加算期(2029〜2035)に積んだ資本差が需要拘束後に減耗差を生み続ける", " ".join(f"{y}:{kk[y]-kf[y]:+.3f}" for y in (2030, 2034, 2035, 2040, 2045, 2055)))

# ================= E: N3「需要拘束でAが止まる」寄与（静的算術＋観測経路） =================
EN = []
for y in YRS[1:]:
    c = CH[(CH.policy == "N3") & (CH.year == y)].iloc[0]; r = raw("ON", "N3"); i = inv("ON", "N3")
    wear_now = i.depreciation[y]; wear_prev = c.prior_wear
    pot = max(0., min(c.frame, wear_prev) - c.neutral)  # Aが停止しない場合の引上げ(静的)
    wanted_obs = c.wanted; gap_env = max(0., min(c.frame, wear_now) - wanted_obs)
    EN.append(dict(year=y, binding="DEMAND" if r.desired_real_trn[y] < r.supply_potential_real_trn[y] else "SUPPLY", prior_demand_bound=int(c.prior_demand_bound), frame=c.frame, neutral=c.neutral, wanted_obs=wanted_obs, weak_deduction=c.weak_deduction, wear_prev=wear_prev, wear_now=wear_now, A_uplift_observed=c.uplift,
                   A_uplift_if_not_stopped_static=pot, A_blocked_amount=pot if c.prior_demand_bound else 0., within_envelope_gap_to_current_wear=gap_env, frame_minus_wear_now=c.frame - wear_now, total_formation=i.formation[y], total_shortfall=max(0., wear_now - i.formation[y]), utilization=r.real_gdp_trn[y] / r.supply_potential_real_trn[y]))
EN = pd.DataFrame(EN); wcsv(EN, "N3_A_Stop_Static_Arithmetic.csv")
blk = EN[EN.prior_demand_bound == 1]
chk("E1", "INFO", "INFO", "N3: 『需要拘束でAが停止』の静的算術上限＝停止していなければ付いた引上げ額の合計（前年減耗が中立希望を超える年のみ正）。静的であり、実際に付いた場合の投資・資本・翌年需要への動学効果は未識別",
    f"停止年数={len(blk)} 停止年のうち引上げ静的額>0の年数={(blk.A_blocked_amount>1e-9).sum()} 静的合計={blk.A_blocked_amount.sum():.4f}兆円 / 現減耗まで枠内で届く余地の合計(需要拘束後)={EN[EN.year>=2036].within_envelope_gap_to_current_wear.sum():.4f}兆円 / 全体不足(2036〜)={EN[EN.year>=2036].total_shortfall.sum():.4f}")
pre = EN[EN.year <= 2035]
chk("E2", "独立", "PASS" if (pre.A_uplift_observed == 0).all() and (pre.wear_prev <= pre.neutral + 1e-12).sum() >= 1 else "FAIL", "N3で需要拘束(2035)前にAが一度も発動しなかった理由: 前年減耗が中立希望(0.9×枠)以下だった年が大半（引上げは前年減耗＞中立希望のときのみ）。拘束前の2027〜2035で不発火の年の内訳", f"拘束前{len(pre)}年: 減耗≦中立={int((pre.wear_prev<=pre.neutral+1e-12).sum())}年 前年拘束={int(pre.prior_demand_bound.sum())}年 減耗>中立なのに不発火={int(((pre.wear_prev>pre.neutral+1e-12)&(pre.A_uplift_observed==0)&(pre.prior_demand_bound==0)).sum())}年")
wr = EN[EN.year >= 2036]
chk("E4", "INFO", "INFO", "N3(ON)需要拘束後2036〜2055の希望/当年減耗の比: 希望が当年減耗を下回る年数と比の範囲。維持更新の希望が減耗に届かない構造（希望は枠×0.90−弱化控除）", f"希望<減耗={int((wr.wanted_obs<wr.wear_now).sum())}/{len(wr)}年 比の最小={float((wr.wanted_obs/wr.wear_now).min()):.4f} 最大={float((wr.wanted_obs/wr.wear_now).max()):.4f}")
envn = EN[EN.year >= 2036]
chk("E3", "INFO", "INFO", "N3: 需要拘束後の資金枠と減耗の関係。枠＞その年の減耗の年数・枠＜減耗の年数。枠が減耗に届かない年は既存枠内では維持更新が成立せず、新規資金なしの改定では不足が残る(B12-8所見の再確認)", f"枠>減耗={int((envn.frame_minus_wear_now>0).sum())}年 枠<減耗={int((envn.frame_minus_wear_now<0).sum())}年 (2036-2055)")

# ================= F: 2055年の会計再集計・VAT補助効果 =================
def lev(m, p, col, y=2055, src="ann"): return (ann(m, p) if src == "ann" else inv(m, p))[col][y]
REPF = {("SQ", "consumption_real_trn"): 1.2051, ("F", "consumption_real_trn"): 2.1025, ("N3", "consumption_real_trn"): .6170, ("SQ", "household_real_resources"): 3.4300, ("F", "household_real_resources"): 2.8597, ("N3", "household_real_resources"): 1.2583,
        ("SQ", "gg_pb"): 2.3049, ("F", "gg_pb"): .8880, ("N3", "gg_pb"): -.6625}
mf = 0.; FR = []
for (p, c), v in REPF.items():
    d = lev("ON", p, c) - lev("OFF", p, c); mf = max(mf, abs(d - v)); FR.append(dict(policy=p, item=c, ON_minus_OFF_2055=d, report=v))
for p in POLS:
    for c in ("real_gdp_trn", "consumption_real_trn", "household_real_resources", "gg_pb", "central_uncovered_need", "central_debt", "tax_revenue_trn"):
        FR.append(dict(policy=p, item=c + "_cum2027_2055", ON_minus_OFF_2055=float((ann("ON", p)[c].iloc[1:] - ann("OFF", p)[c].iloc[1:]).sum()), report=""))
        if c in ("central_uncovered_need", "real_gdp_trn"): FR.append(dict(policy=p, item=c + "_2055_ON_level", ON_minus_OFF_2055=lev("ON", p, c), report=""))
wcsv(pd.DataFrame(FR), "Report_Retally_2055.csv")
ok("F1", "独立", mf, RND4, "2055年のON−OFF差: 消費(+1.2051/+2.1025/+0.6170)・家計実質資源(+3.4300/+2.8597/+1.2583)・PB(+2.3049/+0.8880/−0.6625)を台帳から再集計（9値、±0.00051）")
fun = (lev("ON", "F", "central_uncovered_need"), lev("OFF", "F", "central_uncovered_need"))
chk("F2", "INFO", "INFO", "Fの中央未充当: 報告『−0.4726』の対象を台帳で確認（2055年のON水準・OFF水準・差）。報告表現が水準か差かは本文の曖昧さ", f"ON={fun[0]:.4f} OFF={fun[1]:.4f} 差={fun[0]-fun[1]:.4f}")
vt = []
for p in POLS:
    for m in ("ON", "OFF"):
        b = raw(m, p, "BASE"); v = raw(m, p, "VAT_OFF")
        vt.append(dict(policy=p, version=m, gdp_BASE_2055=b.real_gdp_trn[2055], gdp_VATOFF_2055=v.real_gdp_trn[2055], gdp_BASE_minus_VATOFF=b.real_gdp_trn[2055] - v.real_gdp_trn[2055], K_BASE=b.b5_b10_capital_close[2055], K_VATOFF=v.b5_b10_capital_close[2055]))
VT = pd.DataFrame(vt); 
for p in POLS:
    s = VT[VT.policy == p].set_index("version"); VT.loc[VT.policy == p, "dON_OFF_BASE"] = s.gdp_BASE_2055["ON"] - s.gdp_BASE_2055["OFF"]; VT.loc[VT.policy == p, "dON_OFF_VATOFF"] = s.gdp_VATOFF_2055["ON"] - s.gdp_VATOFF_2055["OFF"]
wcsv(VT, "VAT_Auxiliary_Comparison.csv")
chk("F3", "INFO", "INFO", "FのVAT補助効果: A/Bは内部VAT_OFF補助計算にも同一式で適用されるため、Fの結果に含まれる『VAT残余変化』をA/Bの直接効果と分離できない（B12-8のV4と同じ留保）。ON−OFFの2055実質GDP差を BASE と内部VAT_OFF で並記",
    "; ".join(f"{p}: BASE={VT[(VT.policy==p)].dON_OFF_BASE.iloc[0]:.4f} VAT_OFF={VT[(VT.policy==p)].dON_OFF_VATOFF.iloc[0]:.4f}" for p in POLS))

# ================= G: 資本深化・設備余剰・労働減少のリスク（静的指標） =================
G = []
for p in POLS:
    for m in ("OFF", "ON"):
        i = inv(m, p); r = raw(m, p)
        for y in (2026, 2030, 2035, 2040, 2045, 2050, 2055):
            K = i.capital_open[y] - i.damage[y]; cap = i.capacity[y]; Y = r.real_gdp_trn[y]; D = r.desired_real_trn[y]
            Kreq_D = 580 * K0S * (D / (580. * i.technology[y] * i.disruption[y] * i.labor_index[y] ** L_ELAS)) ** (1 / K_ELAS) if y > 2026 else K
            Kreq_Y = 580 * K0S * (Y / (580. * i.technology[y] * i.disruption[y] * i.labor_index[y] ** L_ELAS)) ** (1 / K_ELAS) if y > 2026 else K
            G.append(dict(policy=p, version=m, year=y, K_eff=K, capital_GDP=i.capital_close[y] / Y, labor_index=i.labor_index[y], K_per_labor_index=K / i.labor_index[y] / (580 * K0S), capital_factor=(K / (580 * K0S)) ** K_ELAS, labor_factor=i.labor_index[y] ** L_ELAS,
                          utilization=Y / cap, spare_capacity_share=1 - Y / cap, desired_over_capacity=D / cap - 1., mpk_gross=K_ELAS * cap / K, mpk_net_of_depreciation=K_ELAS * cap / K - DELTA, K_required_for_desired=Kreq_D, K_over_required_for_desired=K / Kreq_D, K_over_required_for_output=K / Kreq_Y,
                          equilibrium_KY_full_frame=CAPSH / DELTA))
GD = pd.DataFrame(G); wcsv(GD, "Capital_Deepening_Capacity_Risk.csv")
g55 = GD[GD.year == 2055].set_index(["policy", "version"])
chk("G2", "INFO", "INFO", "資本深化: 2055年の資本/GDPと有効資本/労働指数（2026年=1基準）。ONはSQ・Fで資本/GDP 3.35へ上昇(OFF 3.17–3.20)、労働指数0.80で労働当たり資本は+8〜9%。供給能力への寄与は資本係数約1.013〜1.015に留まる（資本の弾力性0.35のため）",
    "; ".join(f"{p}: K/Y {g55.capital_GDP[(p,'OFF')]:.4f}→{g55.capital_GDP[(p,'ON')]:.4f}, K/L {g55.K_per_labor_index[(p,'OFF')]:.4f}→{g55.K_per_labor_index[(p,'ON')]:.4f}, 資本係数 {g55.capital_factor[(p,'OFF')]:.4f}→{g55.capital_factor[(p,'ON')]:.4f}" for p in POLS))
chk("G3", "INFO", "INFO", "需要超過≠資本不足: 2055年の『希望需要を満たす資本/有効資本』(逆算)と、供給限界時の未充足の大きさ。資本弾力性0.35のため小さな超過でも必要資本の増分は大きく見えるが、超過自体が追加投資の受注で増える(ΔDesired>ΔCapacity)",
    "; ".join(f"{p}: ON 希望需要/能力−1={g55.desired_over_capacity[(p,'ON')]:.4f} (OFF {g55.desired_over_capacity[(p,'OFF')]:.4f}), 必要資本/現資本={1/g55.K_over_required_for_desired[(p,'ON')]:.4f}" for p in POLS))
dd = {p: (raw("ON", p).desired_real_trn[2055] - raw("OFF", p).desired_real_trn[2055], raw("ON", p).supply_potential_real_trn[2055] - raw("OFF", p).supply_potential_real_trn[2055]) for p in POLS}
chk("G4", "INFO", "INFO", "追加投資と未充足の同時増加: 2055年の希望需要差ΔDと供給能力差ΔCap。SQ・Fでは ΔD>ΔCap で、追加投資受注が供給余力以上に希望需要を増やし、希望需要超過（未充足）はA/Bで縮小しない（SQ 2055: 超過額 OFF→ON は台帳で比較）", "; ".join(f"{p}: ΔD={v[0]:.4f} ΔCap={v[1]:.4f}" for p, v in dd.items()))
chk("G5", "INFO", "INFO", "限界資本生産性: 2055年の総限界資本生産性 0.35×能力/有効資本 は約0.10〜0.11/年、減耗率0.0779/年を差し引いた純値は約0.02〜0.03。資本を増やしても能力の増分は小さく、労働減少下の資本深化の収益は低い（モデル内の関数形の帰結で、実経済の投資収益の推計ではない）",
    "; ".join(f"{p}-ON: 総{g55.mpk_gross[(p,'ON')]:.4f} 純{g55.mpk_net_of_depreciation[(p,'ON')]:.4f}" for p in POLS))
chk("G6", "INFO", "INFO", "希望＝資金枠全額の年数: SQ・Fでは29年中27年でONの通常投資希望が資金枠(0.2576×前年GDP)に等しい。B単独の飽和(水準≧0.05)は一部の年で、他の年はAの引上げが拡張の余地を埋めるため小さな水準信号でも枠に達する。実質的に『受注超過又は前年減耗>中立のとき枠全額』となり、枠は投資需要の推定でなく上限として働く",
    "; ".join(f"{p}: 希望=枠の年数={(((CH[CH.policy==p].wanted-CH[CH.policy==p].frame).abs()<1e-9)&(CH[CH.policy==p].year>2026)).sum()}/29 水準≧0.05の年数={(CH[CH.policy==p].level>=0.05).sum()} A引上げ正の年数={(CH[CH.policy==p].uplift>1e-12).sum()}" for p in POLS))

KR = []
for p in POLS:
    for m in ("OFF", "ON"):
        i = inv(m, p); r = raw(m, p)
        for y in YRS[1:]:
            K = i.capital_open[y] - i.damage[y]; base = 580. * i.technology[y] * i.disruption[y] * i.labor_index[y] ** L_ELAS
            Kd = 580 * K0S * (r.desired_real_trn[y] / base) ** (1 / K_ELAS); Ky = 580 * K0S * (r.real_gdp_trn[y] / base) ** (1 / K_ELAS)
            KR.append(dict(policy=p, version=m, year=y, binding="DEMAND" if r.desired_real_trn[y] < r.supply_potential_real_trn[y] else "SUPPLY", K_eff=K, K_required_for_desired=Kd, K_required_for_output=Ky, K_over_required_for_output=K / Ky, K_over_required_for_desired=K / Kd,
                           utilization=r.real_gdp_trn[y] / r.supply_potential_real_trn[y], wear=i.depreciation[y], formation=i.formation[y], wanted=r.b5_b10_ordinary_wanted[y], frame=r.b5_b10_ordinary_finance[y]))
KR = pd.DataFrame(KR); wcsv(KR, "Capital_vs_Required_Annual.csv")
dn = KR[(KR.policy == "N3") & (KR.version == "ON") & (KR.binding == "DEMAND")]
chk("G7", "INFO", "INFO", "N3(ON)需要拘束21年: 現産出に必要な資本に対する実資本の比(K/必要資本)の範囲、及びその期間の全形成<減耗年数。比>1なら資本が現産出に対し過剰（生産関数に基づく静的指標）。需要拘束下の不足の一部は余剰資本への収束と整合し、維持更新の妥当性は能力廃棄との区別が識別されないと判定できない",
    f"K/必要資本(産出)の範囲={dn.K_over_required_for_output.min():.4f}〜{dn.K_over_required_for_output.max():.4f} 全形成<減耗の年数={(dn.formation<dn.wear-1e-9).sum()}/{len(dn)} 稼働率={dn.utilization.min():.4f}〜{dn.utilization.max():.4f}")
sf = KR[(KR.policy != "N3") & (KR.version == "ON")]
chk("G8", "INFO", "INFO", "SQ・F(ON): 希望需要を満たすのに必要な資本に対する実資本の比（供給拘束で超過受注がある期間）の範囲。比<1なら、モデル内では資本を増やせば超過受注に届く方向だが、希望需要は追加投資の受注で増える内生量であり『資本不足』の外部基準にならない",
    "; ".join(f"{p}: {sf[sf.policy==p].K_over_required_for_desired.min():.4f}〜{sf[sf.policy==p].K_over_required_for_desired.max():.4f}" for p in ("SQ", "F")))

# ================= Z: 区分（実装不備・既存仕様・設計課題・較正課題・識別不能） =================
chk("Z1", "INFO", "INFO", "区分: 実装不備=本検算では検出なし（A/B式・ラグ・スイッチ・共有枠・恒等式は360年次(OFF含む)/180年次(ON)で独立再計算と一致）", "")
chk("Z2", "INFO", "INFO", "区分: 既存仕様=資金枠0.2576×前年GDP・希望率0.90・弱化控除0.35・拡張上限0.10・係数2・減耗率0.0779・納入比min(1,Y/D)。N3の需要拘束下では納入比=1・更新優先振替0のため維持の不足は希望額で決まる", "")
chk("Z3", "INFO", "INFO", "区分: 設計課題=(a)Aは前年需要拘束で停止する（需要拘束下の維持更新の合理性を認める構造が無い）(b)Bは飽和し受注超過の有無スイッチ化 (c)AとBの共有枠で単純加算が成立しない (d)中立希望0.90は減耗より小さくなり得る(N3では枠が減耗を超える年も、満たない年もある)", "")
chk("Z4", "INFO", "INFO", "区分: 較正課題=維持比率1(減耗の100%参照)、飽和閾値0.05(=0.10/2)、持続2年窓、前年ラグ、希望需要の受注代理。いずれも観測根拠は無く、本検算でも較正しない", "")
chk("Z5", "INFO", "INFO", "区分: 識別不能=受注実測、A/Bの個別動学効果、旧需要コア、資金源閉鎖、『その他形成(政策純受注)』の構成、需要拘束下の合理的更新と能力廃棄の区別、F の VAT補助効果の分離", "")
chk("L1", "未検証", "未検証", "A/Bの個別動学（A単独・B単独のON経路）は新規動学実行を禁じられているため未検証。統合ONの動学と静的算術のみ", "")
chk("H1", "INFO", "INFO", "既存所見の維持: B12-5 C5（報告丸め14.54 vs 14.545）とB12-6 F3-1（N3 2035年稼働率の転記差）はFinding Closeしない。M20固定基準・名目アンカーHOLD、RP-023/M19–25 HOLD、RP-024 PENDING、N/C3対象外、R4繰延、B12-7課税ベース改定留保を維持", "")

c = pd.DataFrame(rows); wcsv(c, "Checks.csv"); wcsv(pd.DataFrame(rep), "Reproduction_Comparison.csv")
print(c.groupby(["kind", "status"]).size()); print("FAIL:", list(c[c.status == "FAIL"].id)); print("INFO:", int((c.status == "INFO").sum()), "未検証:", int((c.status == "未検証").sum()))
