"""Independent numeric check of the fixed B3 outputs (does NOT import B3 Run.py / Build.py).
Usage: python3 -I Check_B3.py DELIVERED_DIR REPO OUT_DIR
Reads delivered CSVs and re-derives everything from raw annual values. Baseline/old results are read
from the fixed Git commits via `git cat-file`. Tolerances are declared here before any comparison.
"""
import csv, io, json, subprocess, sys, math
from collections import defaultdict, Counter
from pathlib import Path

D = Path(sys.argv[1]); REPO = sys.argv[2]; OUT = Path(sys.argv[3]); OUT.mkdir(parents=True, exist_ok=True)
ATOL, RTOL = 1e-6, 1e-9          # declared tolerances (CSV carries ~12 significant digits)
B1 = "7b74465a4e6989ef6d1b29700f4bc13d69a399b2"; B1D = "handoff/rp024-policy-connection-completion-20261214/"
B23 = "a913eda56263460b40940c3c0ee5445117642218"; B24 = "aed2efb782cec396f2554efbd5286508449e2f1f"
YEARS = list(range(2026, 2056)); KEY = ("condition", "path", "risk_case", "policy")
MODELS = ("BASE", "FACILITY", "FEEDBACK")
results = []

def git(commit, path):
    return subprocess.check_output(["git", "-C", REPO, "cat-file", "blob", f"{commit}:{path}"]).decode()
def rd(path):
    return list(csv.DictReader(open(path, encoding="utf-8")))
def fl(x):
    return None if x in ("", None, "N/A") else float(x)
def close(a, b, atol=ATOL):
    return a is not None and b is not None and abs(a - b) <= atol + RTOL * max(abs(a), abs(b))
def rec(i, desc, ok, detail="", scope="B3新規"):
    results.append(dict(id=i, scope=scope, desc=desc, result="PASS" if ok else "FAIL", detail=str(detail)[:600]))
    print(i, "PASS" if ok else "FAIL", desc, "|", str(detail)[:200])

A = {m: rd(D / f"Annual_{m}.csv") for m in MODELS}
IDX = {m: {(r["condition"], r["path"], r["risk_case"], r["policy"], int(r["year"])): r for r in A[m]} for m in MODELS}
def g(m, k, col): return fl(IDX[m][k][col])

# ---------- K: keys / counts / 2026 baseline ----------
exp_series = {"BASE": 36, "FACILITY": 12, "FEEDBACK": 36}
ok = True; det = {}
for m in MODELS:
    ser = Counter(k[:4] for k in IDX[m])
    n_unique = len(IDX[m]) == len(A[m])
    full = all(len([y for y in YEARS if (*s, y) in IDX[m]]) == 30 for s in ser)
    det[m] = (len(A[m]), len(ser)); ok &= n_unique and full and len(ser) == exp_series[m] and len(A[m]) == 30 * exp_series[m]
rec("K01", "年次キー一意・欠落なし：BASE36/FACILITY12/FEEDBACK36系列、計84系列2,520年次、新規本計算48系列1,440", ok and sum(v[0] for v in det.values()) == 2520, det)
fac_pol = {k[3] for k in IDX["FACILITY"]}
rec("K02", "FACILITYの独立系列はFのみ（SQ/N3はBASE参照）", fac_pol == {"F"}, fac_pol)
base26 = {(c, p, r, pol): tuple(g("BASE", (c, p, r, pol, 2026), x) for x in ("real_gdp_trn", "nominal_gdp_trn", "tax_revenue_trn")) for (c, p, r, pol, y) in IDX["BASE"] if y == 2026}
ok = all(close(v[0], 580) and close(v[1], 600) and close(v[2], 137.321568359, 1e-6) for v in base26.values())
ok2 = True
for m in ("FACILITY", "FEEDBACK"):
    for (c, p, r, pol, y), row in IDX[m].items():
        if y == 2026:
            for x in ("real_gdp_trn", "nominal_gdp_trn", "tax_revenue_trn"):
                ok2 &= close(g(m, (c, p, r, pol, y), x), g("BASE", (c, p, r, pol, y), x))
rec("K03", "2026年基準（実質580/名目600/税収137.3216）が全84系列で同一、FACILITY/FEEDBACKの2026年がBASEと同一", ok and ok2)

# ---------- B: BASE == B1 Integrated_Annual (reuse identity) ----------
mp = {"FIXED_SQ": "SQ", "B1_F_CASH_RULE": "F", "B1_NATIVE_N3": "N3"}
B1R = {}
for r in csv.DictReader(io.StringIO(git(B1, B1D + "Integrated_Annual.csv"))):
    B1R[(r["condition"], r["path"], r["risk_case"], mp[r["scenario"]], int(r["year"]))] = r
cols = ["real_gdp_trn", "nominal_gdp_trn", "tax_revenue_trn", "gg_pb", "central_debt", "central_uncovered_need", "central_assets",
        "central_interest_paid", "household_resource_nominal_trn", "consumption_real_trn", "investment_real_trn", "backlog_real_trn",
        "public_reconstruction_nominal_trn", "unmet_demand_real_trn", "implicit_gdp_deflator", "tax_ratio_pct", "social_contributions",
        "q1_cash_per_household", "q2_cash_per_household", "q3_cash_per_household", "q4_cash_per_household", "q5_cash_per_household"]
worst = 0.; bad = 0; cnt = 0
for k, r in IDX["BASE"].items():
    b = B1R[k]
    for c in cols:
        x, y = fl(r[c]), fl(b[c])
        if x is None and y is None: continue
        cnt += 1
        if not close(x, y, 1e-5): bad += 1
        worst = max(worst, abs((x or 0) - (y or 0)))
    if (r["converged"] == "True") != (b["resolution_converged"] == "True"): bad += 1
rec("B01", "BASE 1,080年次がB1固定Integrated_Annualと主要22指標・収束フラグで一致（再利用の同一性）", bad == 0 and len(B1R) >= 1080, f"cells={cnt} mismatch={bad} max abs diff={worst:.2e}")

# ---------- E: identities ----------
bad = Counter()
for m in MODELS:
    for k, r in IDX[m].items():
        d, s, u, gdp = fl(r["desired_real_trn"]), fl(r["supply_potential_real_trn"]), fl(r["unmet_demand_real_trn"]), fl(r["real_gdp_trn"])
        if not close(fl(r["headroom"]), s - d): bad[(m, "headroom")] += 1
        if not close(u, max(0., d - s)): bad[(m, "unmet")] += 1
        if not close(gdp, min(d, s)): bad[(m, "gdp=min")] += 1
        if not close(fl(r["tax_ratio_pct"]), 100 * fl(r["tax_revenue_trn"]) / fl(r["nominal_gdp_trn"]), 1e-6): bad[(m, "taxratio")] += 1
        qs = [fl(r[f"q{i}_cash_per_household"]) for i in range(1, 6)]
        if not all(qs[i] < qs[i + 1] for i in range(4)): bad[(m, "quintile")] += 1
        if (fl(r["funding_over"]) or 0) > 1e-9: bad[(m, "funding_over")] += 1
        if fl(r["resource_room_nominal_trn"]) is not None and fl(r["resource_room_nominal_trn"]) < -1e-9: bad[(m, "room<0")] += 1
rec("E01", "供給・需給の恒等式（余力＝上限−希望、未充足＝max(希望−上限,0)、GDP＝min(希望,上限)）、税収比、五分位単調、復旧資金室超過0・資金室非負を全2,520年次で確認", not bad, dict(bad))

# C5 unmet effect: SQ same-model (FACILITY: BASE SQ)
bad = 0
for m in MODELS:
    for k, r in IDX[m].items():
        sqm = "BASE" if (m == "FACILITY") else m
        sq = IDX[sqm][(k[0], k[1], k[2], "SQ", k[4])]
        if not close(fl(r["c5_unmet_effect"]), fl(sq["unmet_demand_real_trn"]) - fl(r["unmet_demand_real_trn"])): bad += 1
rec("E02", "C5の上限制約差＝SQ未充足−当該未充足（会計分解。因果推定ではない）を全年次で確認（FACILITYのSQ比較はBASE参照）", bad == 0, bad)

# ---------- R: risk-derived metrics recomputed from raw GDP ----------
def sqref(m): return "BASE" if m == "FACILITY" else m
bad = Counter(); maxd = 0.; nchk = 0
recov_bad = 0
for m in MODELS:
    series = {k[:4] for k in IDX[m]}
    for (c, p, risk, pol) in sorted(series):
        sig = cum = loss = den = 0.
        scope = [IDX[m][(c, p, risk, pol, y)] for y in YEARS]
        start = {"TAIWAN": 2027, "COMPOUND": 2031, "NANKAI": 2031}.get(risk)
        for y in YEARS:
            n = IDX[m][(c, p, risk, pol, y)]; bg = IDX[m][(c, p, "BACKGROUND", pol, y)]
            sn = IDX[sqref(m)][(c, p, "BACKGROUND", "SQ", y)]; cm = IDX[sqref(m)][(c, p, risk, "SQ", y)]
            fx = IDX["BASE"][(c, p, risk, pol, y)]; fxb = IDX["BASE"][(c, p, "BACKGROUND", pol, y)]
            G = lambda r: fl(r["real_gdp_trn"])
            s = G(n) - G(bg); sig += s; lost = max(0., -s); loss += lost; den += G(bg)
            exp = dict(risk_signed=s, risk_signed_cumulative=sig, risk_loss_cumulative=loss, risk_loss_pct=100 * lost / G(bg),
                       risk_loss_cumulative_pct=100 * loss / den, risk_signed_cumulative_pct=100 * sig / den,
                       size_effect=(G(bg) - G(sn)) * (G(cm) / G(sn) - 1), sensitivity_effect=G(bg) * (G(n) / G(bg) - G(cm) / G(sn)),
                       gdp_delta_base=G(n) - G(fx), gdp_delta_base_background=G(bg) - G(fxb),
                       gdp_paired_effect=(G(n) - G(fx)) - (G(bg) - G(fxb)))
            for key, v in exp.items():
                got = fl(n[key]); nchk += 1
                maxd = max(maxd, abs(got - v))
                if not close(got, v, 1e-6): bad[(m, key)] += 1
            # decomposition identity: size + sensitivity = signed - SQ crisis difference
            if not close(exp["size_effect"] + exp["sensitivity_effect"], s - (G(cm) - G(sn)), 1e-9): bad[(m, "decomp")] += 1
        # recovery year
        rec_y = next((q for q in YEARS if start and q >= start and all(fl(IDX[m][(c, p, risk, pol, z)]["backlog_real_trn"]) < 1e-8 for z in YEARS if z >= q)), None)
        got = IDX[m][(c, p, risk, pol, 2055)]["recovery_year"]
        if (str(rec_y) if rec_y else "") != got: recov_bad += 1
rec("R01", "符号付き差・累積・損失のみ・損失率・規模効果/感応度・BASE比差・差の差を元GDPから独立再算出して全年次で一致（会計分解。FACILITYのSQ比較はBASE参照）",
    not bad, f"cells={nchk} mismatch={dict(bad)} max abs={maxd:.2e}")
rec("R02", "復旧年（危機開始以降、復旧残高が恒久的に<1e-8となる最初の年）を再算出して一致", recov_bad == 0, recov_bad)

# ---------- Req: representative numbers ----------
expected = {("BASE", "SQ"): -404.633, ("BASE", "F"): -526.365, ("BASE", "N3"): -221.073, ("FACILITY", "F"): -526.346,
            ("FEEDBACK", "SQ"): -395.646, ("FEEDBACK", "F"): -512.973, ("FEEDBACK", "N3"): -212.667}
got = {}
for (m, pol), v in expected.items():
    s = sum(g(m, ("C", "NEGATIVE_M05", "COMPOUND", pol, y), "real_gdp_trn") - g(m, ("C", "NEGATIVE_M05", "BACKGROUND", pol, y), "real_gdp_trn") for y in YEARS)
    got[f"{m}/{pol}"] = round(s, 3)
rec("R03", "代表C/NEGATIVE_M05複合の符号付き累積危機差が依頼書値と一致（丸め前の元データから再計算）",
    all(abs(got[f"{m}/{pol}"] - v) < 0.0006 for (m, pol), v in expected.items()), got)
debt = {m: round(g(m, ("C", "NEGATIVE_M05", "COMPOUND", "F", 2055), "central_debt"), 3) for m in MODELS}
rec("R04", "F・2055年複合の条件付き中央債務 BASE 2941.064／FACILITY 2941.046／FEEDBACK 2940.097（実債務ではなく条件付き）",
    debt == {"BASE": 2941.064, "FACILITY": 2941.046, "FEEDBACK": 2940.097}, debt)
rec("R05", "差の差（FACILITY−BASE=+0.019、FEEDBACK SQ/F/N3=+8.987/+13.392/+8.406）をBASE比較で再算出",
    abs(got["FACILITY/F"] - got["BASE/F"] - 0.019) < 0.0011 and abs(got["FEEDBACK/SQ"] - got["BASE/SQ"] - 8.987) < 0.0011
    and abs(got["FEEDBACK/F"] - got["BASE/F"] - 13.392) < 0.0011 and abs(got["FEEDBACK/N3"] - got["BASE/N3"] - 8.406) < 0.0011,
    {k: round(got[k] - got["BASE/" + k.split("/")[1]], 3) for k in got if not k.startswith("BASE")})

# ---------- V: nonconvergence ----------
nc = rd(D / "Nonconvergence.csv")
want = {("A", "NEGATIVE_M05", "COMPOUND", "F"), ("A", "NEGATIVE_M05", "NANKAI", "F")}
ok = True; det = {}
for m in MODELS:
    flagged = {k[:4] for k, r in IDX[m].items() if r["converged"] != "True"}
    rows = [r for r in nc if r["model"] == m]
    sets = {(r["condition"], r["path"], r["risk_case"], r["policy"]) for r in rows}
    det[m] = dict(flag_series=len(flagged), nc_rows=len(rows), iters=sorted({r["iterations"] for r in rows}))
    ok &= flagged == want and sets == want and len(rows) == 60 and all(len({r['year'] for r in rows if (r['risk_case'], ) == (k,)}) == 30 for k in ("COMPOUND", "NANKAI"))
rec("V01", "未収束は3モデルとも既存A/NEGATIVE_M05のF南海・複合2系列（各30年）のみ。新規の未収束なし。未収束を収束扱いにしていない（Annualのconverged=False）", ok, det)
mx = max(abs(fl(r["work_residual"])) for r in nc); ov = max(abs(fl(r["funding_over"])) for r in nc)
rec("V02", "未収束行の終端残差と名目資金室超過を記録確認（資金室超過=0。work_residualは参考値）", ov == 0, f"max|work_residual|={mx:.3g} (参考。未収束のためPASS扱いせず留保)")
sm = rd(D / "Series_Summary.csv")
ok = True
for r in sm:
    if r["source"] in ("NATIVE", "B1_FIXED"):
        k = (r["condition"], r["path"], r["risk_case"], r["policy"])
        row = IDX[r["model"]][(*k, 2055)]
        ok &= close(fl(r["gdp_2055"]), fl(row["real_gdp_trn"])) and close(fl(r["central_debt_2055"]), fl(row["central_debt"])) and close(fl(r["risk_signed_cumulative"]), fl(row["risk_signed_cumulative"]))
ref = [r for r in sm if r["source"] not in ("NATIVE", "B1_FIXED")]
okref = True
for r in ref:
    b = IDX["BASE"][(r["condition"], r["path"], r["risk_case"], r["policy"], 2055)]
    okref &= close(fl(r["gdp_2055"]), fl(b["real_gdp_trn"])) and close(fl(r["central_debt_2055"]), fl(b["central_debt"]))
rec("S01", f"Series_Summaryの独立系列が年次CSV末年値と一致。参照行{len(ref)}件（FACILITYのSQ/N3）がBASE値と同一", ok and okref and len(sm) == 84 + len(ref), f"rows={len(sm)} ref={len(ref)} src={Counter(r['source'] for r in sm)}")

# ---------- N: N/A, N3 VAT schedule, F 50/50 ----------
sched = {}
for r in csv.DictReader(io.StringIO(git(B1, B1D + "N3_Reviews.csv"))):
    if r["scenario"] == "INTEGRATED": sched[(r["condition"], r["path"], r["risk_case"], int(r["year"]))] = float(r["trial_rate"]) * 100
bad = 0
for m in MODELS:
    for k, r in IDX[m].items():
        if k[3] == "N3" and (k[0], k[1], k[2], k[4]) in sched:
            if not close(fl(r["n3_rate_pct"]), sched[(k[0], k[1], k[2], k[4])], 1e-6): bad += 1
        if k[3] != "N3" and fl(r["n3_rate_pct"]) not in (None, 0.0) and r["n3_rate_pct"] != "": bad += 1
n3rows = sum(1 for m in MODELS for k in IDX[m] if k[3] == "N3")
rec("N01", "N3暫定VATの税率列が全モデル・全N3系列でB1固定のN3_Reviews（INTEGRATED）と同一（所得による再判定なし。B2-4旧N3対照とは別物）", bad == 0, f"N3 rows={n3rows} mismatch={bad}")
bad = Counter()
for m in MODELS:
    for k, r in IDX[m].items():
        pol = k[3]
        if pol == "F":
            for c in ("f_increment_household_return", "f_transition_debt_repayment"):
                if r[c] not in ("", "0", "0.0") and abs(fl(r[c]) or 0) > 1e-12: bad[(m, c)] += 1
        # v2: Report states FACILITY F carries native labour trace; effective_labor is blank (N/A) elsewhere. actual_debt blank everywhere.
        if r["actual_debt"] != "": bad[(m, "actual_debt must be blank")] += 1
        if m != "FACILITY" and r["effective_labor"] != "": bad[(m, "effective_labor must be N/A blank")] += 1
        if m == "FACILITY" and fl(r["effective_labor"]) is None: bad[(m, "FACILITY labor trace missing")] += 1
        if r["gdp_5pct_formal_trigger"] != ("" if pol == "SQ" else "N/A"): bad[(m, "5pct")] += 1
        if r["n3_tax_increase_review"] != ("N/A" if pol == "N3" else ""): bad[(m, "n3review")] += 1
rec("N02", "F 50/50関連列はゼロ、実債務は空欄(N/A)、有効労働はFACILITYのネイティブ労働トレースのみ値あり（他は空欄N/A）、GDP比5%判定と増税前判定はN/A表示（未実装を実装済みとしていない）", not bad, dict(bad))

# ---------- Cross-check vs prior fixed experiments (B2-3 FACILITY, B2-4 FEEDBACK) ----------
def prior(commit, d):
    return {(r["condition"], r["path"], r["risk_case"], r["policy"], int(r["year"])): r for r in csv.DictReader(io.StringIO(git(commit, f"handoff/{d}/Experiment_Annual.csv")))}
p23 = prior(B23, "rp024-supply-capacity-transmission-20261215"); p24 = prior(B24, "rp024-common-supply-feedback-20261215")
def cmp_prior(P, m, polfilter):
    n = bad = 0; mx = 0.
    ks = None
    sample = next(iter(P.values()))
    colkeys = [c for c in ("real_gdp_trn", "nominal_gdp_trn", "desired_real_trn", "supply_potential_real_trn") if c in sample]
    for k, row in P.items():
        if k not in IDX[m] or k[3] not in polfilter: continue
        for c in colkeys:
            x, y = fl(row[c]), g(m, k, c)
            n += 1; mx = max(mx, abs(x - y))
            if not close(x, y, 1e-6): bad += 1
    return n, bad, mx
for name, P, m, pf, cid in (("B2-3 FACILITY", p23, "FACILITY", {"F"}, "X01"), ("B2-4 FEEDBACK(SQ/F)", p24, "FEEDBACK", {"SQ", "F"}, "X02")):
    n, bad_, mx = cmp_prior(P, m, pf)
    rec(cid, f"{name}の固定先行試験出力（同条件キー）とB3ネイティブ出力が一致（GDP/名目/希望/上限）", n > 0 and bad_ == 0, f"cells={n} mismatch={bad_} max abs={mx:.2e}")

# ---------- T: FACILITY trace ----------
TF = rd(D / "Trace_FACILITY.csv"); tf = {(r["condition"], r["path"], r["risk_case"], r["policy"], int(r["year"])): r for r in TF}
bad = Counter(); mxs = 0.
for k, r in tf.items():
    f = lambda c: fl(r[c])
    old = f("yield_factor") * (1 - f("capital_depreciation")) * f("facility_tag_open")
    new = f("yield_factor") * (1 - f("facility_depreciation")) * f("facility_physical_open")
    if not close(f("facility_service_old"), old): bad["service_old"] += 1
    if not close(f("facility_service_new"), new): bad["service_new"] += 1
    if not close(f("facility_service_net"), new - old): bad["net=new-old"] += 1
    prev = tf.get((*k[:4], k[4] - 1))
    if prev:
        if not close(f("facility_tag_open"), fl(prev["facility_tag_close"])): bad["tag_open"] += 1
        if not close(f("facility_physical_open"), fl(prev["facility_physical_close"])): bad["phys_open"] += 1
        filt = (1 - f("investment_smoothing")) * fl(prev["facility_filtered_real"]) + f("investment_smoothing") * f("facility_flow_real")
        if not close(f("facility_filtered_real"), filt, 1e-6): bad["filtered"] += 1
        if not close(f("facility_tag_close"), (1 - f("capital_depreciation")) * f("facility_tag_open") + f("facility_filtered_real"), 1e-6): bad["tag_close"] += 1
    mxs = max(mxs, abs(f("facility_service_net")))
    ann = IDX["FACILITY"][k]
    if not close(f("desired"), fl(ann["desired_real_trn"])): bad["desired=annual"] += 1
rec("T01", "FACILITY台帳：一般Kの施設タグ分の旧サービスを控除し、前年末専用台帳の新サービスで置換（net=new−old）、期首＝前年期末、タグ・平滑・減耗の更新式を360行で再現",
    not bad and len(tf) == 360, f"rows={len(tf)} mismatch={dict(bad)} max|net|={mxs:.4f}")
# A vs C deflator path note: ratio tag_close / physical_close
note = {}
for c in ("C", "A"):
    for y in (2035, 2055):
        rr = [tf[("%s" % c, "NEGATIVE_M05", "BACKGROUND", "F", y)]]
        r = rr[0]; note[f"{c}/NEG/BG/{y}"] = dict(tag_close=round(fl(r["facility_tag_close"]), 4), physical_close=round(fl(r["facility_physical_close"]), 4),
                                             net=round(fl(r["facility_service_net"]), 4), coreD=round(fl(r["coreD"]), 4))
diffc = {}
for c, p in (("C", "NEGATIVE_M05"), ("C", "BASE_1PCT"), ("A", "NEGATIVE_M05")):
    for risk in ("BACKGROUND", "COMPOUND"):
        diffc[f"{c}/{p}/{risk}"] = round(sum(g("FACILITY", (c, p, risk, "F", y), "real_gdp_trn") - g("BASE", (c, p, risk, "F", y), "real_gdp_trn") for y in YEARS), 3)
json.dump(dict(deflator_note=note, facility_minus_base_cum_gdp_F=diffc), open(OUT / "A_Condition_Facility_Note.json", "w"), ensure_ascii=False, indent=1)
print("A/C facility note", json.dumps(note, ensure_ascii=False), diffc)

# ---------- T: FEEDBACK trace ----------
TB = rd(D / "Trace_FEEDBACK.csv"); tb = {(r["condition"], r["path"], r["risk_case"], r["policy"], int(r["year"])): r for r in TB}
bad = Counter(); clipped = 0; active = 0
for k, r in tb.items():
    f = lambda c: fl(r[c]); ann = IDX["FEEDBACK"][k]
    prev = tb.get((*k[:4], k[4] - 1))
    lag = fl(prev["signed_gap"]) if prev else 0.
    bud = 0.01 * g("FEEDBACK", (*k[:4], k[4] - 1), "real_gdp_trn") if prev else 0.
    if not close(f("lagged_signed_gap"), lag, 1e-6): bad["lag(先読みなし)"] += 1
    if not close(f("budget_limit"), bud, 1e-6): bad["budget=1% prior GDP"] += 1
    sh = max(-bud, min(bud, 0.05 * lag))
    if not close(f("investment_real"), sh, 1e-6): bad["shift=clip(5%*lag)"] += 1
    if not close(f("counterpart_consumption_real"), -f("investment_real"), 1e-9): bad["同額振替"] += 1
    if abs(0.05 * lag) > bud + 1e-12: clipped += 1
    if abs(sh) > 0: active += 1
    op = fl(prev["stock_close"]) if prev else 0.
    if not close(f("stock_open"), op, 1e-6): bad["stock_open"] += 1
    if not close(f("stock_close"), (1 - f("depreciation")) * f("stock_open") + f("investment_real"), 1e-6): bad["stock_close"] += 1
    if not close(f("service_real"), f("capital_yield") * (1 - f("depreciation")) * f("stock_open"), 1e-6): bad["service"] += 1
    if not close(f("signed_gap"), -fl(ann["headroom"]), 1e-6): bad["signed_gap=desired-cap"] += 1
    if not close(f("investment_real"), fl(ann["market_investment"]), 1e-6): bad["annual.market_investment"] += 1
    if not close(f("stock_close"), fl(ann["market_stock"]), 1e-6): bad["annual.market_stock"] += 1
    if not close(fl(ann["investment_real_trn"]) + f("investment_real"), fl(ann["investment_with_market"]), 1e-6): bad["inv_with_market"] += 1
rec("T02", "FEEDBACK：前年符号付き需給差×5%、前年GDPの1%上限、設備・消費の同額付替え、差分資本の期首/期末・翌年サービス、先読みなし（当年ギャップは翌年のみ参照）を1,080行で再現",
    not bad and len(tb) == 1080, f"rows={len(tb)} mismatch={dict(bad)} 上限到達行={clipped} 非零付替え行={active}")
# budget offset: aggregate sum of shifts per series & stock-at-end
# physical recovery maintained: backlog / recovery year vs BASE (v2: split converged vs unconverged-reference series)
def split(m):
    mx_c = mx_u = 0.; ry = 0
    for k, r in IDX[m].items():
        d = abs(fl(r["backlog_real_trn"]) - g("BASE", k, "backlog_real_trn"))
        if k[:4] in want: mx_u = max(mx_u, d)
        else: mx_c = max(mx_c, d)
        if k[4] == 2055 and r["recovery_year"] != IDX["BASE"][k]["recovery_year"]: ry += 1
    return mx_c, mx_u, ry
fc, fu, fry = split("FEEDBACK"); xc, xu, xry = split("FACILITY")
rec("T03", "物理復旧台帳の維持：収束済み系列の復旧残高が3モデルでBASEと同一（最大差<1e-6）、復旧年も同一。未収束2系列は参考値で復旧残高の差を別掲",
    fc < 1e-6 and xc < 1e-6 and fry == 0 and xry == 0,
    f"収束済み: FEEDBACK max={fc:.2e} FACILITY max={xc:.2e} 復旧年相違 {fry}/{xry}; 未収束参考(A/NEG南海・複合F): FEEDBACK max={fu:.3f} FACILITY max={xu:.3f} 実質兆円（BASE残高約46に対し）")

# ---------- F: fiscal files ----------
scopes = ("CENTRAL", "GENERAL_GOVERNMENT", "LOCAL", "SOCIAL_SECURITY"); fb = Counter(); tot = 0
for m in ("FACILITY", "FEEDBACK"):
    exp_rows = len(IDX[m])
    fisc = {}
    for s in scopes:
        rows = rd(D / f"Fiscal_{m}_{s}.csv"); fisc[s] = {(r["condition"], r["path"], r["risk_case"], r["policy"], int(r["year"])): r for r in rows}
        if len(rows) != exp_rows or set(fisc[s]) != set(IDX[m]): fb[(m, s, "keys")] += 1
        for k, r in fisc[s].items():
            tot += 1
            f = lambda c: fl(r[c])
            if not close(f("assets_close"), f("assets_open") + f("asset_acquisition") - f("asset_drawdown"), 1e-5): fb[(m, s, "assets")] += 1
            if not close(f("pb"), f("primary_revenue") - f("primary_expenditure"), 1e-5): fb[(m, s, "pb=rev-exp")] += 1
    for k in IDX[m]:
        a = IDX[m][k]
        if not close(fl(a["central_debt"]), fl(fisc["CENTRAL"][k]["debt_close"]), 1e-5): fb[(m, "annual debt vs CENTRAL")] += 1
        if not close(fl(a["gg_pb"]), fl(fisc["GENERAL_GOVERNMENT"][k]["pb"]), 1e-5): fb[(m, "annual gg_pb vs GG")] += 1
        if not close(fl(a["central_uncovered_need"]), fl(fisc["CENTRAL"][k]["uncovered_need"]), 1e-5): fb[(m, "uncovered")] += 1
rec("F01", "財政スコープ別CSV（FACILITY/FEEDBACK各4スコープ）：キー網羅、資産の期首・期末、PB＝収入−支出、年次CSVの中央債務・GG PB・未充当との一致", not fb, f"scope-rows={tot} mismatch={dict(fb)}")

# ---------- write outputs ----------
json.dump(results, open(OUT / "Check_B3.json", "w"), ensure_ascii=False, indent=1)
with open(OUT / "Check_B3_Summary.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["id", "scope", "desc", "result", "detail"]); w.writeheader(); w.writerows(results)
# recomputed cumulative table (all 84 series) for review
with open(OUT / "Cumulative_Crisis_Difference_Recomputed.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["model", "condition", "path", "risk_case", "policy", "signed_cumulative", "loss_only_cumulative", "loss_cumulative_pct", "central_debt_2055", "uncovered_2055", "converged"])
    for m in MODELS:
        for (c, p, risk, pol) in sorted({k[:4] for k in IDX[m]}):
            if risk == "BACKGROUND": continue
            sg = sum(g(m, (c, p, risk, pol, y), "real_gdp_trn") - g(m, (c, p, "BACKGROUND", pol, y), "real_gdp_trn") for y in YEARS)
            ls = sum(max(0., -(g(m, (c, p, risk, pol, y), "real_gdp_trn") - g(m, (c, p, "BACKGROUND", pol, y), "real_gdp_trn"))) for y in YEARS)
            dn = sum(g(m, (c, p, "BACKGROUND", pol, y), "real_gdp_trn") for y in YEARS)
            w.writerow([m, c, p, risk, pol, f"{sg:.9f}", f"{ls:.9f}", f"{100 * ls / dn:.9f}", f"{g(m, (c, p, risk, pol, 2055), 'central_debt'):.9f}", f"{g(m, (c, p, risk, pol, 2055), 'central_uncovered_need'):.9f}", IDX[m][(c, p, risk, pol, 2055)]["converged"]])
print("TOTAL", Counter(r["result"] for r in results))
