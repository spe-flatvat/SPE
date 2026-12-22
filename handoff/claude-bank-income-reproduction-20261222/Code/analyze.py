"""Diagnostics over the fixed Work output (deterministic; no model run).  usage: analyze.py <inputs_dir> <out_dir> <data_dir>"""
import sys, os, csv, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, bank_income as B
inp, out, data = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
num = C.num
def put(n, h, rs):
    with open(os.path.join(out, n), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(h); w.writerows(rs)
cr = C.rows(inp, "wr", "Results/Credit_Annual.csv"); fra = C.rows(inp, "wr", "Results/Financial_Reproduction_Annual.csv"); fin = C.rows(inp, "wr", "Results/Consolidated_FIN_Profit.csv")
led = C.rows(inp, "wr", "Results/Reserve_Cash_Ledger.csv"); comp = C.rows(inp, "wr", "Results/Candidate_Competition_2044_2048.csv"); inspool = C.rows(inp, "wr", "Results/Insurance_Pool.csv")
CR = {(r["series"], int(r["year"])): r for r in cr}; FRA = {(r["series"], int(r["year"])): r for r in fra}; FIN = {(r["series"], int(r["year"])): r for r in fin}
SER = sorted({r["series"] for r in cr}); YRS = sorted({int(r["year"]) for r in cr})
INT = collections.defaultdict(float)
for r in led:
    if "interest" in r["item"]: INT[(r["series"], int(r["year"]), r["counterparty"], r["item"])] += float(r["signed_proxy_flow"])
g = lambda r, k: None if r is None else num(r.get(k))
# observed bank income
obs = {r["item"]: r for r in csv.DictReader(open(os.path.join(data, "Observed_Bank_Income_FY2025.csv"), encoding="utf-8"))}
ov = lambda k: num(obs[k]["value_trn"])
LOAN_OBS = ov("貸出金利回り 国内業務部門 (%)") / 100.0
DEP_UB = (ov("資金運用収益 国内業務部門") - ov("資金利益 国内業務部門")) / ov("預金 平均残高")
TAX_EFF = (ov("法人税、住民税及び事業税") + ov("法人税等調整額")) / ov("経常利益")
src = open(C.path(inp, "wfa", "Code/NativeCredit.py"), encoding="utf-8").read(); m = re.search(r"rate_hh=([0-9.]+), rate_nfc=([0-9.]+), rate_dep=([0-9.]+)", src)
INC_RATES = tuple(float(x) for x in m.groups()); p0 = re.search(r"rate_hh=([0-9.]+), rate_nfc=([0-9.]+), rate_dep=([0-9.]+)", open(C.path(inp, "wfa", "Code/fin_credit.py"), encoding="utf-8").read()); P0 = tuple(float(x) for x in p0.groups())
# ---- 1 interest path trace
rows1, ratec = [], collections.defaultdict(lambda: [0, 0])
for s in SER:
    for y in YRS:
        r = CR.get((s, y)); f = FRA.get((s, y))
        if r is None or g(r, "loans_open_nfc") is None: continue
        ho, no = g(r, "loans_open_hh"), g(r, "loans_open_nfc"); dop = g(r, "deposits_open"); inc = g(r, "incremental_loans_close")
        ih, inf = INT[(s, y, "HH", "direct_loan_interest")], INT[(s, y, "NFC", "direct_loan_interest")]
        dh, dn = -INT[(s, y, "HH", "direct_deposit_interest")], -INT[(s, y, "NFC", "direct_deposit_interest")]
        rn, rh, rd = inf / no if no else None, ih / ho if ho else None, (dh + dn) / dop if dop else None
        ex = None if rn is None else abs(rn - P0[1]) < 1e-9; ratec[s][0 if ex else 1] += 1
        rows1.append([s, y, ho, no, ih, inf, rh, rn, dop, dh, dn, rd, inc, g(f, "current_interest_in_fin_accrued"), g(f, "current_interest_in_fin_cash"), g(f, "current_interest_out_fin_accrued"), None if f is None else g(f, "current_interest_in_fin_accrued") - g(f, "current_interest_out_fin_accrued"), g(r, "net_interest_new"), ex])
put("Interest_Path_Trace.csv", ["series", "year", "loans_open_hh", "loans_open_nfc", "loan_interest_hh(ledger)", "loan_interest_nfc(ledger)", "implied_rate_hh_on_open", "implied_rate_nfc_on_open", "deposits_open", "deposit_interest_hh", "deposit_interest_nfc", "implied_deposit_rate_on_open", "incremental_loan_stock_close", "FIN_interest_in_accrued", "FIN_interest_in_cash", "FIN_interest_out_accrued", "FIN_net_interest_accrued", "net_interest_new(booked)", "nfc_rate_equals_P0_0.0061"], rows1)
put("Rate_Base_Summary.csv", ["series", "years_nfc_rate_equals_0.0061_on_opening_book(incl. incremental)", "years_other(arrears/default effects etc.)", "P0_rates(hh,nfc,dep)", "incremental_rates_set_in_NativeCredit(hh,nfc,dep)"], [[s, ratec[s][0], ratec[s][1], str(P0), str(INC_RATES)] for s in SER])
# ---- 2 observed vs model income
c27, f27 = CR[("FR_SQ_ANCHOR", 2027)], FRA[("FR_SQ_ANCHOR", 2027)]
r27 = [x for x in rows1 if x[0] == "FR_SQ_ANCHOR" and x[1] == 2027][0]
rows2 = [["loan yield (domestic)", LOAN_OBS, "FY2025 全国銀行 第6表 (probable mapping)", r27[6], r27[7], "model implied on opening book: HH / NFC (2027)"],
         ["deposit cost upper bound (derived)", DEP_UB, "(国内運用収益-国内資金利益)/預金平均 : upper bound, includes non-deposit funding", r27[11], None, "model implied deposit interest / opening deposits"],
         ["net interest margin lower bound (loan yield - deposit cost ub)", LOAN_OBS - DEP_UB, "derived", None, None, "model: see FIN net interest"],
         ["資金利益 (net interest income) 全国銀行 trn", ov("資金利益 合計"), "OBSERVED FY2025", g(f27, "current_interest_in_fin_accrued") - g(f27, "current_interest_out_fin_accrued"), None, "model FIN net interest accrued 2027 (consolidated FIN, scope differs)"],
         ["資金運用収益 trn", ov("資金運用収益 合計"), "OBSERVED FY2025", g(f27, "current_interest_in_fin_accrued"), None, "model FIN interest in accrued 2027"],
         ["資金調達費用 trn", ov("資金調達費用 合計"), "OBSERVED FY2025", g(f27, "current_interest_out_fin_accrued"), None, "model FIN interest out accrued 2027"],
         ["当期純利益 trn", ov("当期純利益"), "OBSERVED FY2025", g(f27, "retention") + (g(f27, "dividends_cash") or 0), None, "model bank retention + dividends cash 2027 (after-tax profit proxy)"],
         ["実効税率 (derived)", TAX_EFF, "(税+調整)/経常利益 derived", None, None, "model corporate tax is on the consolidated FIN profit; not split"],
         ["経費 trn", ov("経費"), "OBSERVED FY2025", None, None, "model: operating expense not separated (included in os_net netting) -> UNIDENTIFIED"],
         ["役務取引等利益 trn", ov("役務取引等利益 (国内24942+国際10181)"), "OBSERVED FY2025", None, None, "model: fees not separated -> UNIDENTIFIED"]]
put("Observed_vs_Model_Income.csv", ["item", "observed", "observed_basis", "model_a", "model_b", "model_note"], rows2)
# ---- 3 profit formation trace
rows3 = []
for s in SER:
    for y in YRS:
        a, f, r = FIN.get((s, y)), FRA.get((s, y)), CR.get((s, y))
        if a is None or f is None or g(f, "retention") is None: continue
        chain = B.profit_chain(g(a, "os_net"), g(a, "property_receivable"), g(a, "property_payable_nondiv"))
        eo, ec = g(f, "equity_open"), g(f, "equity_close")
        rows3.append([s, y, g(a, "os_net"), g(a, "property_receivable"), g(a, "property_payable_nondiv"), g(a, "entrepreneurial_profit"), None if chain is None else chain - g(a, "entrepreneurial_profit"), g(a, "tax_accrued"), g(a, "dividend_declared"), g(a, "retention_accrual"), g(f, "retention"), g(f, "provision"), None if None in (eo, ec) else (ec - eo) - (g(f, "retention") - g(f, "provision")), g(f, "retention") - g(a, "retention_accrual")])
put("Profit_Formation_Trace.csv", ["series", "year", "FIN_os_net", "FIN_property_received", "FIN_property_paid_nondiv", "FIN_entrepreneurial_profit", "chain_diff(os+rec-pay-profit)", "FIN_tax_accrued", "FIN_dividend_declared", "FIN_retention_accrual", "bank_retention_booked", "bank_provision", "equity_roll_diff(dE-(ret-prov))", "bank_retention - FIN_retention_accrual"], rows3)
# ---- 4 capital status
rows4 = []
for s in SER:
    ys = [y for y in YRS if (s, y) in CR and g(CR[(s, y)], "capital_ratio") is not None]
    rr = [g(CR[(s, y)], "capital_ratio") for y in ys]; cc = [g(CR[(s, y)], "cap_capital") for y in ys]
    rows4.append([s, ys[0], ys[-1], min(rr), max(rr), min(cc), sum(1 for y in ys if (g(CR[(s, y)], "cap_capital") or 0) <= 1e-9), min((g(CR[(s, y)], "approved_total") or 0) + 0 for y in ys)])
put("Capital_Status.csv", ["series", "first_year", "last_year", "min_capital_ratio", "max_capital_ratio", "min_cap_capital(approval room in loans)", "years_cap_capital<=0", "min_approved_total"], rows4)
# ---- 5 rate-level diagnostic (counterfactual, static, not adopted)
rows5, cum = [], collections.defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
liq = {}
for s in SER:
    for y in YRS:
        r = CR.get((s, y))
        if r is None or g(r, "loans_open_nfc") is None: continue
        ho, no, dop = g(r, "loans_open_hh"), g(r, "loans_open_nfc"), g(r, "deposits_open"); L = g(r, "liq_min_parameter")
        loan_model = INT[(s, y, "HH", "direct_loan_interest")] + INT[(s, y, "NFC", "direct_loan_interest")]; dep_model = -(INT[(s, y, "HH", "direct_deposit_interest")] + INT[(s, y, "NFC", "direct_deposit_interest")])
        d1 = B.incremental_interest(ho + no, LOAN_OBS) - loan_model                   # R1: loan yield at observed level
        d2 = d1 + max(0.0, dep_model - DEP_UB * dop)                                   # R2: + deposit cost capped at observed upper bound
        row = [s, y, loan_model, dep_model, d1, d2]
        for k, d in enumerate((d1, d2)):
            at = d * (1 - TAX_EFF); rel = B.required_reserve_release(at, L); cum[(s, k)][0] += at; cum[(s, k)][1] += rel
            row += [d, at, rel, cum[(s, k)][1]]
        row += [B.reserve_effect_of_profit(d1), "COUNTERFACTUAL_STATIC_NOT_ADOPTED_NOT_ACTUAL_FUNDS"]; rows5.append(row)
        liq[(s, y)] = cum[(s, 0)][1], cum[(s, 1)][1]
put("Rate_Level_Diagnostic.csv", ["series", "year", "model_loan_interest(ledger)", "model_deposit_interest(ledger)", "R1_delta_NII_pretax", "R2_delta_NII_pretax", "R1_pretax", "R1_after_tax(observed eff. rate)", "R1_required_reserve_release(L x retained)", "R1_cumulative_release", "R2_pretax", "R2_after_tax", "R2_required_reserve_release", "R2_cumulative_release", "reserve_proxy_effect", "status"], rows5)
# ---- 6 knife-edge comparison (2045 SQ, 2044 N3)
rows6 = []
for s, y in (("FR_SQ_ANCHOR", 2045), ("FR_SQ_BS", 2045), ("FR_N3_ANCHOR", 2044), ("FR_N3_BS", 2044)):
    cs = {c["id"]: c for c in comp if c["series"] == s and int(c["year"]) == y}; r = CR[(s, y)]; cost = g(r, "liquidity_cost_parameter")
    nfc, gov = cs["NFC"], cs["GOV"]; first = max(num(c["free_liquidity_before"]) for c in cs.values())
    need_all = (num(nfc["requested"]) + num(gov["requested"])) * cost
    prior = liq.get((s, y - 1), (0.0, 0.0))
    rows6.append([s, y, first, num(nfc["requested"]), num(nfc["approved"]), num(gov["requested"]), num(gov["approved"]), cost, need_all, need_all - first, prior[0], prior[1], g(r, "capital_ratio"), g(r, "cap_capital"), "NON_BINDING" if (g(r, "cap_capital") or 0) > 1e-9 else "BINDING", "STATIC fixed-input arithmetic; borrower-side cash cost and feedback not evaluated"])
put("Knife_Edge_Diagnostic.csv", ["series", "year", "free_liquidity_before_first_candidate(booked)", "NFC_requested", "NFC_approved", "GOV_requested", "GOV_approved", "liquidity_cost_per_unit(liq_min+leak)", "liquidity_needed_to_approve_all", "additional_liquidity_needed", "R1_cumulative_release_upper_bound(all retained; lower bound 0 if all paid out)", "R2_cumulative_release_upper_bound", "capital_ratio", "cap_capital_room", "capital_constraint", "status"], rows6)
# ---- 7 sector separation
het = C.rows(inp, "wfa", "Data/BOJ_Heterogeneity_2026Q1.csv"); H = {(r["subsector"], r["item"]): r for r in het}
subs = ["BANK_預金取扱機関", "BOJ_中央銀行", "INS_PEN_保険年金", "OTHER_INT_その他金融仲介", "FUND_証券投資信託"]; rows7 = []
for item in ("Z/A | 金融資産残高合計", "C/A | 貸出", "D/A | 債務証券", "E/A | 株式等・投資信託受益証券"):
    parts = [num(H[(s, item)]["value_trn"]) if (s, item) in H else None for s in subs]; tot = num(H[("FIN_ALL_金融機関計", item)]["value_trn"]) if ("FIN_ALL_金融機関計", item) in H else None
    rem = B.sector_remainder(tot, [p if p is not None else 0.0 for p in parts]) if tot is not None else None
    rows7.append([item, tot] + parts + [rem, "remainder = sub-sectors not separated in the fixed data (e.g. public/other financial institutions); never allocated by ratio" if rem is not None else "UNIDENTIFIED"])
put("Sector_Separation.csv", ["item(asset side)", "FIN_ALL_trn"] + [s.split("_")[0] for s in subs] + ["remainder(unseparated)", "note"], rows7)
bank = H[("BANK_預金取扱機関", "A/L | 現金・預金")]; rows8 = [
 ["bank deposit liabilities", num(bank["value_trn"]), bank["cell"], g(c27, "deposits_close"), "model deposits_close 2027 (bank agent); observed is sector total incl. all deposit-taking institutions: BOUNDARY"],
 ["bank loans", num(H[("BANK_預金取扱機関", "C/A | 貸出")]["value_trn"]), H[("BANK_預金取扱機関", "C/A | 貸出")]["cell"], (g(c27, "loans_hh_close") or 0) + (g(c27, "loans_nfc_close") or 0), "model loans_hh+loans_nfc close 2027"],
 ["bank debt securities", num(H[("BANK_預金取扱機関", "D/A | 債務証券")]["value_trn"]), H[("BANK_預金取扱機関", "D/A | 債務証券")]["cell"], g(c27, "bonds_close"), "model bonds_close is the consolidated FIN bond residual (incl. BOJ-side/insurer/ROW): NOT bank-only"],
 ["insurance+pension debt securities", num(H[("INS_PEN_保険年金", "D/A | 債務証券")]["value_trn"]), H[("INS_PEN_保険年金", "D/A | 債務証券")]["cell"], g(inspool[0], "insurer_bond_close") if inspool else None, "model insurer_bond_close (first row)"],
 ["central bank (BOJ) debt securities", num(H[("BOJ_中央銀行", "D/A | 債務証券")]["value_trn"]), H[("BOJ_中央銀行", "D/A | 債務証券")]["cell"], None, "model BOJ is a separate agent (BOJ_Annual); not part of bank FIN"],
 ["other financial intermediaries (loans)", num(H[("OTHER_INT_その他金融仲介", "C/A | 貸出")]["value_trn"]), H[("OTHER_INT_その他金融仲介", "C/A | 貸出")]["cell"], None, "not a modelled agent: NONE"]]
put("Sector_Mapping_Model.csv", ["item", "observed_trn(2026Q1)", "cell", "model_value", "note"], rows8)
# ---- 8 insurance evidence
ip = {r["item"]: r for r in csv.DictReader(open(C.path(inp, "wip", "Data/Observed_Insurance_Pension_Scope.csv"), encoding="utf-8"))}
i0 = [r for r in inspool if r["series"] == "FR_SQ_ANCHOR"][:1]; i0 = i0[0] if i0 else {}
rows9 = [["SNA FY2024 all FIN: net social contributions received", num(ip["SNA FY2024 FIN: net social contributions received"]["value_trillion_JPY"]), "OBSERVED (all financial corporations; insurer/pension split UNIDENTIFIED)", num(i0.get("policy_premium_diag")), "model premium proxy (diagnostic, not cash)", "NOT CONNECTED"],
         ["SNA FY2024 all FIN: social benefits paid", num(ip["SNA FY2024 FIN: social benefits paid"]["value_trillion_JPY"]), "OBSERVED (same scope)", num(i0.get("policy_benefit_diag")), "model benefit proxy (diagnostic, not cash)", "NOT CONNECTED"],
         ["maturity redemption of held government bonds", None, "UNIDENTIFIED (no maturity ladder in fixed inputs)", num(i0.get("maturity_cash_identified")), "identified cash columns empty", "NOT CONNECTED"],
         ["public pension (separate scheme SS_PEN)", num(ip["PUBLIC pension scheme: benefits"]["value_trillion_JPY"]), "OBSERVED FY2024 MHLW; NOT private", None, "kept out of the private pool", "EXCLUDED"]]
put("Insurance_Evidence.csv", ["item", "observed_trn", "observed_basis", "model_value", "model_note", "connection_status"], rows9)
# ---- 9 qualitative
put("Rule_Assessment.csv", ["id", "finding", "assessment", "evidence", "treatment"], [
 ["R1", "NFC loan interest = 0.0061 x opening NFC loans, and the opening book INCLUDES incremental cohorts (2043-45 exact); HH about 0.5% on opening loans; the incremental-rate zero in NativeCredit is a double-count guard, not an omission", "NO MISSING INCREMENTAL INTEREST", "Interest_Path_Trace.csv; Rate_Base_Summary.csv", "do NOT add interest on incremental loans (would double count)"],
 ["R2", "model loan rates 0.5-0.61% and deposit rates 0.3-0.43% are diagnostic assumptions (P0); observed FY2025 domestic loan yield is 1.24% and the deposit-cost upper bound is 0.287%", "LEVEL MISMATCH (INFO, single-year, scope differs)", "Observed_vs_Model_Income.csv", "rate-level counterfactual R1/R2 only; no adoption, no extrapolation to 2027-2055"],
 ["R3", "FIN consolidated net interest accrued is about -0.66 (2027) while observed all-bank 資金利益 is +10.75; interest margin is not the main profit source in the model", "PROFIT FORMATION VIA os_net AND PROPERTY INCOME", "Profit_Formation_Trace.csv", "entrepreneurial profit = os_net + property received - property paid exactly (diff 3e-13)"],
 ["R4", "bank retention differs from FIN retention accrual (bank rule in fin_credit takes retention_fin and declared dividends as inputs; mapping not reconstructed)", "MAPPING UNIDENTIFIED", "Profit_Formation_Trace.csv", "kept as booked; no overwrite"],
 ["R5", "capital never binds (ratio 8-17%, approval room in the thousands)", "NON-BINDING", "Capital_Status.csv", "income -> capital channel is inert; no effect forced"],
 ["R6", "profit and retention do not raise the reserve proxy; interest paid out of deposits lowers deposits and releases only liq_min x amount of required reserve", "LIQUIDITY CHANNEL (SMALL BY CONSTRUCTION)", "Rate_Level_Diagnostic.csv; tests T05", "the only live transmission to next-year credit"],
 ["R7", "sector separation: BANK, BOJ, INS_PEN, OTHER_INT, FUND stocks are identified (BOJ 2026Q1 cells); about 5% of FIN assets are unseparated remainder; model bonds_close is a FIN residual", "PARTIALLY SEPARABLE", "Sector_Separation.csv; Sector_Mapping_Model.csv", "no ratio allocation; model stays consolidated"],
 ["R8", "insurer premium/benefit/redemption cash is not identified separately from other financial corporations", "NOT CONNECTED", "Insurance_Evidence.csv", "no external replenishment"]])
put("Evidence_Class_And_Unidentified.csv", ["item", "class", "treatment", "note"], [
 ["bank interest income and expense by instrument and counterparty (observed)", "OBSERVED at bank level FY2025 only (全国銀行); not by model agent", "diagnostic only", "scope and year differ from the model"],
 ["domestic deposit interest rate", "UNIDENTIFIED (upper bound 0.287% derived)", "bound only", "row not reliably extracted"],
 ["fees, operating expense, FISIM split", "OBSERVED at bank level FY2025; UNIDENTIFIED in the model", "None", "model os_net nets them"],
 ["tax on incremental income", "model corporate tax on consolidated profit; observed effective 26.3% (derived)", "sensitivity", "tax identity for bank-only profit unidentified"],
 ["bank-only equity and dividends versus FIN", "UNIDENTIFIED mapping", "booked values kept", ""],
 ["private insurance/pension cash flows", "UNIDENTIFIED", "None", ""], ["non-bank financial corporations", "STOCKS OBSERVED; no flows", "not an agent", ""]])
put("Required_Additional_Outputs.csv", ["output", "content", "purpose"], [
 ["bank-only income statement", "interest by instrument/counterparty, fees, operating cost, tax, dividends (agent level, signed)", "replace consolidated FIN profit mapping"],
 ["interest base ledger", "opening and average balances per instrument, rate applied, accrual vs cash", "rate-level calibration with evidence per period"],
 ["bank balance sheet by sub-sector", "banks, non-bank intermediaries, insurers/pension separated at opening and annually", "separation instead of FIN residual bonds"],
 ["insurer cash ledger", "premium, benefit, redemption, reinvestment by year", "enable the replenishment candidate"],
 ["rate path evidence", "domestic loan and deposit rates for 2027-2055 scenario years", "the model has no observed rate path"]])
print("analyze done", len(rows1), len(rows3), len(rows5))
