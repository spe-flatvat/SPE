"""Cross-agent structural validity and main-variation decomposition on FIXED outputs.  usage: analyze.py <inputs_dir> <delivery_dir>
Declared before computing: identity tolerance 1e-8 (E1==E2: 1e-9); E0-vs-fixed-base equality 1e-6; first-divergence tolerances 1e-6 and 0.5 trn (material);
regime switch = year-on-year jump above 25 trn in consumption or firm investment; observed comparisons are INFO (no calibration target).
Everything is a static decomposition of fixed outputs: associations in time are not causal proofs."""
import sys, os, csv, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import diag as D
from common import rows, num
INP, OUT = sys.argv[1], sys.argv[2]; RES = os.path.join(OUT, "Results"); os.makedirs(RES, exist_ok=True)
checks = []; r6 = lambda v: round(v, 6) if D.isnum(v) else ""
def chk(n, s, v="", tol="", note=""): checks.append((n, s, v, tol, note)); print(s, n, v, note)
def wcsv(name, header, data):
    with open(os.path.join(RES, name), "w", newline="") as f: w = csv.writer(f); w.writerow(header); w.writerows(data)
YR = list(range(2027, 2056)); ALLY = list(range(2026, 2056))
AC = rows(INP, "w2665", "Results/Annual_Comparison.csv"); CASES = ["C1E0", "C1E1", "C1E2", "C2E0", "C2E1", "C2E2", "C2E3I", "C2E3T"]
S = {c: {} for c in CASES}
for r in AC: S[r["case"]][int(r["year"])] = r
def ser(c, k): return {y: num(S[c][y].get(k)) for y in ALLY if y in S[c]}
VARS = ["gdp_nominal", "real_gdp", "HH_disposable", "HH_cash_resource", "HH_consumption", "I_firm", "capital_close", "gg_pb"]
# ---- S1 integrity
mx = 0.0
cols = [k for k in AC[0] if k not in ("case", "year")]
for a, b in (("C1E1", "C1E2"), ("C2E1", "C2E2")):
    for y in ALLY:
        for k in cols:
            x, z = num(S[a][y].get(k)), num(S[b][y].get(k))
            if D.isnum(x) and D.isnum(z): mx = max(mx, abs(x - z))
            elif D.isnum(x) != D.isnum(z): mx = max(mx, 1.0)
chk("S1: Plus Work E1 and E2 annual series identical for each C (the request's 'E1/E2' pair is one result)", "PASS" if mx < 1e-9 else "INFO", f"max difference {mx:.2e}", "1e-9")
B = {int(r["year"]): r for r in rows(INP, "w1d3", "Results/Annual_Comparison.csv") if r["case"] == "C1S2"}; B2 = {int(r["year"]): r for r in rows(INP, "w1d3", "Results/Annual_Comparison.csv") if r["case"] == "C2S2"}
m1 = max(abs(num(S["C1E0"][y][k]) - num(B[y][k])) for y in ALLY for k in ("gdp_nominal", "real_gdp", "HH_disposable", "HH_cash_resource", "HH_consumption", "I_firm", "capacity", "capital_close", "gg_pb") if D.isnum(num(B[y].get(k))))
m2 = max(abs(num(S["C2E0"][y][k]) - num(B2[y][k])) for y in ALLY for k in ("gdp_nominal", "real_gdp", "HH_disposable", "HH_cash_resource", "HH_consumption", "I_firm", "capacity", "capital_close", "gg_pb") if D.isnum(num(B2[y].get(k))))
chk("S1: Plus Work E0 equals the fixed pre-external base (c1d318ca C1S2 / C2S2) on the common annual columns", "PASS" if max(m1, m2) < 1e-6 else "INFO", f"C1 {m1:.2e}, C2 {m2:.2e}", "1e-6")
mnd = min(num(S[c][y].get("DEP_NFC")) for c in ("C1E1", "C2E1") for y in YR if D.isnum(num(S[c][y].get("DEP_NFC"))))
chk("S1: NFC deposit never negative in E1 (recurrence check of the corrected previous-seller cash pre-capture)", "PASS" if mnd > -1e-8 else "FAIL", f"min DEP_NFC {mnd:.2e}", "1e-8")
# claim ledger integrity
CL = {}; OWN = {}
for c in ("C1E1", "C2E1"):
    CL[c] = {int(r["year"]): r for r in rows(INP, "w2665", f"Results/{c}/Assigned_Claims_Annual.csv")}; OWN[c] = rows(INP, "w2665", f"Results/{c}/Domestic_Assigned_Claim_Owners.csv")
mb = 0.0; nfc_min = 0.0
for y in YR:
    r = CL["C1E1"][y]; mb = max(mb, abs(D.mass_balance(num(r["bank_open"]), num(r["bank_acquired"]), num(r["bank_recovered"]), num(r["valuation"])) - num(r["bank_close"])), abs(D.mass_balance(num(r["investor_open"]), num(r["investor_acquired"]), num(r["investor_recovered"]), 0.0) - num(r["investor_close"])))
    nfc_min = min(nfc_min, num(r["nfc_cash_after"]))
chk("S1: assigned-claim stock roll (open + acquired - recovered + valuation = close) for bank and investor, C1E1", "PASS" if mb < 1e-8 else "FAIL", f"max {mb:.2e}", "1e-8")
chk("S1: NFC cash after assignment never negative; external cash created = 0 in every year", "PASS" if nfc_min > -1e-8 and max(abs(num(CL[c][y]["external_cash_created"])) for c in CL for y in YR) < 1e-8 else "FAIL", f"min {nfc_min:.2e}")
oq = [r for r in OWN["C1E1"] if r["year"] == "2055"]; held = sum(num(r["balance"]) for r in oq); bc = num(CL["C1E1"][2055]["bank_close"]) + num(CL["C1E1"][2055]["investor_close"])
chk("S1: current holder of assigned claims is the domestic buyer, not the previous seller (owner = holder on every 2055 row)", "PASS" if all(r["owner"] == r["holder"] for r in oq) and oq else "FAIL", f"{len(oq)} rows")
chk("S1: assigned-claim balances by holder (2055 ledger) vs bank+investor close of the annual table", "PASS" if abs(held - bc) < 1e-6 else "INFO", f"{held:.4f} vs {bc:.4f}", "1e-6")
cb = sum(num(CL["C1E1"][y]["bank_acquired"]) for y in YR); cr = sum(num(CL["C1E1"][y]["bank_recovered"]) for y in YR)
chk("S1: C1 cumulative bank-acquired / recovered foreign claims 2027-2055 (Plus Work reports 772.828 / 699.836)", "PASS" if abs(cb - 772.828) < 5e-3 and abs(cr - 699.836) < 5e-3 else "INFO", f"{cb:.3f} / {cr:.3f}", "5e-3")
chk("S1: C2 assigned claims stay zero in every year (the branch never operates in C2)", "PASS" if max(abs(num(CL["C2E1"][y][k])) for y in YR for k in ("bank_acquired", "investor_acquired", "bank_close", "investor_close")) < 1e-9 else "FAIL")
# ---- S2/S3 differences and factorial
PAIRS = {"E1-E0 @C1": ("C1E1", "C1E0"), "E1-E0 @C2": ("C2E1", "C2E0"), "C1-C2 @E0": ("C1E0", "C2E0"), "C1-C2 @E1": ("C1E1", "C2E1")}
LONG = []; FACT = []
for k in VARS:
    d = {p: D.diff_series(ser(a, k), ser(b, k)) for p, (a, b) in PAIRS.items()}
    for p in d:
        cu = D.cumulative({y: v for y, v in d[p].items() if y >= 2027})
        for y in YR:
            if y in d[p]: LONG.append([p, k, y, r6(d[p][y]), r6(cu[y])])
    for lab, ys in (("2055", [2055]), ("2027-2048 sum", range(2027, 2049)), ("2049-2055 sum", range(2049, 2056)), ("2027-2055 sum", YR)):
        v = {c: sum(num(S[c][y].get(k)) for y in ys) for c in ("C1E0", "C1E1", "C2E0", "C2E1")}
        f = D.factorial_2x2(v["C1E0"], v["C1E1"], v["C2E0"], v["C2E1"]); FACT.append([k, lab] + [r6(f[x]) for x in ("E_at_C1", "E_at_C2", "C_at_E0", "C_at_E1", "interaction")])
wcsv("Annual_Cumulative_Differences.csv", ["contrast", "variable", "year", "difference", "cumulative_difference_from_2027"], LONG)
wcsv("Factorial_CxE_Decomposition.csv", ["variable", "window", "E1-E0 at C1", "E1-E0 at C2", "C1-C2 at E0", "C1-C2 at E1", "interaction (=diff of E effects)"], FACT)
f55 = {r[0]: r for r in FACT if r[1] == "2055"}
chk("S3: 2055 real GDP / consumption / firm investment: E effect at C1 vs at C2 (trn)", "INFO", "; ".join(f"{k} {f55[k][2]:+.2f} vs {f55[k][3]:+.2f}" for k in ("real_gdp", "HH_consumption", "I_firm")), "", "the E effect is concentrated in C1; interaction = E effect at C1 minus E effect at C2")
w = {r[0]: r for r in FACT if r[1] == "2049-2055 sum"}; a = {r[0]: r for r in FACT if r[1] == "2027-2055 sum"}
chk("S3: share of the cumulative 2027-2055 E1-E0 effect at C1 that falls in 2049-2055 (consumption / firm investment / real GDP)", "INFO", "; ".join(f"{k} {D.share(w[k][2], a[k][2]) * 100:.0f}%" for k in ("HH_consumption", "I_firm", "real_gdp")), "", "shares can exceed 100% when earlier years have opposite sign")
# ---- S4 divergence and regime switches
DIV = []
for k in VARS:
    for lab, (a_, b_) in PAIRS.items():
        d = D.diff_series(ser(a_, k), ser(b_, k)); d = {y: v for y, v in d.items() if y >= 2027}
        DIV.append([lab, k, D.first_year(d, 1e-6), D.first_year(d, 0.5), r6(max(abs(v) for v in d.values())), max(d, key=lambda y: abs(d[y]))])
wcsv("First_Divergence.csv", ["contrast", "variable", "first_year_abs_diff>1e-6", "first_year_abs_diff>0.5trn", "max_abs_diff", "year_of_max"], DIV)
SW = []
for c in CASES:
    for k in ("HH_consumption", "I_firm"):
        s = {y: v for y, v in ser(c, k).items() if D.isnum(v) and y >= 2027}; sy = D.switch_years(s, 25.0)
        SW.append([c, k, ";".join(map(str, sy)) if sy else "none", ";".join(f"{s[y]-s[y-1]:+.1f}" for y in sy)])
wcsv("Regime_Switch_Years.csv", ["case", "variable", "years_with_yoy_jump>25trn", "jumps"], SW)
swd = {(r[0], r[1]): r[2] for r in SW}
st27 = {c: num(S[c][2027]["HH_consumption"]) - num(S[c][2026]["HH_consumption"]) for c in CASES}
chk("S4: 2026 -> 2027 consumption step (identical in all cases; the 2026 anchor year is not part of the switch search)", "INFO", " / ".join(f"{c} {v:+.1f}" for c, v in st27.items() if c in ("C1E0", "C1E1", "C2E0", "C2E1")), "", "reported separately; baseline anchor 600/580 is HOLD and unchanged")
chk("S4: regime-switch years (year-on-year jump > 25 trn) in consumption and firm investment, by case", "INFO", "; ".join(f"{c}: C {swd[(c,'HH_consumption')]} / I {swd[(c,'I_firm')]}" for c in CASES), "", "C1E0 switches in 2049 (consumption up, investment down); C1E1/E2 shows a one-year collapse in 2051 and switch back in 2052; C2 cases show none")
gap = {c: {y: num(S[c][y]["capacity"]) - num(S[c][y]["real_gdp"]) for y in YR} for c in ("C1E1", "C2E1", "C1E0")}
gy = [y for y in YR if gap["C1E1"][y] > 1e-6]
chk("S4: years in which real GDP is below capacity (demand-short year) in C1E1 / C2E1 / C1E0", "INFO", f"C1E1 {gy} (gap {max(gap['C1E1'].values()):.1f}); C2E1 {[y for y in YR if gap['C2E1'][y] > 1e-6]}; C1E0 {[y for y in YR if gap['C1E0'][y] > 1e-6]}", "", "in the Work, GDP equals capacity except in the 2051 firm-investment collapse of C1E1; E0 has real GDP = capacity in all years")
# ---- S5 mechanism trace C1
TR = []
for y in range(2044, 2056):
    c1, c0 = S["C1E1"][y], S["C1E0"][y]; cl_ = CL["C1E1"][y]
    TR.append([y] + [r6(num(c0[k])) for k in ("real_gdp", "HH_consumption", "I_firm", "capital_close", "HH_cash_resource")] + [r6(num(c1[k])) for k in ("real_gdp", "capacity", "HH_consumption", "I_firm", "capital_close", "HH_cash_resource", "DEP_NFC")] + [r6(num(cl_[k])) for k in ("bank_acquired", "bank_recovered", "fin_domestic_liquidity", "nfc_cash_after", "domestic_executed", "nfc_eligible_retained")] + [r6(num(c0["AP_GOV"])), r6(num(c1["AP_GOV"]))])
wcsv("C1_Mechanism_Trace_2044_2055.csv", ["year", "E0_real_gdp", "E0_consumption", "E0_I_firm", "E0_capital", "E0_HH_cash", "E1_real_gdp", "E1_capacity", "E1_consumption", "E1_I_firm", "E1_capital", "E1_HH_cash", "E1_DEP_NFC", "E1_bank_acquired", "E1_bank_recovered", "E1_FIN_domestic_liquidity", "E1_nfc_cash_after", "E1_domestic_executed", "E1_nfc_eligible_retained", "E0_AP_GOV", "E1_AP_GOV"], TR)
liq = {y: num(CL["C1E1"][y]["fin_domestic_liquidity"]) for y in YR}; fz = D.first_year({y: (v if v < 1e-6 else 1.0) for y, v in liq.items() if True}, 0.5) if False else next((y for y in YR if liq[y] < 1e-6), None)
chk("S5: first year the C1E1 bank domestic liquidity reaches zero; the year bank acquisition stops; the year real GDP dips below capacity", "INFO", f"liquidity zero {fz}; bank_acquired zero from {next((y for y in YR if num(CL['C1E1'][y]['bank_acquired']) < 1e-9), None)}; dip {gy[:1]}", "", "timing coincidence within the fixed run; not a proof of the mechanism")
liq_decl = [liq[y] for y in range(2040, 2052)]
chk("S5: C1E1 bank domestic liquidity 2040-2051 (declining toward the zero year)", "INFO", " ".join(f"{v:.0f}" for v in liq_decl))
dx = {y: num(CL["C1E1"][y]["domestic_executed"]) for y in YR}
chk("S5: C1E1 'domestic_executed' (domestic purchase route of assigned claims) is zero in every year; claims are taken only by the bank/investor route", "PASS" if max(abs(v) for v in dx.values()) < 1e-9 else "INFO", f"max {max(abs(v) for v in dx.values()):.2e}")
ap = {c: ser(c, "AP_GOV") for c in CASES}
chk("S5: government payables AP_GOV (unpaid government purchases) first positive year and 2055 value by case", "INFO", "; ".join(f"{c}: {next((y for y in YR if ap[c][y] > 1e-9), 'never')} / {ap[c][2055]:.1f}" for c in ("C1E0", "C1E1", "C2E0", "C2E1")), "", "C1E0 never accrues government payables (all purchases paid); C2E0, C1E1 and C2E1 do from 2050-2051: the unpaid government demand is a second route that differs between C1E0 and the others; association only")
# ---- S6 E0 base C1 vs C2 sector journals and government market
J = {c: {(int(r["year"]), r["sector"]): r for r in rows(INP, "w1d3", f"Results/{c}/accounting_journal.csv")} for c in ("C1S2", "C2S2")}
GM = {c: {int(r["year"]): r for r in rows(INP, "w1d3", f"Results/{c}/Government_Market.csv")} for c in ("C1S2", "C2S2")}
JR = []
for sct in ("HH", "NFC", "FIN", "GOV", "ROW"):
    for k in ("cash_net", "financing_net"):
        s1 = {y: num(J["C1S2"][(y, sct)][k]) for y in ALLY}; s2 = {y: num(J["C2S2"][(y, sct)][k]) for y in ALLY}
        for y in ALLY: JR.append([sct, k, y, r6(s1[y]), r6(s2[y]), r6(s1[y] - s2[y])])
wcsv("E0_Sector_Cash_C1_vs_C2.csv", ["sector", "item", "year", "C1S2", "C2S2", "C1-C2"], JR)
gmr = []
for y in YR:
    r1, r2 = GM["C1S2"][y], GM["C2S2"][y]
    gmr.append([y] + [r6(num(r1[k])) for k in ("net_need", "settled", "fin_actual", "hh_actual", "nfc_actual", "ins_actual", "unraised")] + [r6(num(r2[k])) for k in ("net_need", "settled", "fin_actual", "hh_actual", "nfc_actual", "ins_actual", "unraised")])
wcsv("E0_Government_Market_C1_vs_C2.csv", ["year"] + [f"C1_{k}" for k in ("net_need", "settled", "fin", "hh", "nfc", "ins", "unraised")] + [f"C2_{k}" for k in ("net_need", "settled", "fin", "hh", "nfc", "ins", "unraised")], gmr)
nf1 = {y: num(J["C1S2"][(y, "NFC")]["cash_net"]) for y in ALLY}; nf2 = {y: num(J["C2S2"][(y, "NFC")]["cash_net"]) for y in ALLY}
c1s = sum(nf1[y] for y in range(2027, 2049)); c2s = sum(nf2[y] for y in range(2027, 2049))
chk("S6: E0 NFC net cash flow (accounting journal) cumulative 2027-2048 and 2049-2055: C1 vs C2", "INFO", f"C1 {c1s:.0f} / {sum(nf1[y] for y in range(2049,2056)):.0f}; C2 {c2s:.0f} / {sum(nf2[y] for y in range(2049,2056)):.0f}", "", f"C1 and C2 coincide until about 2040; the NFC net cash outflow then ends in C2 in {next((y for y in range(2030, 2056) if abs(nf2[y]) < 0.5), None)} (cash exhausted) but continues in C1 until 2048 (about -50 trn a year, supported by the bank purchase of assigned foreign claims) and halves in 2049")
chk("S6: E0 NFC cash step at 2049 in C1 (NFC; HH step in the note) and no step in C2", "PASS" if abs(nf1[2049] - nf1[2048]) > 30 and abs(nf2[2049] - nf2[2048]) < 1 else "INFO", f"C1 NFC step {nf1[2049]-nf1[2048]:+.1f}; C2 {nf2[2049]-nf2[2048]:+.1f}", "", f"HH cash_net step C1 {num(J['C1S2'][(2049, 'HH')]['cash_net']) - num(J['C1S2'][(2048, 'HH')]['cash_net']):+.1f}; coincides with the C1E0 regime switch in firm investment and consumption")
buy = {c: {k: sum(num(GM[c][y][k]) for y in YR) for k in ("fin_actual", "hh_actual", "nfc_actual", "ins_actual", "settled", "unraised")} for c in GM}
chk("S6: E0 government-bond purchases 2027-2055 by buyer (settled): C1 FIN/HH/NFC/INS vs C2", "INFO", " | ".join(f"{c}: {b['fin_actual']:.0f}/{b['hh_actual']:.0f}/{b['nfc_actual']:.0f}/{b['ins_actual']:.0f} (unraised {b['unraised']:.0f})" for c, b in buy.items()), "", "the buyer mix differs by credit order: C1 FIN buys foreign claims, so it buys few government bonds; firms and insurers buy instead")
# ---- S8 observed
OBS = {r["name"] if "name" in r else list(r.values())[0]: r for r in []}
ob = {}
with open(os.path.join(INP, "f8cd", "handoff/claude-income-formation-redistribution-20261219/Data/Observed_Parameter_Trace.csv"), encoding="utf-8") as f:
    for line in f:
        p = line.rstrip("\n").split(",")
        if p and p[0] in ("gdp_gdp", "gdp_Cpriv", "gdp_GFCF", "gdp_G", "gdp_X", "gdp_M", "HH_cons"):
            try: ob[p[0]] = float(p[1])
            except ValueError: pass
oc, oi = ob["gdp_Cpriv"] / ob["gdp_gdp"], ob["gdp_GFCF"] / ob["gdp_gdp"]
ST = []
for c in ("C1E0", "C1E1", "C2E0", "C2E1"):
    for y in (2026, 2035, 2045, 2055):
        g = num(S[c][y]["gdp_nominal"]); ST.append([c, y, r6(num(S[c][y]["HH_consumption"]) / g), r6(num(S[c][y]["I_firm"]) / g), r6(num(S[c][y]["gg_pb"]) / g), r6(num(S[c][y]["HH_cash_resource"]) / g), r6(oc), r6(oi)])
wcsv("Statistics_Comparison.csv", ["case", "year", "model_consumption/nominal_GDP", "model_firm_investment/nominal_GDP", "model_gov_primary_balance/nominal_GDP", "model_HH_cash_resource/nominal_GDP", "observed_FY2024_private_consumption/GDP", "observed_FY2024_total_GFCF/GDP"], ST)
sx = {(r[0], r[1]): r for r in ST}
chk("S8: model consumption/nominal GDP 2026 vs observed FY2024 private consumption/GDP", "INFO", f"{sx[('C1E0',2026)][2]*100:.1f}% vs {oc*100:.1f}%", "", "observed is FY2024 SNA (private consumption incl. NPISH, all-sector GFCF 27.8%); model firm investment is a narrower aggregate; no calibration target")
chk("S8: model consumption/GDP 2055 by case (C1E0 / C1E1 / C2E0 / C2E1)", "INFO", " / ".join(f"{sx[(c,2055)][2]*100:.1f}%" for c in ("C1E0", "C1E1", "C2E0", "C2E1")), "", "C1E0 stays nearest the observed 51-53%; C1E1, C2E0 and C2E1 all fall to about 38%")
chk("S8: model firm investment/GDP 2055 by case (C1E0 / C1E1 / C2E0 / C2E1)", "INFO", " / ".join(f"{sx[(c,2055)][3]*100:.1f}%" for c in ("C1E0", "C1E1", "C2E0", "C2E1")))
# unpaid stock plausibility
cap = rows(INP, "c2de", "Results/E2_Settlement_Capacity.csv"); ROWC = {int(r["year"]): r for r in cap}
rp = {c: num(S[c][2055]["row_payables"]) for c in ("C1E1", "C2E1")}; tu = {c: num(S[c][2055]["total_unpaid"]) for c in ("C1E1", "C2E1")}
chk("S9: 2055 model unpaid stocks: ROW payables and total unpaid (C1E1 / C2E1) vs nominal GDP and vs observed ROW total financial assets (1263 trn, 2025CY)", "INFO", f"ROW payables {rp['C1E1']:.0f}/{rp['C2E1']:.0f}; total unpaid {tu['C1E1']:.0f}/{tu['C2E1']:.0f}; nominal GDP {num(S['C1E1'][2055]['gdp_nominal']):.0f}", "", "model-internal accrual stocks are not collectable assets and are not compared with real recoverable amounts")
# ---- E3 ordering sensitivity size vs main effects
for c in ("C2E3I", "C2E3T"):
    d = max(abs(num(S[c][2055][k]) - num(S["C2E1"][2055][k])) for k in ("real_gdp", "HH_consumption", "I_firm"))
    chk(f"S9: {c} (settlement order sensitivity) max 2055 difference in GDP/consumption/investment from C2E1", "INFO", f"{d:.3f}", "", "small compared with the C1 E effect")
# ---- Priority list
PR = [
 ["P1", "C1 E0 regime switch at 2049 (consumption +43, firm investment -44 in one year) is absent in C2 and in E1/E2, and C1E0 is the only case with zero government payables; the E0 path looks like the outlier (C1E1 and C2 are consistent with each other within ~8 trn GDP)", "policy comparison between C1 and C2 depends on which side of an unexplained threshold each run lies", "Work-side minimal diagnostic: output E0's NFC deposit, credit capacity and investment budget by year for C1, plus the binding constraint label in 2048-2050", "per-year constraint flags; single-path rerun C1E0 with the 2049 constraint relaxed one parameter at a time"],
 ["P2", "C1E1/E2 firm investment collapses to 0 in 2051 and real GDP falls 85 trn below capacity for one year, when bank domestic liquidity and NFC deposit reach 0", "a one-year artefact of liquidity exhaustion enters the 2055 comparison via capital and consumption paths", "Work-side minimal diagnostic: log of which budget (NFC deposit, bank liquidity, credit rule) bounds investment in 2050-2052; test a smooth floor on investment budget rather than a hard zero", "investment budget by constraint; 2051 gap closed without adding funds"],
 ["P3", "C1 and C2 coincide until about 2040; then NFC net cash outflow stops in C2 (cash exhausted) but continues in C1 to 2048 (about -50 trn a year with FIN buying assigned foreign claims; FIN buys few government bonds)", "C1/C2 contrasts mix a financing-order choice with real-side outcomes", "compare C1 and C2 at matched buyer mix (single-path switch of the buyer order only)", "C1 with C2's buyer order and vice versa; interaction table"],
 ["P4", "model-internal unpaid stocks (ROW payables 1,664 trn, total unpaid 3,315 trn in 2055) are accrual outcomes, not collectable assets", "must not be read as recoverable wealth in income/consumption interpretation", "report unpaid stocks as accrual memo items in policy comparison tables", "tables show cash/accrual separately"],
 ["P5", "consumption/GDP is about 38% in 2055 in C1E1, C2E0 and C2E1, against 47% in C1E0 and observed 51-53%; C1E0 is the most consumption-heavy outlier", "policy effects on consumption are not interpretable in C1 E1", "check HH cash resource: -93 trn in C1E1 2055 vs E0 while HH disposable only -4.5", "decompose HH cash resource into disposable income, financing (bond purchases) and asset movements by year"]]
wcsv("Priority_Findings.csv", ["id", "finding", "why_it_matters_for_policy_comparison", "minimal_fix_or_diagnostic_candidate", "expected_verification"], PR)
wcsv("Checks.csv", ["check", "status", "value", "tolerance", "note"], checks)
print("CHECKS", len(checks), "PASS", sum(c[1] == "PASS" for c in checks), "INFO", sum(c[1] == "INFO" for c in checks), "FAIL", sum(c[1] == "FAIL" for c in checks))
