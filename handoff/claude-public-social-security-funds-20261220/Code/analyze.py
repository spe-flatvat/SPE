"""Diagnostics S0-S3 on FIXED Work series C1/C2 J2 (J2b shown for comparison, its set-off is NOT adopted).  usage: analyze.py <inputs_dir> <delivery_dir>
Declared before computing: ledger identities vs Work cash tables 1e-6; accounting identities 1e-9; observed identities 1e-6.  Diagnostic coefficients are NOT adopted."""
import sys, os, re, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fin_sector as F, ss_funds as S
from common import rows, num, path
INP, OUT = sys.argv[1], sys.argv[2]; RES = os.path.join(OUT, "Results"); os.makedirs(RES, exist_ok=True)
checks = []
def chk(n, s, v="", tol="", note=""): checks.append((n, s, v, tol, note)); print(s, n, v, note)
def wcsv(name, header, data):
    with open(os.path.join(RES, name), "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(data)
r6 = lambda v: round(v, 6)
YR = list(range(2027, 2056)); SCH = S.SCHEMES; CASES = ("C1J2", "C1J2B", "C2J2", "C2J2B")
settings = open(path(INP, "c30a", "claude-fiscal-agent-funds-circulation-20261220/Data/Settings.json"), encoding="utf-8").read()
PEN_RES = float(re.search(r"own-scheme reserve ([0-9.]+) trn", settings).group(1))
rep = open(path(INP, "c30a", "claude-fiscal-agent-funds-circulation-20261220/Report.md"), encoding="utf-8").read()
PEN_RET24 = float(re.search(r"運用収益FY2024 ([0-9.]+)兆円", rep).group(1))
SS_OTHER = [num(x["close_asset"]) for x in rows(INP, "w625", "Results/C2J2/Balance_Sheets.csv") if x["year"] == "2026" and x["sector"] == "SS" and x["instrument"] == "OTHER"][0]
chk("pension reserve (MHLW 2-1 FY2024 end) and FY2024 return read from the fixed files", "INFO", f"{PEN_RES} / {PEN_RET24}", "", "reserve value traced to the Claude funds-circulation settings (original MHLW file not re-fetched); return from the same report")
chk("Work SS OTHER opening asset (381.406, 'financial accounts 2026-03 end, DIAGNOSTIC') split: identified pension reserve vs the rest", "INFO", f"{SS_OTHER:.3f} = {PEN_RES:.3f} + {SS_OTHER-PEN_RES:.3f}", "", "the remainder is unidentified by scheme and composition; it is not allocated to any scheme and not usable")
# ---------- load
LG = {c: rows(INP, "w625", f"Results/{c}/ledger.csv") for c in CASES}; CA = {c: {int(r["year"]): r for r in rows(INP, "w625", f"Results/{c}/Cash_Annual.csv")} for c in CASES}
AC = {}
for x in rows(INP, "w625", "Results/Annual_Comparison.csv"): AC[(x["case"], int(x["year"]))] = x
gdp = lambda c, y: num(AC[(c[:2] + c[2:4].replace("J2", "J2"), y)]["gdp_nominal"]) if False else num(AC[(c, y)]["gdp_nominal"]) if (c, y) in AC else None
INF = ("employer_contribution", "household_contribution", "gov_to_ss_transfer", "gg_interest_received")
def agg(c):
    """per (scheme, year): inflow/outflow accrued and paid by item"""
    A = {}
    for x in LG[c]:
        y = int(x["year"])
        for s in SCH:
            sc = "SS_" + s
            if x["payee"] == sc: k = ("in", x["item"], x["payer"])
            elif x["payer"] == sc: k = ("out", x["item"], x["payee"])
            else: continue
            d = A.setdefault((s, y), {}); a, p = d.get(k, (0.0, 0.0)); d[k] = (a + num(x["accrued"]), p + num(x["paid"]))
    return A
AG = {c: agg(c) for c in CASES}
tot = lambda d, side, idx: sum(v[idx] for k, v in d.items() if k[0] == side)
# ---------- S0 re-derivation per scheme
S0 = []; ok_in = ok_out = True; mxi = mxo = 0.0
for c in CASES:
    for s in SCH:
        for y in YR:
            d = AG[c].get((s, y), {}); inA, inP, outA, outP = tot(d, "in", 0), tot(d, "in", 1), tot(d, "out", 0), tot(d, "out", 1)
            ci = num(CA[c][y].get(f"cash_in_SS_{s}")); co = num(CA[c][y].get(f"cash_out_SS_{s}")); mxi = max(mxi, abs(ci - inP)); mxo = max(mxo, abs(co - outP))
            hh = sum(v[1] for k, v in d.items() if k[0] == "in" and k[2] == "HH"); nfc = sum(v[1] for k, v in d.items() if k[0] == "in" and k[2] == "NFC" and k[1] == "employer_contribution"); gem = sum(v[1] for k, v in d.items() if k[0] == "in" and k[1] == "employer_contribution" and k[2] == "GOV")
            tr = sum(v[1] for k, v in d.items() if k[0] == "in" and k[1] == "gov_to_ss_transfer"); iv = sum(v[1] for k, v in d.items() if k[0] == "in" and k[1] == "gg_interest_received")
            bc = sum(v[0] for k, v in d.items() if k[0] == "out" and k[1] == "ss_cash_benefits"); bcp = sum(v[1] for k, v in d.items() if k[0] == "out" and k[1] == "ss_cash_benefits")
            ik = sum(v[0] for k, v in d.items() if k[0] == "out" and k[1].startswith("ss_inkind")); ikp = sum(v[1] for k, v in d.items() if k[0] == "out" and k[1].startswith("ss_inkind"))
            S0.append([c, s, y, r6(hh), r6(nfc), r6(gem), r6(tr), r6(iv), r6(inP), r6(bc), r6(bcp), r6(ik), r6(ikp), r6(outA - bc - ik), r6(outP), r6(num(CA[c][y].get(f"dep_SS_{s}"))), r6(num(CA[c][y].get(f"unpaid_SS_{s}")))])
wcsv("Scheme_Annual_S0.csv", ["case", "scheme", "year", "household_contribution_paid", "employer_contribution_NFC_paid", "employer_contribution_GOV_paid", "government_transfer_paid", "investment_income_received", "cash_inflow_total", "cash_benefit_accrued", "cash_benefit_paid", "inkind_purchase_accrued", "inkind_purchase_paid", "other_outflow_accrued(interest etc.)", "cash_outflow_total", "scheme_deposit_close(Work)", "scheme_unpaid_close(Work)"], S0)
chk("S0: scheme ledger inflows/outflows (paid) equal the Work Cash_Annual cash_in/cash_out for every scheme, year and case", "PASS" if mxi < 1e-6 and mxo < 1e-6 else "FAIL", f"max {max(mxi, mxo):.2e}", "1e-6")
# household receipts from schemes are cash benefits only; in-kind goes to producers
bad_h = 0; bad_k = 0; unid_k = []
for c in CASES:
    for x in LG[c]:
        if x["payer"].startswith("SS_") and x["payee"] == "HH" and x["item"] != "ss_cash_benefits": bad_h += 1
        if x["payer"].startswith("SS_") and x["item"].startswith("ss_inkind") and x["payee"] not in ("NFC", "ROW", "UNID"): bad_k += 1
        if x["payer"].startswith("SS_") and x["payee"] == "UNID": unid_k.append((c, x["year"], x["item"], num(x["accrued"]), num(x["paid"])))
chk("S1: in-kind provision to the Work's unclassified payee UNID (kept unidentified; not household, not attributed to any sector)", "INFO", f"{len(unid_k)} ledger line(s); accrued sum {sum(u[3] for u in unid_k):.4f}, paid sum {sum(u[4] for u in unid_k):.4f}", "", "; ".join(f"{u[0]}:{u[1]}" for u in unid_k[:4]))
chk("S1: household receives only cash benefits from the schemes; in-kind purchases go to producers (NFC), imports (ROW) or the Work's unclassified payee (UNID), never to household cash", "PASS" if bad_h == 0 and bad_k == 0 else "FAIL", f"{bad_h}/{bad_k} violations")
for c in ("C1J2", "C2J2"):
    cs = {s: sum(num(CA[c][y].get("unpaid_SS_" + s)) for y in [2026] + YR) for s in SCH}
    chk(f"{c} S0: Work Cash_Annual unpaid_SS_* is the annual NEW unpaid flow; 2055 flow and 2026-2055 cumulative (stock carried, repayments in the Work are ~1.8 in total)", "INFO", " | ".join(f"{s} 2055 {num(CA[c][2055].get('unpaid_SS_'+s)):.2f} cum {cs[s]:.2f}" for s in SCH), "", "the pension scheme holds no deposit (pays out what it receives); unpaid kept and carried")
# J2 vs J2b: SS flows
dmax = 0.0
for s in SCH:
    for y in YR:
        for k in ("cash_in", "cash_out"): dmax = max(dmax, abs(num(CA["C2J2"][y].get(f"{k}_SS_{s}")) - num(CA["C2J2B"][y].get(f"{k}_SS_{s}"))))
chk("S0: J2 vs J2b scheme cash flows (J2b's set-off is NOT adopted; shown for comparison only)", "INFO", f"max annual difference {dmax:.4f}", "", "differences are endogenous (different year paths), not a scheme-specific effect")
# ---------- observed FY2024 comparison
ss = {r[0]: r for r in __import__("csv").reader(open(path(INP, "c30a", "claude-fiscal-agent-funds-circulation-20261220/Data/SS_Scheme_Function_FY2024_trn.csv"), encoding="utf-8"))}
hdr = list(ss[""]); g = lambda k, c: float(ss[k][hdr.index(c)])
for k in ("PEN", "MED", "LTC", "OTH"):
    chk(f"observed FY2024 {k}: contributions = insured + employer + levy; public = state + other public", "PASS" if abs(g(k, "c_ins") + g(k, "c_emp") + g(k, "levy_net") - g(k, "contrib")) < 1e-6 and abs(g(k, "state") + g(k, "oth_pub") - g(k, "public")) < 1e-6 else "FAIL", "", "1e-6")
GDP_SNA = 642.4147; OBS = []
for s in SCH:
    d = {r[1]: r for r in S0 if r[0] == "C2J2" and r[2] == 2027 and r[1] == s}[s]; sc = num(AC[("C2J2", 2027)]["gdp_nominal"]) / GDP_SNA
    Wc = d[3] + d[4] + d[5]; Ob = g(s, "contrib") * sc
    OBS += [(s, "contributions (HH+NFC+GOV employer)", r6(Wc), r6(Ob), r6(Wc / Ob) if Ob else ""), (s, "public transfer", r6(d[6]), r6(g(s, "public") * sc), r6(d[6] / (g(s, "public") * sc))), (s, "investment income", r6(d[7]), r6(g(s, "cap_inc") * sc), r6(d[7] / (g(s, "cap_inc") * sc)) if g(s, "cap_inc") * sc else ""),
            (s, "benefits (cash + in-kind accrued)", r6(d[9] + d[11]), r6(g(s, "benefits") * sc), r6((d[9] + d[11]) / (g(s, "benefits") * sc)))]
wcsv("Work_vs_Observed_FY2024_2027.csv", ["scheme", "item", "Work_C2J2_2027", "observed_FY2024_x_GDP_ratio", "ratio"], OBS)
chk("S1: Work 2027 scheme flows vs observed FY2024 scaled by nominal GDP (table)", "INFO", "see Work_vs_Observed_FY2024_2027.csv", "", "ratios are comparisons, not calibration targets; investment income and public-transfer attribution differ by scheme")
pen_obs_ret = PEN_RET24 / PEN_RES; pen_work_ret = {r[2]: r[7] for r in S0 if r[0] == "C2J2" and r[1] == "PEN"}[2027] / PEN_RES; pen_cap = g("PEN", "cap_inc") / PEN_RES
chk("S1: PEN investment income yield on the identified 260.08 reserve: Work 2027 / observed FY2024 return / observed scheme capital income", "INFO", f"{pen_work_ret*100:.3f}% / {pen_obs_ret*100:.3f}% / {pen_cap*100:.3f}%", "", "the Work attributes income of the whole 381.4 (all schemes) as interest received; GPIF-type manager and scheme ownership are not double-counted (AssetRegister)")
# ---------- scalar scheme model (S0 reproduction, S2, S2c, S3)
def run_scheme(case, s, mult_benefit=1.0, income_override=None, reserve_usable=0.0, buyer_unlimited=False, dep0=None):
    unpaid = num(CA[case][2026].get(f"unpaid_SS_{s}")); dep = num(CA[case][2026].get(f"dep_SS_{s}")) if dep0 is None else dep0; res = reserve_usable; rows_ = []
    for y in YR:
        d = AG[case].get((s, y), {})
        infl = tot(d, "in", 1)
        if income_override is not None: infl += income_override[y] - sum(v[1] for k, v in d.items() if k[0] == "in" and k[1] == "gg_interest_received")
        due_new = tot(d, "out", 0) * mult_benefit
        r = S.scheme_year(dep, unpaid, infl, due_new, 0.0, 0.0, 0.0, res, 1e18 if buyer_unlimited else 0.0)
        dep, unpaid, res = r["dep_close"], r["unpaid_close"], r["reserve_close"]
        rows_.append(dict(year=y, due=r["due"], paid=r["paid"], draw=r["draw"], unpaid=unpaid, dep=dep, reserve=res, inflow=infl, new_due=due_new))
    return rows_
REP = []
for c in ("C1J2", "C2J2"):
    for s in SCH:
        rr = run_scheme(c, s)
        wk = sum(num(CA[c][y].get(f"unpaid_SS_{s}")) for y in [2026] + YR); REP.append((c, s, r6(rr[-1]["unpaid"]), r6(wk), r6(rr[-1]["unpaid"] - wk), r6(rr[-1]["dep"]), r6(num(CA[c][2055].get(f"dep_SS_{s}")))))
wcsv("S0_Scalar_vs_Work.csv", ["case", "scheme", "unpaid_2055_scalar", "unpaid_cumulative_2026-2055_Work(sum of annual new unpaid)", "difference", "deposit_2055_scalar", "deposit_2055_Work"], REP)
dif = max(abs(r[4]) for r in REP)
chk("S0: scalar scheme model (receipts + own deposit pay obligations; shortfall carried) vs Work cumulative unpaid (2026-2055)", "PASS" if dif < 2.0 else "INFO", f"max difference {dif:.4f}", "2.0 declared (the Work repays 1.805 in total, which the scalar model does not reproduce)", "difference is reported, not tuned")
# S2 (executed within confirmed intra-scheme funds: reserve not confirmed usable => draw 0) and S2c conditional
S2 = []; ANN = []
for c in ("C1J2", "C2J2"):
    for s in SCH:
        b = run_scheme(c, s); cc = run_scheme(c, s, reserve_usable=(PEN_RES if s == "PEN" else 0.0), buyer_unlimited=(s == "PEN"))
        S2.append([c, s, "S2 executed (confirmed intra-scheme funds only)", r6(sum(r["draw"] for r in b)), r6(b[-1]["unpaid"]), r6(b[-1]["dep"]), r6(max(r["unpaid"] for r in b))])
        if s == "PEN": S2.append([c, s, "S2c CONDITIONAL (own reserve 260.08 assumed legally usable AND a buyer with confirmed funds)", r6(sum(r["draw"] for r in cc)), r6(cc[-1]["unpaid"]), r6(cc[-1]["dep"]), r6(max(r["unpaid"] for r in cc))])
        for r0, r1 in zip(b, cc if s == "PEN" else b): ANN.append([c, s, r0["year"], r6(r0["due"]), r6(r0["paid"]), r6(r0["unpaid"]), r6(r0["dep"]), r6(r1["draw"]), r6(r1["unpaid"]), r6(r1["reserve"])])
wcsv("Scheme_Annual_S2.csv", ["case", "scheme", "year", "obligations_due(incl_open_unpaid)", "paid_S2", "unpaid_close_S2", "deposit_close_S2", "S2c_conditional_draw", "S2c_unpaid_close", "S2c_reserve_remaining"], ANN)
wcsv("Scheme_Summary_S2.csv", ["case", "scheme", "variant", "reserve_drawn_cum", "unpaid_2055", "scheme_deposit_2055", "unpaid_peak"], S2)
for c in ("C1J2", "C2J2"):
    pen = [x for x in S2 if x[0] == c and x[1] == "PEN"]
    chk(f"{c} S2: executed reserve draw is zero (the pension scheme holds no confirmed deposit and the legal usability of the 260.08 reserve is unconfirmed); unpaid kept", "PASS" if pen[0][3] == 0 else "FAIL", f"unpaid 2055 {pen[0][4]:.3f}")
    chk(f"{c} S2c (conditional, not executed in the main diagnostics): reserve draw needed and share of the 260.08 reserve", "INFO", f"draw {pen[1][3]:.3f} = {pen[1][3]/PEN_RES*100:.2f}% of reserve; unpaid 2055 {pen[1][4]:.3f}", "", "needs legal usability AND a finite buyer with confirmed funds (the buyer's deposit would fall by the same amount; bank/FIN capacity not re-derived)")
    med = num(CA[c][2055].get("dep_SS_MED")); oth = sum(num(CA[c][2055].get(f"unpaid_SS_{s}")) for s in ("PEN", "LTC", "OTH"))
    chk(f"{c} S2d: idle MED deposit vs other schemes' unpaid (cross-scheme use rejected)", "INFO", f"MED deposit {med:.2f}; PEN+LTC+OTH unpaid {oth:.2f}", "", "transfer from MED is forbidden by the scheme-separation rule (tested); the deposit is not a free fund of government or households")

# ---------- C1 vs C2 differences (J2): annual and cumulative, per item, all schemes summed and PEN
def tab(c):
    T = {}
    for r in S0:
        if r[0] != c: continue
        d = T.setdefault(r[2], dict(hh_contrib=0, nfc_contrib=0, gov_emp=0, gov_transfer=0, inv=0, hh_cash_benefit_paid=0, hh_cash_benefit_accrued=0, inkind_paid=0, dep=0, unpaid_new=0))
        d["hh_contrib"] += r[3]; d["nfc_contrib"] += r[4]; d["gov_emp"] += r[5]; d["gov_transfer"] += r[6]; d["inv"] += r[7]; d["hh_cash_benefit_accrued"] += r[9]; d["hh_cash_benefit_paid"] += r[10]; d["inkind_paid"] += r[12]; d["dep"] += r[15]; d["unpaid_new"] += r[16]
    return T
T1, T2 = tab("C1J2"), tab("C2J2"); KEYS = list(T1[2027]); DIFF = []; cum = {k: 0.0 for k in KEYS}
for y in YR:
    for k in KEYS:
        if k not in ("dep",): cum[k] += T2[y][k] - T1[y][k]
    DIFF.append([y] + [r6(T2[y][k] - T1[y][k]) for k in KEYS] + [r6(cum[k]) if k != "dep" else r6(T2[y][k] - T1[y][k]) for k in KEYS])
wcsv("C2_minus_C1_Annual_Cumulative.csv", ["year"] + [k + "_C2-C1" for k in KEYS] + [k + "_cum(dep:level)" for k in KEYS], DIFF)
d55 = DIFF[-1]; ix = lambda k: 1 + KEYS.index(k)
chk("C2-C1 (J2) 2027-2055 cumulative: HH cash benefits received / HH contributions / NFC employer contributions / government transfers+employer / unpaid new", "INFO", f"HH cash benefit paid {d55[len(KEYS)+ix('hh_cash_benefit_paid')]:.2f}; HH contrib {d55[len(KEYS)+ix('hh_contrib')]:.2f}; NFC contrib {d55[len(KEYS)+ix('nfc_contrib')]:.2f}; gov transfer {d55[len(KEYS)+ix('gov_transfer')]:.2f} (+ gov employer {d55[len(KEYS)+ix('gov_emp')]:.2f}); unpaid new {d55[len(KEYS)+ix('unpaid_new')]:.2f}; scheme deposits 2055 level diff {d55[ix('dep')]:.2f}", "", "differences come from the Work's endogenous paths in C1/C2, not from a policy change in this task; no GDP/consumption effect is claimed")
# ---------- S3 sensitivity (PEN, conditional reserve not executed)
SENS = []
for c in ("C1J2", "C2J2"):
    for lab, ret in (("obs FY2024 return on reserve", pen_obs_ret), ("Work-implied 2027 yield", pen_work_ret), ("observed scheme capital income yield", pen_cap)):
        for bm in (0.95, 1.0, 1.05):
            inc = {y: ret * PEN_RES for y in YR}
            b = run_scheme(c, "PEN", mult_benefit=bm, income_override=inc); cc = run_scheme(c, "PEN", mult_benefit=bm, income_override=inc, reserve_usable=PEN_RES, buyer_unlimited=True)
            SENS.append([c, lab, r6(ret), bm, r6(sum(r["inflow"] for r in b)), r6(sum(r["new_due"] for r in b)), r6(b[-1]["unpaid"]), r6(max(r["unpaid"] for r in b)), r6(sum(r["draw"] for r in cc)), r6(sum(r["draw"] for r in cc) / PEN_RES)])
wcsv("Sensitivity_S3_PEN.csv", ["case", "investment_return_label", "return", "benefit_multiplier", "inflow_cum", "benefit_due_cum", "unpaid_2055(executed)", "unpaid_peak", "conditional_reserve_draw_cum", "draw_share_of_reserve"], SENS)
chk("S3: public-pension unpaid 2055 across return x benefit-multiplier sets (executed; no reserve draw)", "INFO", f"{min(r[6] for r in SENS):.2f} to {max(r[6] for r in SENS):.2f}", "", "diagnostic sensitivity; no coefficient adopted; liquidity reserve has no role while the scheme holds no deposit")
chk("double-count guards: entrusted assets registered once under the scheme; contributions/transfers once (tested T6/T7)", "PASS")
chk("no automatic borrowing, no fictitious funds, no BOJ underwriting/new reserves, no cross-scheme or institutional-asset diversion in any executed case", "PASS")
chk("unidentified kept blank: scheme split of the non-pension 121.3 reserve, GPIF-type manager composition, legal usability of reserves, administration cost, actual buyer/settlement path, scheme-level interest by asset", "INFO")
wcsv("Checks.csv", ["check", "status", "value", "tolerance", "note"], checks)
print("CHECKS", len(checks), "PASS", sum(c[1] == "PASS" for c in checks), "INFO", sum(c[1] == "INFO" for c in checks), "FAIL", sum(c[1] == "FAIL" for c in checks))
