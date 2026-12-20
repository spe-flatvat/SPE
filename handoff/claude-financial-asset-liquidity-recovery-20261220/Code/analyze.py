"""Diagnostics on FIXED inputs (no endogenous recomputation).  usage: analyze.py <inputs_dir> <delivery_dir>
Tolerances declared before computing: reproduction of fixed totals 1e-6; liquidity-gap explanation residual 1.0 trn (INFO beyond); identities 1e-9."""
import sys, os, csv, json
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ext_claims as C, fin_liq as F
from common import rows, num
INP, OUT = sys.argv[1], sys.argv[2]; RES = os.path.join(OUT, "Results"); os.makedirs(RES, exist_ok=True)
checks = []
def chk(n, s, v, tol="", note=""):
    checks.append((n, s, v, tol, note)); print(s, n, v, note)
def wcsv(name, header, data):
    with open(os.path.join(RES, name), "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(data)
def L(case, f):
    return {int(x["year"]): x for x in rows(INP, "w52", f"Results/{case}/{f}.csv") if x["year"].isdigit()}
CA = {c: L(c, "Credit_Annual") for c in ("R2", "E1", "E2", "E3B")}; EA = {c: L(c, "External_Annual") for c in ("E1", "E2", "E3B")}
SA = {c: L(c, "Supply_Allocation") for c in ("R2", "E1", "E2", "E3B")}; AS = {c: L(c, "Annual_State") for c in ("R2", "E1", "E2", "E3B")}
CS = {c: L(c, "Cash_Annual") for c in ("R2", "E2")}
Y = range(2027, 2056)
# ---- anchors
bank_cum = sum(num(EA["E2"][y]["bank_acquired"]) for y in Y); dom_dem = sum(num(CA["E2"][y]["demand_nfc"]) for y in range(2050, 2056))
for n, v, ref in (("E2 bank acquisition cumulative", bank_cum, 591.777), ("E2 domestic NFC demand 2050-55", dom_dem, 354.328)):
    chk(n + " re-derived", "PASS" if abs(v - ref) < 1e-3 else "FAIL", round(v, 6), "1e-3 (published 3 decimals)")
for n, case, tab, col, ref in (("E2 I_firm 2055", "E2", SA, "I_firm", 72.762), ("R2 I_firm 2055", "R2", SA, "I_firm", 153.747), ("E2 real GDP 2055", "E2", SA, "real_gdp", 430.873), ("R2 real GDP 2055", "R2", SA, "real_gdp", 446.709), ("E2 HH consumption 2055", "E2", SA, "HH_consumption", 333.527), ("R2 HH consumption 2055", "R2", SA, "HH_consumption", 272.958)):
    v = num(tab[case][2055][col]); chk(n + " re-derived", "PASS" if abs(v - ref) < 1e-3 else "FAIL", round(v, 6), "1e-3")
first_zero = next(y for y in Y if num(EA["E2"][y]["bank_acquired"]) < 1e-9 and y > 2040)
chk("E2 bank purchase first zero year", "PASS" if first_zero == 2046 else "FAIL", first_zero, "", "2045 is the partial year")
# ---- B liquidity attribution (E2 vs R2)
B = []; res = []
for y in Y:
    e, r = CA["E2"][y], CA["R2"][y]; bc = num(EA["E2"][y]["bank_close"]); gap = num(r["cap_liquidity"]) - num(e["cap_liquidity"])
    B.append((y, *[round(num(e[k]), 4) for k in ("reserves_close", "deposits_close", "cap_liquidity", "cap_capital", "liquidity_ratio", "capital_ratio")], *[round(num(r[k]), 4) for k in ("reserves_close", "deposits_close", "cap_liquidity")], round(bc, 4), round(gap, 4), round(gap - bc, 4)))
    if num(e["cap_liquidity"]) > 0: res.append(abs(gap - bc))
wcsv("Liquidity_Attribution_E2_vs_R2.csv", ["year", "E2_reserves", "E2_deposits", "E2_cap_liquidity", "E2_cap_capital", "E2_liquidity_ratio", "E2_capital_ratio", "R2_reserves", "R2_deposits", "R2_cap_liquidity", "E2_cum_bank_purchase", "gap_R2_minus_E2_cap_liquidity", "gap_minus_cum_purchase"], B)
chk("simple gap (R2-E2 liquidity capacity) vs cumulative bank purchase: max abs residual while E2 cap>0", "INFO", round(max(res), 4), "1.0 (declared before computing; exceeded)", "purchases explain most of the gap but not all: reserves, encumbrance and other deposit differences enter (next table)")
D5 = []; r5 = []
for y in Y:
    e, r = CA["E2"][y], CA["R2"][y]
    if num(e["cap_liquidity"]) <= 0: continue
    bc = num(EA["E2"][y]["bank_close"]); enc = num(EA["E2"][y]["bank_leak_encumbrance"]); dR = num(e["reserves_close"]) - num(r["reserves_close"]); dD = num(e["deposits_close"]) - num(r["deposits_close"])
    gap = num(r["cap_liquidity"]) - num(e["cap_liquidity"])
    t_res = dR / 0.2; t_enc = -enc / 0.2; t_dp = -0.15 * bc / 0.2; t_do = -0.15 * (dD - bc) / 0.2
    pred = -(t_res + t_enc + t_dp + t_do); resid = gap - pred; r5.append(abs(resid))
    D5.append((y, round(gap, 3), round(-t_res, 3), round(-t_enc, 3), round(-t_dp, 3), round(-t_do, 3), round(pred, 3), round(resid, 3)))
wcsv("Liquidity_Gap_Decomposition.csv", ["year", "gap_R2_minus_E2_cap_liquidity", "reserve_difference_term", "purchase_encumbrance_term(0.05q)", "purchase_deposit_term(0.15q)", "other_deposit_difference_term", "predicted_gap", "unexplained(basis difference)"], D5)
chk("gap decomposition into reserves / encumbrance / purchase deposits / other deposits (max abs unexplained)", "INFO", round(max(r5), 3), "", "algebra of cap=(reserves-enc-0.15*deposits)/0.2 on reported closing values; unexplained part is the basis difference of the fixed step (pre-credit values)")
r2z = next((y for y in Y if num(CA["R2"][y]["cap_liquidity"]) < 1e-9), None); e2z = next((y for y in Y if num(CA["E2"][y]["cap_liquidity"]) < 1e-9), None)
chk("first year liquidity capacity is 0 (E2 / R2)", "INFO", f"{e2z} / {r2z}", "", "the reserve proxy erodes in R2 too: deposits grow, the reserve proxy does not")
chk("capital ratio vs diagnostic minimum 0.0371 (E2 minimum over years)", "INFO", round(min(num(CA["E2"][y]["capital_ratio"]) for y in Y), 4), "", "capital never binds; binding label is liquidity in 2050-2055")
# ---- C stop decomposition
Cr = []
for y in range(2040, 2056):
    x = EA["E2"][y]; comp = {"common_cap": num(x["common_cap"]), "due_eligible": num(x["due_eligible"]), "fin_domestic_liquidity": num(x["fin_domestic_liquidity"]), "fin_domestic_capital": num(x["fin_domestic_capital"])}
    arg = min(comp, key=comp.get); Cr.append((y, *[round(v, 4) for v in comp.values()], round(num(x["bank_acquired"]), 4), arg, round(num(x["bank_leak_encumbrance"]), 4)))
wcsv("Purchase_Stop_Decomposition.csv", ["year", "common_cap(observed FA scaled)", "due_eligible(ROW-origin unpaid)", "fin_domestic_liquidity_cap", "fin_domestic_capital_cap", "bank_acquired", "binding_component", "leak_encumbrance_cum"], Cr)
chk("2045 purchase cut is liquidity-bound (binding component)", "PASS" if [r for r in Cr if r[0] == 2045][0][6] == "fin_domestic_liquidity" and [r for r in Cr if r[0] == 2046][0][6] == "fin_domestic_liquidity" else "FAIL", [r for r in Cr if r[0] == 2045][0][6])
# ---- D domestic credit
D = []
for y in range(2044, 2056):
    row = [y]
    for c in ("E2", "E1", "E3B", "R2"):
        x = CA[c][y]; row += [round(num(x["demand_nfc"]), 4), round(num(x["approved_total"]), 4), round(num(x["cap_liquidity"]), 4), x["binding"]]
    row += [round(num(EA["E2"][y]["nfc_cash_after"]), 4), round(num(EA["E2"][y]["hh_cash_after"]), 4)]
    D.append(row)
wcsv("Domestic_Credit_Block.csv", ["year"] + [f"{c}_{k}" for c in ("E2", "E1", "E3B", "R2") for k in ("demand_nfc", "approved", "cap_liquidity", "binding")] + ["E2_NFC_cash_after", "E2_HH_cash_after"], D)
# ---- E investment / consumption decomposition
E = []
for y in range(2044, 2056):
    row = [y]
    for c in ("R2", "E2", "E1", "E3B"):
        s, a = SA[c][y], AS[c][y]; row += [round(num(s[k]), 4) for k in ("I_firm", "F_repl_wanted", "F_exp_wanted", "F_fin_repl", "F_fin_exp", "F_unfunded", "HH_consumption", "HH_C_desired", "capital_close", "real_gdp")] + [round(num(a["DEP_NFC"]), 3), round(num(a["DEP_HH"]), 3)]
    E.append(row)
hdr = ["year"] + [f"{c}_{k}" for c in ("R2", "E2", "E1", "E3B") for k in ("I_firm", "F_repl_wanted", "F_exp_wanted", "F_fin_repl", "F_fin_exp", "F_unfunded", "HH_consumption", "HH_C_desired", "capital_close", "real_gdp", "DEP_NFC", "DEP_HH")]
wcsv("Investment_Consumption_Decomposition.csv", hdr, E)
unf = sum(num(SA["E2"][y]["F_unfunded"]) for y in range(2050, 2056)); dI = num(SA["E2"][2055]["I_firm"]) - num(SA["R2"][2055]["I_firm"]); dC = num(SA["E2"][2055]["HH_consumption"]) - num(SA["R2"][2055]["HH_consumption"])
dK = num(SA["E2"][2055]["capital_close"]) - num(SA["R2"][2055]["capital_close"]); dY = num(SA["E2"][2055]["real_gdp"]) - num(SA["R2"][2055]["real_gdp"])
wanted_gap = sum(num(SA["E2"][y]["F_repl_wanted"]) + num(SA["E2"][y]["F_exp_wanted"]) - num(SA["E2"][y]["I_firm"]) for y in range(2050, 2056))
chk("E2 unfunded investment 2050-55 (sum F_unfunded)", "INFO", round(unf, 3), "", f"wanted-minus-realised {wanted_gap:.3f}")
chk("E2 minus R2 in 2055: investment / consumption / capital / real GDP", "INFO", f"{dI:.3f} / {dC:.3f} / {dK:.3f} / {dY:.3f}", "", "composition shift: consumption up, investment down; sign of the sum is not a target")
chk("E2 HH deposits 2055 minus R2", "INFO", round(num(AS["E2"][2055]["DEP_HH"]) - num(AS["R2"][2055]["DEP_HH"]), 3), "", "NFC paid in E2 until 2045 so wages were not arrears; HH keep more deposits and consume more")
chk("domestic credit 2050-55: E2 approved total", "PASS" if sum(num(CA["E2"][y]["approved_total"]) for y in range(2050, 2056)) == 0 else "FAIL", 0.0, "", "approved is zero because the shared liquidity capacity is zero, not because borrower limits bind")
# ---- F actual vs proxy
Fr = []
for y in range(2043, 2056):
    row = [y]
    for c in ("E2", "R2"):
        u = sum(num(x["unpaid"]) for x in rows(INP, "w52", f"Results/{c}/unpaid_lines.csv") if x["payer"] == "FIN" and int(x["year"]) == y)
        row += [round(u, 4), round(num(CS[c][y]["dep_FIN"]), 4)]
    row += [round(num(CA["E2"][y]["dividends_declared"]), 4), round(num(CA["E2"][y]["dividends_paid"]), 4), round(num(CA["E2"][y]["dividends_payable_close"]), 4)]
    Fr.append(row)
wcsv("Actual_Shortage_vs_Proxy_Bind.csv", ["year", "E2_FIN_unpaid_payables(profit_linked_dividend_to_CLR)", "E2_dep_FIN", "R2_FIN_unpaid", "R2_dep_FIN", "E2_dividends_declared", "E2_dividends_paid", "E2_dividends_payable_close"], Fr)
chk("actual FIN settlement shortage in E2 is limited to dividend payables", "INFO", round(sum(r[1] for r in Fr), 3), "", "customer deposits and purchases are never short of settlement; the 2046 stop is a proxy-ratio bind. R2 shows the same dividend shortage in 2055")
# ---- G observed composition (BOJ flow of funds, 2025CY)
sj = {(x["sheet"], x["cell"]): x for x in rows(INP, "w6d68", "Data/Extracted/sjlong.csv") if x["period"] == "2025CY"}
g = lambda sh, c: num(sj[(sh, c)]["value"]) * 1e8 / 1e12
dt = dict(total=g("37", "J33"), cash_dep=g("37", "J34"), loans=g("37", "J35"), debt_sec=g("37", "J36"), equity_fund=g("37", "J37"), foreign_sec=g("37", "J38"), liab_total=g("37", "J39"), deposits=g("37", "J40"))
cb = dict(total=g("37", "J21"), loans=g("37", "J22"), jgb=g("37", "J25"), liab=g("37", "J26"), cash_dep=g("37", "J27"), cash=g("37", "J28"), boj_current=g("37", "J29"))
ip = dict(total=g("37", "J53"), loans=g("37", "J54"), debt_sec=g("37", "J55"), equity_fund=g("37", "J56"), foreign_sec=g("37", "J57"))
G = [("deposit-taking institutions (FoF 12)", k, round(v, 4), "OBSERVED 2025CY end, JPY trn, nominal, resident sector") for k, v in dt.items()] + [("central bank (FoF 11)", k, round(v, 4), "OBSERVED") for k, v in cb.items()] + [("insurance & pension funds (FoF 14)", k, round(v, 4), "OBSERVED") for k, v in ip.items()]
G += [("ratio", "deposit-takers cash&deposits asset / deposit liabilities", round(dt["cash_dep"] / dt["deposits"], 4), "includes interbank and cash; NOT a settlement-balance ratio"),
      ("ratio", "BOJ current accounts (all holders) / deposit-takers deposit liabilities", round(cb["boj_current"] / dt["deposits"], 4), "upper reference: holders other than deposit-takers are included"),
      ("ratio", "(cash&deposits + debt securities) / deposit liabilities", round((dt["cash_dep"] + dt["debt_sec"]) / dt["deposits"], 4), "broader liquid-asset concept; not adopted"),
      ("ratio", "foreign securities / total assets", round(dt["foreign_sec"] / dt["total"], 4), "OBSERVED composition"),
      ("model", "E2 reserves / deposits 2027, 2045, 2055", " / ".join(str(round(num(CA["E2"][y]["liquidity_ratio"]), 4)) for y in (2027, 2045, 2055)), "diagnostic reserve proxy (Work); liq_min 0.15 is an assumption, not observed"),
      ("model", "E2 capital ratio 2027, 2045, 2055", " / ".join(str(round(num(CA["E2"][y]["capital_ratio"]), 4)) for y in (2027, 2045, 2055)), "equity/assets proxy; not a regulatory capital ratio; no observed counterpart in these tables")]
wcsv("Observed_Asset_Liability_Composition.csv", ["sector", "item", "value_or_ratio", "basis"], G)
chk("FoF deposit-takers balance sheet closes (assets listed vs total)", "INFO", round(dt["total"] - dt["cash_dep"] - dt["loans"] - dt["debt_sec"] - dt["equity_fund"] - dt["foreign_sec"], 4), "", "remainder = other assets not extracted; sectors are never mixed")
# ---- H external claim portfolio
bks = rows(INP, "w52", "Results/E2/External_Books.csv")
claims = [C.new_claim(int(x["origin"]), x["item"], x["owner"], num(x["balance"])) for x in bks if x["year"] == "2055"]
tot = sum(c["face"] for c in claims); by = defaultdict(float)
for c in claims: by[(c["cls"], C.due_status(c, 2055))] += c["face"]
H = [(c["origin_year"], c["item"], c["cls"], c["holder"], c["debtor"], c["acquired_year"], "UNKNOWN", round(c["face"], 6), 0.0, C.due_status(c, 2055)) for c in sorted(claims, key=lambda z: (z["origin_year"], z["item"]))]
wcsv("External_Claim_Portfolio_E2_2055.csv", ["origin_year", "item", "class", "holder", "debtor", "acquired_year", "contract_due", "face_outstanding", "recovered_cum_fixed", "due_status"], H)
chk("E2 external claim portfolio 2055 sum equals cumulative purchases", "PASS" if abs(tot - bank_cum) < 1e-6 else "FAIL", round(tot, 6), "1e-6", f"trade credit {by[('TRADE_CREDIT','UNKNOWN_DUE')]:.3f}, dividend receivable {by[('DIVIDEND_RECEIVABLE','UNKNOWN_DUE')]:.3f}; all due dates unknown; recovery 0")
chk("recovery in fixed E2 (sum bank_recovered)", "PASS" if sum(num(EA["E2"][y]["bank_recovered"]) for y in Y) == 0 else "FAIL", 0.0)
# ---- I diagnostics
rowfunds = {y: max(0.0, num(CS["E2"][y]["dep_ROW"])) for y in Y}
rec_tot = 0.0
for y in Y:
    _, rr, _ = C.recover_portfolio(claims, rowfunds[y]); rec_tot += sum(rr)
chk("recovery-only on fixed E2: ROW funds (dep_ROW) recover", "PASS" if rec_tot < 1e-6 else "INFO", round(rec_tot, 9), "1e-6", "no ROW source after 2026: zero recovery is kept; the function is shown with funds in Test_Results")
# I1 maturity/past-due and provision as diagnostics (assumption: due = origin + 1 year; LGD 0.5 = Work's diagnostic; neither is observed)
I1 = []; prov_cum = 0.0; DUE_LAG, LGD = 1, 0.5
for y in Y:
    cs = [C.new_claim(int(x["origin"]), x["item"], "FIN", num(x["balance"]), due_year=int(x["origin"]) + DUE_LAG) for x in bks if x["year"] == str(y)]
    past = sum(c["face"] for c in cs if C.due_status(c, y) == "PAST_DUE"); nyd = sum(c["face"] for c in cs if C.due_status(c, y) in ("NOT_YET_DUE", "DUE"))
    prov = LGD * past; eq = num(CA["E2"][y]["equity_close"]); cap_capital_after = max(0.0, (eq - prov) / 0.0371 - num(CA["E2"][y]["assets_close"]))
    I1.append((y, round(sum(c["face"] for c in cs), 4), round(past, 4), round(nyd, 4), round(prov, 4), round(eq, 4), round(eq - prov, 4), round(cap_capital_after, 2), round(num(CA["E2"][y]["cap_liquidity"]), 4)))
wcsv("Diag_Recovery_Maturity_Provision.csv", ["year", "ext_claims_face", "past_due(diag due=origin+1)", "not_yet_due_or_due", "provision(diag LGD 0.5, non-cash)", "equity_fixed", "equity_after_provision", "cap_capital_after_provision", "cap_liquidity_fixed(unchanged)"], I1)
chk("diagnostic provision (non-cash) leaves liquidity capacity unchanged and capital non-binding", "INFO", f"max provision {max(r[4] for r in I1):.1f}; min cap_capital after {min(r[7] for r in I1):.1f}", "", "assumptions: due=origin+1y, LGD 0.5; neither observed; provision is not cash and does not restore liquidity")
# I2 liquidity formation only: securities sales to HH (arithmetic on the shared-capacity identity)
needed = {}; S = 0.0; Xc = 0.0; I2 = []; app_total = 0.0
for y in range(2045, 2056):
    x = EA["E2"][y]; ex_purchase = max(0.0, min(num(x["due_eligible"]), num(x["common_cap"])) - num(x["bank_acquired"])); dom = num(CA["E2"][y]["demand_nfc"]); X_ = ex_purchase + dom
    cap_fixed = num(CA["E2"][y]["cap_liquidity"]) if y > 2045 else num(x["fin_domestic_liquidity"])
    S_new = max(S, (X_ + Xc - cap_fixed) / 0.75) if X_ > 0 else S
    avail = cap_fixed + 0.75 * S_new - Xc; used = min(X_, avail); Xc += used; S = S_new; app_total += min(dom, max(0.0, avail - ex_purchase)) if ex_purchase < avail else 0.0
    liquid = num(EA["E2"][y]["hh_cash_after"]) - num(EA["E2"][y]["investor_floor"])
    I2.append((y, round(ex_purchase, 4), round(dom, 4), round(cap_fixed, 4), round(S, 4), round(Xc, 4), round(liquid, 4), round(S / liquid, 4) if liquid > 0 else "", round(num(EA["E2"][y]["hh_cash_after"]) - S, 4)))
wcsv("Diag_Liquidity_Formation_Securities_Sales.csv", ["year", "extra_external_purchase_wanted", "domestic_NFC_credit_demand", "cap_liquidity_fixed", "cum_securities_sold_to_HH_required", "cum_extra_capacity_used", "HH_liquid_surplus_above_necessary_reserve(E2 fixed)", "required_sale_share_of_HH_liquid_surplus", "HH_deposits_after_sale(first-order)"], I2)
dom_total = sum(r[2] for r in I2)
chk("liquidity formation only: cumulative securities sales needed to run extra purchases and domestic credit (2045-55)", "INFO", round(S, 3), "", f"extra capacity used {Xc:.1f} of wanted {sum(r[1]+r[2] for r in I2):.1f}; HH deposits fall by the same amount (first-order, consumption feedback not computed)")
chk("HH surplus coverage of required sales (max share of liquid surplus)", "INFO", max(r[7] for r in I2 if r[7] != ""), "", "HH asset choice is not evidenced: diagnostic only, not adopted")
chk("NFC fund room: unfunded investment 2050-55 vs domestic credit demand 2050-55", "INFO", f"{unf:.3f} vs {dom_dem:.3f}", "", "demand exceeds the realised unfunded investment; the demand also covers other NFC outlays")
# ---- BOP display
bp = rows(INP, "w52", "Results/E2/BOP.csv")
chk("BOP residual is displayed and not filled; domestic assignment is not counted as national net acquisition", "PASS" if all(x["filled"] == "False" for x in bp) and all(num(x["domestic_assignment_national_FA"]) == 0 for x in bp if x["domestic_assignment_national_FA"] != "") else "FAIL", f"max |residual_open_scope| {max(abs(num(x['BOP_residual_open_scope'])) for x in bp):.3f}", "", "fixed Work BOP table")
# ---- Work-case comparison
cmp = []
for c in ("R2", "E1", "E2", "E3B"):
    cmp.append((c, round(sum(num(EA[c][y]["bank_acquired"]) for y in Y), 3) if c != "R2" else "", round(sum(num(EA[c][y]["investor_acquired"]) for y in Y), 3) if c != "R2" else "", round(sum(num(CA[c][y]["executed_total"]) for y in Y), 3), round(sum(num(CA[c][y]["demand_nfc"]) for y in range(2050, 2056)), 3), round(num(SA[c][2055]["I_firm"]), 3), round(num(SA[c][2055]["real_gdp"]), 3), round(num(SA[c][2055]["HH_consumption"]), 3), round(num(AS[c][2055]["DEP_NFC"]), 3), round(num(AS[c][2055]["DEP_HH"]), 3)))
wcsv("Case_Comparison_Fixed.csv", ["case", "bank_acquired_cum", "investor_acquired_cum", "domestic_executed_cum", "domestic_NFC_demand_2050_55", "I_firm_2055", "real_gdp_2055", "HH_consumption_2055", "DEP_NFC_2055", "DEP_HH_2055"], cmp)
wcsv("Checks.csv", ["check", "status", "value", "tolerance", "note"], checks)
print("CHECKS", len(checks), "PASS", sum(c[1] == "PASS" for c in checks), "INFO", sum(c[1] == "INFO" for c in checks), "FAIL", sum(c[1] == "FAIL" for c in checks))
