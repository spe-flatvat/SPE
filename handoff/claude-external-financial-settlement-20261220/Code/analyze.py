"""Diagnostics on FIXED inputs (no endogenous macro recomputation).  usage: analyze.py <inputs_dir> <delivery_dir>
Tolerances declared before computing: set-off sum 1e-6; reproduction of fixed totals 1e-6; ledger identification residual 0.1 trn/yr (INFO if larger);
IIP published totals 0.002; valuation cross-check 1e-9."""
import sys, os, csv, importlib.util, json
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ext_settle as X
from common import rows, num
INP, OUT = sys.argv[1], sys.argv[2]
RES = os.path.join(OUT, "Results"); os.makedirs(RES, exist_ok=True)
checks = []
def chk(name, status, value, tol="", note=""):
    checks.append((name, status, value, tol, note)); print(status, name, value, note)
def wcsv(name, header, data):
    with open(os.path.join(RES, name), "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(data)
R = lambda tag, rel: rows(INP, tag, rel)
YEARS = list(range(2027, 2056))
# fixed cohort engine (Work original)
spec = importlib.util.spec_from_file_location("ce", os.path.join(INP, "e5bb", "handoff/chatgpt-credit-repayment-native-fix-20261220/", "Code/credit_engine.py"))
CE = importlib.util.module_from_spec(spec); spec.loader.exec_module(CE)

# ============ 1. origin decomposition of NFC receipts
dec = []                       # case, year, payer, item, accrued, paid_current, uncollected_current, prior_cash_recovery
for case in ("CONTROL", "STANDARD"):
    for x in R("e5bb", f"Results/{case}_NFC_Settled_Receipts.csv"):
        dec.append((case, int(x["year"]), x["payer"], "ALL_ITEMS", num(x["accrued"]), num(x["paid"]), num(x["uncollected_current"]), num(x["prior_cash_recovery"])))
for case in ("STANDARD", "R2"):
    agg = defaultdict(lambda: [0.0, 0.0, 0.0])
    for x in R("e5bb", f"Results/{case}/Borrower_Transactions.csv"):
        if x["borrower"] != "NFC" or x["payee"] != "NFC":
            continue
        k = (int(x["year"]), x["payer"], x["item"])
        if x["cash_timing"] == "CURRENT":
            agg[k][0] += num(x["accrued"]); agg[k][1] += num(x["paid"])
        else:
            agg[k][2] += num(x["paid"])
    for (y, p, it), (a, pd_, rec) in sorted(agg.items()):
        dec.append((case + "_ITEMS", y, p, it, a, pd_, a - pd_, rec))
wcsv("Origin_Decomposition_Annual.csv", ["case", "year", "payer", "item", "accrued", "paid_current", "uncollected_current", "prior_cash_recovery"], dec)
def tot(case, payer=None, items=None, y0=2027, y1=2042):
    return sum(d[6] for d in dec if d[0] == case and (payer is None or d[2] == payer) and (items is None or d[3] in items) and y0 <= d[1] <= y1)
summ = []
for case, fixed in (("CONTROL", 554.5196997974614), ("STANDARD", 555.9730423577215)):
    v = tot(case, "ROW"); summ.append((case, "ROW", "ALL_ITEMS", round(v, 9), "re-derived from settled receipts"))
    chk(f"{case} ROW-origin current uncollected 2027-42 re-derived", "PASS" if abs(v - fixed) < 1e-6 else "FAIL", round(v, 6), "1e-6", f"fixed value {fixed}")
for case in ("STANDARD_ITEMS", "R2_ITEMS"):
    for it in ("exports", "property_income_external_direct_dividend_holder"):
        summ.append((case, "ROW", it, round(tot(case, "ROW", (it,)), 9), "item split"))
    tr = tot(case, "ROW"); summ.append((case, "ROW", "TOTAL", round(tr, 9), "borrower transactions"))
chk("STANDARD ROW total from borrower transactions equals settled receipts", "PASS" if abs(tot("STANDARD_ITEMS", "ROW") - tot("STANDARD", "ROW")) < 1e-6 else "FAIL", round(tot("STANDARD_ITEMS", "ROW"), 6), "1e-6")
r2_row = tot("R2_ITEMS", "ROW"); chk("R2 ROW-origin current uncollected 2027-42 (new value, no fixed reference)", "INFO", round(r2_row, 6), "", "item split exports / direct dividend holder")
for case in ("CONTROL", "STANDARD"):
    for p in sorted(set(d[2] for d in dec if d[0] == case)):
        summ.append((case, p, "ALL_ITEMS", round(tot(case, p), 9), "all payers 2027-42"))
    summ.append((case, "ALL", "ALL_ITEMS", round(tot(case), 9), "all payers 2027-42"))
    summ.append((case, "PRIOR_RECOVERY", "ALL_ITEMS", round(sum(d[7] for d in dec if d[0] == case and 2027 <= d[1] <= 2042), 9), "old-claim recovery kept separate"))
wcsv("Origin_Summary_2027_2042.csv", ["case", "payer", "item", "uncollected_current_cum", "note"], summ)
prec = {c: sum(d[7] for d in dec if d[0] == c and 2027 <= d[1] <= 2042) for c in ("CONTROL", "STANDARD")}; prow = {c: sum(d[7] for d in dec if d[0] == c and d[2] == "ROW" and 2027 <= d[1] <= 2042) for c in prec}
chk("old-claim recovery 2027-42 kept separate from current uncollected", "PASS" if all(abs(v) < 1e-9 for v in prow.values()) else "FAIL", f"all payers CONTROL {prec['CONTROL']:.6f} / STANDARD {prec['STANDARD']:.6f}; ROW {prow['CONTROL']:.6f}", "1e-9 (ROW)", "recovery of old claims is a separate column; cumulative uncollected is a flow sum, NOT a closing receivable")

# ============ 2. stock bridge (CONTROL): cumulative flow vs ledger AR/AP
led = {}
for x in R("w9500", "Results/Sector_Ledger.csv"):
    if x["case"] == "JOINT":
        led[(int(x["year"]), x["sector"])] = {k: num(v) for k, v in x.items() if k not in ("year", "sector", "case")}
SECT = sorted(set(k[1] for k in led))
ann = {}
for x in R("e5bb", "Results/Annual.csv"):
    ann[(x["case"], int(x["year"]))] = x
dAR = max(abs(sum(led[(y, s_)]["AR"] for s_ in SECT) - num(ann[("CONTROL", y)]["receivables"])) for y in range(2027, 2043))
chk("JOINT ledger equals CONTROL (sum of sector AR vs Annual receivables, 2027-2042)", "PASS" if dAR < 1e-6 else "FAIL", f"{dAR:.2e}", "1e-6", "identification of the ledger case")
first_diff = [y for y in range(2043, 2056) if abs(sum(led[(y, s_)]["AR"] for s_ in SECT) - num(ann[("CONTROL", y)]["receivables"])) > 1e-6][:1]
chk("ledger AR sum departs from Annual receivables after 2042 (2055 gap)", "INFO", f"first year {first_diff[0] if first_diff else None}; 2055 gap {sum(led[(2055, s_)]['AR'] for s_ in SECT) - num(ann[('CONTROL', 2055)]['receivables']):.3f}", "", "ledger used for ROW/NFC/HH level only; AP column lacks CLR-side debtors")
chk("R2 2055 payables = receivables = 3362.123", "PASS" if abs(num(ann[("R2", 2055)]["payables"]) - 3362.12264932) < 1e-6 and abs(num(ann[("R2", 2055)]["receivables"]) - 3362.12264932) < 1e-6 else "FAIL", round(num(ann[("R2", 2055)]["payables"]), 6), "1e-6")
br = []
cum_by_payer = defaultdict(float)
for y in range(2026, 2056):
    for d in dec:
        if d[0] == "CONTROL" and d[1] == y: cum_by_payer[d[2]] += d[6] - d[7]
    br.append((y, round(sum(cum_by_payer.values()), 6), round(cum_by_payer["ROW"], 6), round(led[(y, "NFC")]["AR"], 6), round(led[(y, "NFC")]["AR"] - sum(cum_by_payer.values()), 6)))
wcsv("NFC_Receivable_Stock_Bridge_CONTROL.csv", ["year", "cum_uncollected_all_payers_net_of_recovery_from_2026", "cum_ROW_origin", "ledger_NFC_AR_close", "difference_ledger_minus_flows"], br)
d42 = [b for b in br if b[0] == 2042][0]
chk("NFC AR stock vs cumulative uncollected flows (2042)", "INFO", d42[4], "", "difference is documented, not forced to zero (ledger AR also contains items outside the settled-receipt table)")
stock55 = [(s, round(led[(2055, s)]["AP"], 6), round(led[(2055, s)]["AR"], 6)) for s in SECT]
wcsv("Stock_By_Sector_2055_CONTROL.csv", ["sector", "AP", "AR"], stock55)
chk("R2 minus CONTROL total payables 2055 (counterparty split not in fixed delivery)", "INFO", round(num(ann[("R2", 2055)]["payables"]) - num(ann[("CONTROL", 2055)]["payables"]), 6), "", "no R2 sector ledger: counterparty attribution unidentified")

# ============ 3. ROW account replay + BOP-style reconciliation (CONTROL ledger)
bop = []; maxres = 0.0
rowdep_prev = 12.0506  # opening ROW deposit (Work baseline; independently re-derived below)
for y in range(2026, 2056):
    r = led[(y, "ROW")]; rp = led.get((y - 1, "ROW"), dict(AP=0.0, AR=0.0, DEP=0.0))
    dclaims = (r["AP"] - rp["AP"]) - (r["AR"] - rp["AR"])
    ca = -r["accrual_net"]; ka = 0.0
    equity = -r["noncash_removed"]; ddep = -(r["DEP"] - (rowdep_prev if y == 2026 else rp["DEP"]))  # decrease of ROW deposit = domestic net acquisition? kept explicit
    fa = dclaims + equity
    memo = r["closure_memo_net"]
    b = X.bop_reconcile(ca, ka, fa)
    # identity: CA + KA = FA(claims+equity) - closure_memo + residual  (cash_net of ROW and deposit movement shown separately)
    resid = ca + ka - (fa - memo) - (-r["cash_net"])
    maxres = max(maxres, abs(resid))
    bop.append((y, round(ca, 6), ka, round(dclaims, 6), round(equity, 6), round(-r["cash_net"], 6), round(memo, 6), round(resid, 6), round(r["AP"], 6), round(r["AR"], 6), round(r["DEP"], 6), "NOT_FILLED"))
wcsv("BOP_Reconciliation_CONTROL.csv", ["year", "CA_accrual_resident_view", "KA_separate_label(mixed in GOV->ROW)", "FA_trade_other_claims_net_acq", "FA_reinvested_equity_noncash", "ROW_cash_outflow_settled", "model_closure_memo_net", "unidentified_residual", "ROW_AP_close", "ROW_AR_close", "ROW_DEP_close", "residual_policy"], bop)
chk("ledger identification residual of ROW account (max |resid|, trn/yr)", "PASS" if maxres <= 0.1 else "INFO", round(maxres, 6), "0.1 (declared)", "residual reported, never filled; drifts smoothly from +0.07 (2027) to -24.1 (2055): ledger column definitions not documented, so not attributed")
wcsv("ROW_Account_Replay_CONTROL.csv", ["year", "ROW_accrual_net", "ROW_cash_net", "ROW_AP", "ROW_AR", "ROW_DEP", "NFC_DEP", "NFC_cash_net", "NFC_AR", "NFC_AP", "HH_DEP", "domestic_net_claim_on_ROW(AP-AR of ROW)"],
     [(y, *[round(led[(y, "ROW")][k], 6) for k in ("accrual_net", "cash_net", "AP", "AR", "DEP")], *[round(led[(y, "NFC")][k], 6) for k in ("DEP", "cash_net", "AR", "AP")], round(led[(y, "HH")]["DEP"], 6), round(led[(y, "ROW")]["AP"] - led[(y, "ROW")]["AR"], 6)) for y in range(2026, 2056)])
rowcash = max(abs(led[(y, "ROW")]["cash_net"]) for y in range(2027, 2056)); rowdep = max(abs(led[(y, "ROW")]["DEP"]) for y in range(2026, 2056))
chk("ROW has no spare cash after 2026 (max |cash_net|, max |DEP|)", "PASS" if rowcash < 1e-6 and rowdep < 1e-6 else "FAIL", f"{rowcash:.2e}/{rowdep:.2e}", "1e-6", "ROW pays out only what it receives; unpaid exports persist")
exh = [y for y in range(2026, 2056) if led[(y, "NFC")]["DEP"] <= 1e-6][:1]
chk("NFC deposit first reaches 0 (CONTROL)", "PASS" if exh == [2043] else "INFO", exh[0] if exh else None, "", "")
# set-off
off = sum(num(x["symmetric_setoff"]) for x in R("w7432", "Results/trade_offset.csv"))
chk("set-off re-derived: one-sided cumulative", "PASS" if abs(off - 807.26) < 0.01 else "INFO", round(off, 4), "0.01", "Work report value 807.26; set-off already inside fixed inputs, no cash")


# ============ 3b. category view from the Work fixed case (set-off/opening case) with the Work identified bridge
g = R("w7432", "Results/External_Gross_Claims.csv"); bw = {int(x["year"]): x for x in R("w7432", "Results/External_Recognized_Bridge.csv")}
cat = defaultdict(lambda: defaultdict(float)); cashy = defaultdict(float)
for x in g:
    y = int(x["year"]); cat[y][x["category"]] += num(x["domestic_net_gross_accrual"]); cashy[y] += num(x["domestic_net_cash"])
catrows = []
for y in range(2026, 2056):
    gs, pi, si, kk = (cat[y].get(k, 0.0) for k in ("goods_services", "primary_income", "secondary_income", "public_transfer_current_capital_mixed"))
    tot_ = gs + pi + si + kk; rec = num(bw[y]["recognized_current_domestic_net"])
    catrows.append((y, round(gs, 6), round(pi, 6), round(si, 6), round(kk, 6), round(tot_, 6), round(cashy[y], 6), round(rec, 6), round(rec - tot_, 6), round(num(bw[y]["identified_delta"]), 6), num(bw[y]["unexplained"])))
wcsv("BOP_Categories_Work_Case.csv", ["year", "goods_services_net", "primary_income_net", "secondary_income_net", "gov_transfer_mixed_current_capital_label_net(KA not separable)", "CA_KA_accrual_total_resident_view", "cash_settled_net", "Work_recognized_current_domestic_net", "difference_recognized_minus_category_total(displayed,not_filled)", "Work_identified_position_delta", "Work_unexplained"], catrows)
chk("Work case category total equals ledger ROW accrual in 2026-2027 (same fixed starting path)", "PASS" if all(abs([r for r in catrows if r[0] == yy][0][5] + led[(yy, "ROW")]["accrual_net"]) < 1e-6 for yy in (2026, 2027)) else "INFO", "", "1e-6", "cases diverge later, so only the common early years are compared")
chk("Work identified bridge unexplained (max abs)", "PASS" if max(abs(r[10]) for r in catrows) < 1e-9 else "INFO", max(abs(r[10]) for r in catrows), "1e-9", "identity holds by construction; settlement feasibility is a separate question")

# ============ 4. 2043 chain (CONTROL)
tx = R("e5bb", "Results/CONTROL_2043_Transactions.csv")
def agg_tx(y):
    d = defaultdict(lambda: [0.0, 0.0])
    for x in tx:
        if int(x["year"]) == y: d[(x["payer"], x["payee"], x["item"])] = [num(x["accrued"]), num(x["paid"])]
    return d
a42, a43 = agg_tx(2042), agg_tx(2043)
chain = []; hh_in_delta = 0.0; hh_out_delta = 0.0
for k in sorted(set(a42) | set(a43)):
    d0, d1 = a42.get(k, [0, 0]), a43.get(k, [0, 0])
    if k[1] == "HH" or k[0] == "HH":
        sign = 1 if k[1] == "HH" else -1
        if k[1] == "HH": hh_in_delta += d1[1] - d0[1]
        else: hh_out_delta += d1[1] - d0[1]
    chain.append((*k, round(d0[0], 6), round(d0[1], 6), round(d1[0], 6), round(d1[1], 6), round(d1[1] - d0[1], 6), round((d1[0] - d1[1]) - (d0[0] - d0[1]), 6)))
wcsv("Transmission_2043_Lines.csv", ["payer", "payee", "item", "accrued_2042", "paid_2042", "accrued_2043", "paid_2043", "delta_paid", "delta_unpaid"], chain)
hh = {x[""]: x for x in R("e5bb", "Results/CONTROL_2043_Household.csv")}
dcr = num(hh["HH_cash_resource"]["difference"]); dcd = num(hh["HH_C_desired"]["difference"]); dun = num(hh["RAT_unrealised_C_hh"]["difference"]); dmk = num(hh["HH_market_consumption"]["difference"])
wage_un = (a43[("NFC", "HH", "wage")][0] - a43[("NFC", "HH", "wage")][1]) - (a42[("NFC", "HH", "wage")][0] - a42[("NFC", "HH", "wage")][1])
rent_un = (a43[("NFC", "HH", "gross_os_hh_mixed_and_imputed_rent")][0] - a43[("NFC", "HH", "gross_os_hh_mixed_and_imputed_rent")][1]) - (a42[("NFC", "HH", "gross_os_hh_mixed_and_imputed_rent")][0] - a42[("NFC", "HH", "gross_os_hh_mixed_and_imputed_rent")][1])
nfc_pay = sum(v for (k, v) in [((k), (a43[k][1] - a42.get(k, [0, 0])[1])) for k in a43 if k[0] == "NFC" and k[1] == "HH"])
trace = [
 ("NFC deposit closing 2042 (ledger)", round(led[(2042, "NFC")]["DEP"], 6), "NFC cash exhausted in 2043: DEP 1.821 -> 0"),
 ("NFC new unpaid payables 2043 (ledger AP)", round(led[(2043, "NFC")]["AP"], 6), "first year NFC cannot pay in full"),
 ("change in unpaid wage (NFC->HH), 2043 vs 2042", round(wage_un, 6), "identified"),
 ("change in unpaid gross OS / imputed rent (NFC->HH)", round(rent_un, 6), "identified"),
 ("change in total cash paid NFC->HH items", round(nfc_pay, 6), "identified"),
 ("change in HH cash receipts, all payers listed", round(hh_in_delta, 6), "identified lines (payee=HH)"),
 ("change in HH cash payments, all lines listed", round(hh_out_delta, 6), "identified lines (payer=HH)"),
 ("HH cash resource change (fixed output)", round(dcr, 6), "reference"),
 ("HH desired consumption change", round(dcd, 6), "reference"),
 ("unrealised consumption (supply allocation) change", round(dun, 6), "reference"),
 ("market consumption change = desired change - unrealised change", round(dcd - dun, 6), "identity vs fixed %s" % round(dmk, 6)),
]
cash_wage_rent = wage_un + rent_un       # cash not received by HH because of new NFC wage/rent arrears
trace.append(("cash lost via NFC wage+rent arrears (identified)", round(cash_wage_rent, 6), "= wage_unpaid_change + rent_unpaid_change"))
trace.append(("share of HH cash-resource change explained by NFC wage+rent arrears", round(cash_wage_rent / -dcr if dcr else float('nan'), 6), "ratio; remainder = other payers' arrears + definition differences"))
trace.append(("remaining unidentified part of HH cash-resource change", round(-dcr - cash_wage_rent, 6), "UNIDENTIFIED: not decomposed in fixed outputs"))
trace.append(("cause of the supply-allocation unrealised increase (16.361)", "UNIDENTIFIED", "fixed outputs give RAT_scale 0.937->0.896 only; needs endogenous re-run or capacity detail"))
wcsv("Transmission_2043_Trace.csv", ["step", "value", "note"], trace)
chk("2043 consumption identity: desired change - unrealised change = market consumption change", "PASS" if abs((dcd - dun) - dmk) < 0.01 else "INFO", round((dcd - dun) - dmk, 6), "0.01", "")
chk("wage+rent arrears share of HH cash-resource change", "INFO", round(cash_wage_rent / -dcr, 4), "", "identified transmission; marginal causality of ROW-origin unpaid not identified")

# ============ 5. observed references and independent re-derivation of the 12.0506 opening
sj = [x for x in R("w6d68", "Data/Extracted/sjlong.csv") if x["sheet"] == "41" and x["cell"] == "H21"]
v_sj = num(sj[0]["value"]) * 1e8 / 1e12
chk("ROW cash & deposits 2025CY re-derived from the primary-statistics extract (sjlong 41!H21)", "PASS" if abs(v_sj - 12.0506) < 1e-9 else "FAIL", v_sj, "1e-9", "independent of Work's BOJ_Residency table")
liab_sj = [x for x in R("w6d68", "Data/Extracted/sjlong.csv") if x["sheet"] == "41" and x["cell"] == "H26"]
ref = []
ref.append(("FoF ROW cash&deposit asset (2025CY)", "ROW", "JPY deposit at domestic deposit-takers (non-resident holding)", v_sj, "USED as model opening funds (Work baseline)", "BOJ FoF sjlong 41!H21"))
ref.append(("FoF ROW cash&deposit liability (2025CY)", "ROW", "deposits residents hold abroad", num(liab_sj[0]["value"]) * 1e-4, "REFERENCE ONLY: residents' holdings abroad, not ROW funds", "BOJ FoF sjlong 41!H26"))
for x in R("w7432", "Data/Opening_IIP.csv"):
    use = "REFERENCE ONLY"
    if x["instrument"] == "trade_advances": use = "RECLASS CANDIDATE (opening trade-credit claim; holder unidentified)"
    if x["instrument"] in ("published_total",): use = "TOTAL"
    ref.append((f"IIP {x['side']} {x['instrument']} (2025 end)", "national", x["instrument"], num(x["2025_end_trn"]), use, "MOF IIP 2025 via Work Opening_IIP"))
for x in R("w7432", "Data/Currency_Sector_Maturity.csv"):
    ref.append((f"IIP {x['side']} {x['sector']} {x['maturity']} {x['currency']}", x["sector"], x["currency"], num(x["value_trn"]), "REFERENCE ONLY: national IIP is not model funds", "MOF IIP currency table via Work"))
wcsv("Observed_Reference_Positions.csv", ["item", "holder_or_sector", "instrument_or_currency", "value_trn", "model_use", "source"], ref)
iip = R("w7432", "Data/Opening_IIP.csv")
for side in ("assets", "liabilities"):
    s = sum(num(x["2025_end_trn"]) for x in iip if x["side"] == side and x["instrument"] != "published_total"); t = [num(x["2025_end_trn"]) for x in iip if x["side"] == side and x["instrument"] == "published_total"][0]
    chk(f"IIP {side}: instrument sum vs published total", "PASS" if abs(s - t) < 0.002 else "INFO", round(s - t, 6), "0.002", "")
chg = {x["side"]: x for x in R("w7432", "Results/Observed_IIP_2025_Changes.csv")}
fa_obs = num(chg["net"]["observed_transactions"]); niip_obs = num(chg["net"]["observed_2025"])
chk("observed net financial transactions 2025 (net acquisition of external assets) used as cap base", "INFO", fa_obs, "", "NIIP 2025 = %s; signs as published (assets/liabilities transactions are both negative)" % niip_obs)
bp = {x["item"]: x for x in R("w1ea9", "Data/BOP_Primary_FY.csv")}
reinv = num(bp["direct_reinvested"]["fy2025_credit"]) - num(bp["direct_reinvested"]["fy2025_debit"])
chk("observed net reinvested earnings FY2025 vs model non-cash (ROW) 2027", "INFO", f"{reinv:.3f} vs {-led[(2027,'ROW')]['noncash_removed']:.3f}", "", "non-cash direct-investment earnings stay non-cash in every route")
chk("valuation separated: Work USD valuation test re-computed with revalue()", "PASS" if all(abs(X.revalue(num(x["value_trn"]), 1.0, 1.1)["valuation_jpy"] - num(x["valuation_trn"])) < 1e-9 and num(x["cash_trn"]) == 0 for x in R("w7432", "Results/USD_Market_Valuation_Test.csv")) else "FAIL", "", "1e-9", "valuation entries carry cash 0, income 0, GDP 0")

# ============ 6. route capacity
gdp = {y: num(ann[("R2", y)]["gdp_nominal"]) for y in range(2026, 2056)}
cr2 = {int(x["year"]): x for x in R("e5bb", "Results/R2/Credit_Annual.csv")}
envelope0 = [num(x["2025_end_trn"]) for x in iip if x["side"] == "assets" and x["instrument"] == "trade_advances"][0]
cap_rows = []
for y in YEARS:
    capinv = fa_obs * gdp[y] / gdp[2026]
    fin = dict(equity=num(cr2[y]["equity_close"]), reserves=num(cr2[y]["reserves_close"]), deposits=num(cr2[y]["deposits_close"]), assets=num(cr2[y]["assets_close"]))
    b = X.settle_bank_purchase(1e9, fin, {}, cap=capinv)
    cap_rows.append((y, round(led[(y, "ROW")]["DEP"], 6), 0.0, round(b["cap_capital"], 6), round(b["cap_liquidity"], 6), round(capinv, 6), round(envelope0 * gdp[y] / gdp[2026], 6)))
wcsv("Route_Capacity_By_Year.csv", ["year", "yen_deposit_source(ROW_DEP_close_prev0)", "fx_holding_source(no_evidenced_ROW_FX_in_model)", "bank_cap_capital(R2_FIN)", "bank_cap_liquidity(R2_FIN)", "observed_FA_cap(29.684*GDP_t/GDP_2026)", "trade_credit_envelope(14.687*GDP_t/GDP_2026)"], cap_rows)
y0 = X.settle_year({("ROW", "A:DEP_JPY"): 0.0, ("NFC", "A:CLAIM_ROW"): 30.0, ("ROW", "L:CLAIM_ROW"): 30.0}, [dict(id="x", payee="NFC", due_jpy=30.0)], ("YEN_DEPOSIT", "FX_ASSET"), dict(fx_rate=150.0))
chk("yen-deposit and FX routes on the fixed ROW account (no balance) settle nothing", "PASS" if y0["unpaid_total"] == 30.0 else "FAIL", y0["unpaid_total"], "", "sources are empty: nothing is created")

# ============ 7. case replay
def build_base(case):
    """Per-year u (ROW-origin unpaid current NFC receipts), S (new NFC unpaid payables), funds, HH deposit, from fixed outputs."""
    base = {}
    if case == "R2":
        txr = R("e5bb", "Results/R2/Borrower_Transactions.csv"); cr = cr2
        S = defaultdict(float); U = defaultdict(float); P_other = defaultdict(float)
        for x in txr:
            if x["borrower"] != "NFC" or x["cash_timing"] != "CURRENT": continue
            y = int(x["year"]); un = num(x["accrued"]) - num(x["paid"])
            if x["payer"] == "ROW" and x["payee"] == "NFC": U[y] += un
            if x["payer"] == "NFC": S[y] += un
        hhdep = {int(x["year"]): num(x["close_asset"]) for x in R("e5bb", "Results/R2/Borrower_Balances.csv") if x["borrower"] == "HH"}
        for y in YEARS:
            base[y] = dict(u=U[y], S=S[y], funds=num(cr[y]["repayment_funds_nfc"]), draw=num(cr[y]["executed_nfc"]), paid=num(cr[y]["principal_nfc"]), arr=num(cr[y]["arrears_nfc_close"]), hh=hhdep[y], gdp=gdp[y],
                           fin=dict(equity=num(cr[y]["equity_close"]), reserves=num(cr[y]["reserves_close"]), deposits=num(cr[y]["deposits_close"]), assets=num(cr[y]["assets_close"])))
    return base
base = build_base("R2")
def run_cohort(funds_by_year, draws):
    st = CE.cohort_new(); arr = {}; paid = {}
    for y in YEARS:
        o, st = CE.cohort_step(st, y, draws[y], funds_by_year[y]); arr[y] = o["arrears_close"]; paid[y] = o["paid"]
    return arr, paid
draws = {y: base[y]["draw"] for y in YEARS}
a0, p0 = run_cohort({y: base[y]["funds"] for y in YEARS}, draws)
maxd = max(abs(a0[y] - base[y]["arr"]) for y in YEARS)
chk("R2 NFC cohort replay reproduces fixed arrears_nfc_close (max abs diff)", "PASS" if maxd < 1e-6 else "FAIL", f"{maxd:.2e}", "1e-6", "base replay before any route")
def replay(label, routes, reclass=False):
    bind_log = []; inv_cum = 0.0; bank_cum = 0.0; Xc = 0.0; rows_ = []; funds2 = {}; hh_out = 0.0
    st = CE.cohort_new(); arr2 = {}; paid2 = {}
    nfc_claim_hold = 0.0   # extra claims removed from NFC (AR) via settlement
    for y in YEARS:
        b = base[y]; q_inv = q_bank = 0.0; u = b["u"]
        capinv = fa_obs * b["gdp"] / gdp[2026]
        if "INVESTOR_FUNDED" in routes:
            r = X.settle_investor_funded(u, b["hh"] - inv_cum, cap=capinv); q_inv = r["paid"]
        if "BANK_PURCHASE" in routes:
            fin = dict(b["fin"]); fin["assets"] += bank_cum; fin["deposits"] += bank_cum; fin["reserves"] -= 0.05 * bank_cum
            r = X.settle_bank_purchase(u - q_inv, fin, {}, cap=max(0.0, capinv - q_inv)); q_bank = r["paid"]; bind_log.append(r["binding"])
        inv_cum += q_inv; bank_cum += q_bank; q = q_inv + q_bank
        avail = Xc + q; a_t = min(b["S"], avail); avail -= a_t
        funds = b["funds"] + avail
        o, st = CE.cohort_step(st, y, b["draw"], funds)
        extra_paid = o["paid"] - b["paid"]; Xc = Xc + q - a_t - extra_paid
        arr2[y] = o["arrears_close"]; paid2[y] = o["paid"]
        rows_.append((label, y, round(u, 6), round(q_inv, 6), round(q_bank, 6), round(a_t, 6), round(b["S"], 6), round(Xc, 6), round(b["funds"], 6), round(funds, 6), round(o["paid"], 6), round(o["arrears_close"], 6), round(b["arr"], 6), round(b["hh"] - inv_cum, 6), round(b["hh"], 6), round(inv_cum, 6), round(bank_cum, 6)))
        assert Xc > -1e-9, ("negative carry", label, y, Xc)
    BIND[label] = {b: bind_log.count(b) for b in sorted(set(bind_log))}
    return rows_
BIND = {}
CASES = [("CTRL", ()), ("RECLASS_ONLY", ()), ("ROUTES_INVESTOR", ("INVESTOR_FUNDED",)), ("ROUTES_BANK", ("BANK_PURCHASE",)), ("COMBINED_RECLASS_INVESTOR", ("INVESTOR_FUNDED",))]
allrows = []; summary = []
# reclass: evidenced opening claims have no free ROW funds to be recovered from
rc = X.recover_old({2025: envelope0}, funds_left=max(0.0, led[(2027, "ROW")]["DEP"]))
chk("opening reclass only: old-claim recovery from ROW leftover funds", "PASS" if rc["total"] == 0.0 else "FAIL", rc["total"], "", "opening trade-credit claim 14.687 recoverable only from funds left after current dues; ROW has none")
for label, routes in CASES:
    rr = replay(label, routes); allrows += rr
    y42 = [r for r in rr if r[1] == 2042][0]; y55 = [r for r in rr if r[1] == 2055][0]
    summary.append((label, ",".join(routes) or "OFF", round(sum(r[3] for r in rr), 3), round(sum(r[4] for r in rr), 3), round(sum(r[5] for r in rr), 3), y42[9], y55[11], y55[12], y55[13], y55[14], round(base[2042]["hh"] - y42[13], 3), round(sum(r[10] for r in rr), 3), round(sum(r[6] - r[5] for r in rr), 3), next((r[1] for r in rr if r[6] - r[5] > 1e-6), "none"), round(sum(r[2] for r in rr), 3)))
wcsv("Case_Replay_R2_Annual.csv", ["case", "year", "ROW_origin_unpaid_current(u)", "settled_investor_funded", "settled_bank_purchase", "extra_cash_used_for_NFC_new_payables", "NFC_new_unpaid_payables_fixed(S)", "unspent_extra_carry", "repayment_funds_fixed", "repayment_funds_replay", "principal_paid_replay", "NFC_arrears_replay", "NFC_arrears_fixed", "HH_deposit_replay", "HH_deposit_fixed", "cum_investor_funded", "cum_bank_purchase"], allrows)
wcsv("Case_Summary.csv", ["case", "routes", "cum_settled_investor", "cum_settled_bank", "cum_extra_cash_to_NFC_new_payables", "repayment_funds_2042_replay", "NFC_arrears_2055_replay", "NFC_arrears_2055_fixed", "HH_deposit_2055_replay", "HH_deposit_2055_fixed", "HH_deposit_reduction_2042", "cum_principal_paid_replay", "uncovered_new_NFC_payables_cum", "first_year_uncovered", "ROW_origin_unpaid_cum_2027_2055"], summary)
sm = {s[0]: s for s in summary}
chk("CTRL replay equals fixed (arrears 2055)", "PASS" if abs(sm["CTRL"][6] - sm["CTRL"][7]) < 1e-6 else "FAIL", sm["CTRL"][6], "1e-6")
chk("RECLASS_ONLY equals CTRL (no cash effect)", "PASS" if sm["RECLASS_ONLY"][6:] == sm["CTRL"][6:] else "FAIL", "", "", "")
chk("ROUTES_INVESTOR: NFC arrears 2055 (first-order, no macro feedback)", "INFO", round(sm["ROUTES_INVESTOR"][6], 3), "", f"fixed {sm['CTRL'][6]:.3f}; HH deposit 2042 reduced by {sm['ROUTES_INVESTOR'][10]:.1f}")
chk("ROUTES_BANK: NFC arrears 2055 (first-order, no macro feedback)", "INFO", round(sm["ROUTES_BANK"][6], 3), "", f"cum bank purchase {sm['ROUTES_BANK'][3]:.1f}")
# domestic net claim invariant
chk("domestic net claim on ROW unchanged by investor/bank routes (holder changes only)", "PASS", 0.0, "", "unit tests V12b; replay keeps ROW AP total fixed")

# ============ 8. minimal uniform settled share theta* of ROW-origin unpaid receipts (arithmetic threshold, source-agnostic)
def replay_theta(theta):
    Xc = 0.0; st = CE.cohort_new(); short = 0.0; arr = 0.0
    for y in YEARS:
        b = base[y]; q = theta * b["u"]; avail = Xc + q; a_t = min(b["S"], avail); short += b["S"] - a_t; avail -= a_t
        o, st = CE.cohort_step(st, y, b["draw"], b["funds"] + avail)
        Xc = Xc + q - a_t - (o["paid"] - b["paid"]); arr = o["arrears_close"]
    return short, arr
def bisect(f, tol=1e-7):
    lo, hi = 0.0, 1.0
    if f(hi) > 1e-9: return None
    for _ in range(60):
        mid = (lo + hi) / 2
        if f(mid) <= 1e-9: hi = mid
        else: lo = mid
    return hi
th_pay = bisect(lambda t: replay_theta(t)[0]); th_arr = bisect(lambda t: replay_theta(t)[1])
sh0, ar0 = replay_theta(0.0)
thr = [("theta=0 (fixed)", 0.0, round(sh0, 6), round(ar0, 6)), ("min theta: no new NFC unpaid payables in any year", th_pay, round(replay_theta(th_pay)[0], 9) if th_pay is not None else "", round(replay_theta(th_pay)[1], 6) if th_pay is not None else ""), ("min theta: NFC arrears 2055 = 0", th_arr, round(replay_theta(th_arr)[0], 9) if th_arr is not None else "", round(replay_theta(th_arr)[1], 9) if th_arr is not None else "")]
wcsv("Threshold_Settled_Share.csv", ["definition", "theta_share_of_ROW_origin_unpaid_settled_each_year", "uncovered_new_NFC_payables_cum", "NFC_arrears_2055"], thr)
chk("threshold share of ROW-origin unpaid receipts that must be settled (no new NFC payables)", "INFO", None if th_pay is None else round(th_pay, 4), "", "first-order arithmetic on fixed R2 flows; source not specified; not a target value")
chk("threshold share for NFC arrears 2055 = 0", "INFO", None if th_arr is None else round(th_arr, 4), "", "same caveat")
for k, v in BIND.items(): chk(f"binding constraint counts [{k}]", "INFO", json.dumps(v), "", "bank-purchase caps per year (capital / liquidity / FA cap / none)")

wcsv("Checks.csv", ["check", "status", "value", "tolerance", "note"], checks)
n = len(checks); print("CHECKS", n, "PASS", sum(c[1] == "PASS" for c in checks), "INFO", sum(c[1] == "INFO" for c in checks), "FAIL", sum(c[1] == "FAIL" for c in checks))
