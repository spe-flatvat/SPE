"""usage: analyze.py <inputs_dir> <out_dir>. Deterministic; fixed inputs only. Fixed-input diagnostics are NOT endogenous GDP effects."""
import sys, os, csv, statistics
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, workingcap as Wc
inp, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
def W(name, header, rws):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header); w.writerows(rws)
Rd = lambda tag, rel: C.rows(inp, tag, rel); fl = lambda x: None if x in ("", None) else float(x)
# ---- A observed corporate ratios (MOF sample survey, SNA, BOJ) in trillion JPY
mof = {(r["item"] if "item" in r else r["item"], int(r["period"])): float(r["value"]) / 1e4 for r in Rd("ps", "Data/Extracted/MOF_r6.csv")}
sna = {int(r["period"]): float(r["value"]) / 1e3 for r in Rd("ps", "Data/Extracted/2024a1_jp.csv") if r["sheet"] == "年度" and r["item"] == "国内総生産" and r["cell"].endswith("15")}
bo = {r["cell"]: float(r["value"]) / 1e4 for r in Rd("ps", "Data/Extracted/sjlong.csv") if r["raw_file"] == "sjlong.xlsx" and r["sheet"] == "33" and r["cell"] in ("N7", "N25") and "民間非金融法人企業" in r["sector"]}
rowsA = []
for y in (2023, 2024):
    S, OP = mof[("売上高", y)], mof[("営業利益", y)]; O = Wc.cash_outflows(S, OP); cash = mof[("現金・預金", y)]; G = sna[y]
    rowsA += [[y, "sales", S, "MOF corporate statistics, FY flow, all industries ex finance, sample survey, trn JPY", "OBSERVED"], [y, "operating_profit", OP, "same", "OBSERVED"], [y, "cash_outflow_proxy(sales-operating_profit)", O, "derived, gross flow", "DERIVED"],
              [y, "cash_and_deposits", cash, "FY-end stock", "OBSERVED"], [y, "labour_cost", mof[("人件費", y)], "FY flow", "OBSERVED"], [y, "capex", mof[("設備投資", y)], "FY flow", "OBSERVED"], [y, "gdp_nominal_FY(SNA)", G, "Cabinet Office SNA FY nominal", "OBSERVED"],
              [y, "cash_over_outflow_days", cash / O * 365.0, "stock/flow x 365; holdings, NOT a required floor", "DERIVED_REFERENCE"], [y, "outflow_over_gdp", O / G, "sales-based flow over value added; scale mapping, different bases", "DERIVED_REFERENCE"],
              [y, "sales_over_gdp", S / G, "same", "DERIVED_REFERENCE"], [y, "cash_over_sales", cash / S, "stock/flow", "DERIVED_REFERENCE"]]
rowsA += [[2026, "BOJ_private_NFC_cash_deposits_2026Q1", bo["N7"], "BOJ flow of funds sheet 33 N7, quarter-end stock, trn JPY (scope differs from MOF)", "OBSERVED"], [2026, "BOJ_private_NFC_loans_2026Q1", bo["N25"], "sheet 33 N25", "OBSERVED"], [2024, "MOF_cash_over_BOJ_deposit", mof[("現金・預金", 2024)] / bo["N7"], "different scope and date; reference only", "DERIVED_REFERENCE"],
          [0, "trade_receivable_payable_inventory_days", "UNID", "not in the acquired MOF tables (cash, loans, retained earnings only)", "UNIDENTIFIED"]]
W("Observed_Corporate_Ratios.csv", ["period", "item", "value", "scope_unit", "status"], rowsA)
OG = mof[("売上高", 2024)] - mof[("営業利益", 2024)]; OG = OG / sna[2024]; OBS_DAYS = mof[("現金・預金", 2024)] / (mof[("売上高", 2024)] - mof[("営業利益", 2024)]) * 365.0
# ---- B floor formula trace
Ann = {(r["case"], int(r["year"])): r for r in Rd("w7", "Results/Annual.csv")}; Led = Rd("w7", "Results/Corporate_Funding_Ledger.csv"); Tr = {(r["case"], int(r["year"])): r for r in Rd("w7", "Results/Fixed_M1_M7_Trace.csv")}
rowsB = []; coefs = []
for r in Led:
    c, y = r["case"], int(r["year"])
    if (c, y - 1) not in Ann: continue
    g0 = fl(Ann[(c, y - 1)]["gdp_nominal"]); basis = bo["N7"] * 1e4 / 1e4 / 600.0
    k = float(r["operating_floor"]) / (basis * g0); coefs.append(k)
    rowsB.append([c, y, float(r["operating_floor"]), g0, basis, k, float(r["operating_floor"]) / g0])
W("Floor_Formula_Trace.csv", ["case", "year", "operating_floor", "prior_nominal_gdp", "NFC_deposit_obs/600", "implied_level_coefficient_floor_n", "floor_over_prior_gdp"], rowsB)
K0 = statistics.median(coefs); KSPREAD = max(coefs) - min(coefs); LEG = K0 * bo["N7"] / 600.0
# ---- C coverage equivalence
rowsC = [["legacy floor over prior nominal GDP", LEG, "floor = level coefficient x NFC deposit(BOJ 2026Q1)/600 x prior nominal GDP; coefficient recovered from the Work ledger"], ["observed outflow over GDP (MOF FY2024 / SNA FY2024)", OG, "scale mapping assumption between sales-based flow and model GDP"], ["legacy floor expressed in days of observed-scale outflows", LEG / OG * 365.0, "equivalent coverage days; interpretation only"], ["observed cash holdings in days of outflows (FY2024)", OBS_DAYS, "holdings, not a requirement"]]
for d in (14.0, 30.0, 45.0, OBS_DAYS):
    rowsC.append([f"candidate floor over GDP at {d:.2f} days", Wc.coverage_floor(OG, d), "ARTIFICIAL sensitivity (coverage days unidentified)"])
W("Floor_Coverage_Equivalence.csv", ["item", "value", "note"], rowsC)
# ---- D operating cash decomposition
rowsD = []
for (c, y), r in sorted(Tr.items()):
    if y < 2039 or y > 2055: continue
    op, IF, gap = fl(r["D_nfc_operating_cash_raw"]), fl(r["F_IF"]), fl(r["D_nfc_cash_gap"]); old = fl(r["row_old_export_cash_received_by_nfc"]) or 0.0; inv = fl(r["row_current_export_invoice"]) or 0.0; ec = fl(r["row_current_export_cash"]) or 0.0
    ident = old - (inv - ec); rowsD.append([c, y, fl(r["gdp_nominal"]), op, IF, gap, op - (IF + gap), IF / fl(r["gdp_nominal"]), old, inv - ec, ident, gap - ident, "RESIDUAL_UNIDENTIFIED_NOT_PLUGGED"])
W("OpCash_Decomposition.csv", ["case", "year", "gdp_nominal", "operating_cash", "IF_pre_tax_income_model", "cash_gap", "identity_residual(op-(IF+gap))", "IF_over_gdp", "old_export_cash_to_NFC", "new_export_unpaid(invoice-cash)", "identifiable_receipt_net", "gap_unidentified_residual", "status"], rowsD)
# ---- E expectation errors
rowsE = []; cases = sorted(set(r["case"] for r in Led)); L = {(r["case"], int(r["year"])): r for r in Led}
for c in cases:
    ys = sorted(y for (cc, y) in L if cc == c); hist = []; ghist = []
    for y in ys:
        real = float(L[(c, y)]["operating_cash"]); g = fl(Ann[(c, y)]["gdp_nominal"]) if (c, y) in Ann else None
        gprior = [fl(Ann[(c, yy)]["gdp_nominal"]) for yy in (y - 2, y - 1) if (c, yy) in Ann]
        for rule in ("LAST", "MEAN3", "LAST_GROWTH"):
            e = Wc.expected_cash(hist, gprior if len(gprior) == 2 else None, rule); rowsE.append([c, y, rule, e, real, Wc.expectation_error(e, real), Wc.relative_error(e, real)])
        hist.append(real)
W("Expectation_Error.csv", ["case", "year", "rule", "expected_at_opening", "realised_trial_operating_cash", "error", "relative_error"], rowsE)
summ = []
for c in cases:
    for rule in ("LAST", "MEAN3", "LAST_GROWTH"):
        es = [r for r in rowsE if r[0] == c and r[2] == rule and r[6] is not None]
        summ.append([c, rule, len(es), statistics.mean(abs(r[6]) for r in es), max(abs(r[6]) for r in es), max(es, key=lambda r: abs(r[6]))[1]])
W("Expectation_Error_Summary.csv", ["case", "rule", "years", "mean_abs_relative_error", "max_abs_relative_error", "year_of_max"], summ)
lag_ok = max(abs(float(L[(c, y)]["expected_operating_cash_lagged"]) - float(L[(c, y - 1)]["operating_cash"])) for (c, y) in L if (c, y - 1) in L and L[(c, y)]["expected_operating_cash_lagged"] not in ("", "nan"))
# ---- F chain candidates and replay
rowsF = []; rowsR = []; mxr = 0.0
for (c, y), r in sorted(L.items()):
    g = lambda k: float(r[k])
    base = dict(opening=g("opening"), restricted=g("restricted"), floor=g("operating_floor"), commitments=g("contract_commitments"), operating_cash=g("operating_cash"), maintenance=g("maintenance_demand"), expansion=g("expansion_demand"), legacy_room=g("legacy_room"), approval=g("credit_approval"))
    ch = Wc.fund_chain(**base); mxr = max(mxr, abs(ch["investment_self_funds"] - g("investment_self_funds")), abs(ch["credit_request"] - g("credit_request")), abs(ch["investment_budget"] - g("investment_budget")), abs(ch["unfunded_prior_uses"] - g("unfunded_prior_uses")))
    g0 = fl(Ann[(c, y - 1)]["gdp_nominal"]) if (c, y - 1) in Ann else None
    ex = {rule: next((x[3] for x in rowsE if x[0] == c and x[1] == y and x[2] == rule), None) for rule in ("LAST", "MEAN3")}
    sc = {"LEGACY": base}
    if g0:
        for d in (14.0, 30.0): sc[f"FLOOR_{int(d)}D"] = dict(base, floor=Wc.coverage_floor(OG * g0, d))
    for rule in ("LAST", "MEAN3"):
        if ex[rule] is not None:
            sc[f"EXPECT_{rule}"] = dict(base, operating_cash=ex[rule])
            if g0: sc[f"BOTH_{rule}_30D"] = dict(base, floor=Wc.coverage_floor(OG * g0, 30.0), operating_cash=ex[rule])
    for name, kw in sc.items():
        o = Wc.fund_chain(**kw); rowsF.append([c, y, name, kw["floor"], kw["operating_cash"], o["opening_discretionary"], o["investment_self_funds"], o["planned"], o["investment_shortfall_after_own"], o["credit_request"], base["approval"], o["investment_budget"], g("investment"), "APPROVAL_AND_LEGACY_ROOM_HELD_AT_LEDGER_VALUES_NOT_AN_EQUILIBRIUM"])
rowsR.append(["Work ledger replay by workingcap.fund_chain (self funds, request, budget, unfunded)", len(L), mxr]); rowsR.append(["Work lagged expectation == prior-year ledger operating cash (LAST)", len(L), lag_ok])
W("Funding_Chain_Candidates.csv", ["case", "year", "scenario", "floor", "operating_cash_basis", "opening_discretionary", "own_funds", "planned_investment", "shortfall_after_own", "credit_request", "approval_held_fixed", "budget", "ledger_realised_investment", "status"], rowsF)
W("Chain_Replay.csv", ["check", "rows", "max_abs_diff"], rowsR)
# summary of candidates 2039-2055
rowsS = []
for c in cases:
    for name in ("LEGACY", "FLOOR_14D", "FLOOR_30D", "EXPECT_LAST", "EXPECT_MEAN3", "BOTH_LAST_30D"):
        rs = [r for r in rowsF if r[0] == c and r[2] == name and 2039 <= r[1] <= 2055]
        if rs: rowsS.append([c, name, len(rs), sum(r[7] for r in rs), sum(r[6] for r in rs), sum(r[9] for r in rs), sum(r[11] for r in rs), sum(1 for r in rs if r[11] + 1e-9 < r[7]), sum(1 for r in rs if r[6] + 1e-9 < float(L[(c, r[1])]["maintenance_demand"]))])
W("Funding_Chain_Summary.csv", ["case", "scenario", "years_2039_55", "planned_sum", "own_funds_sum", "credit_request_sum", "budget_sum", "years_budget_below_plan", "years_own_funds_below_maintenance"], rowsS)
# ---- G branches 2041 static and stress years
rowsG = []
for c in ("CP_ROW_BOTH", "CP_ROW_08", "CP_ROW_09", "CP_KIND"):
    r = L[(c, 2041)]; rowsG.append([c, 2041, float(r["opening"]), float(r["operating_floor"]), float(r["operating_cash"]), float(r["contract_commitments"]), float(r["credit_request"]), float(r["credit_approval"]), float(r["investment"]), "STATIC_DIAGNOSTIC_NO_BRANCH_PREFERRED"])
W("Branch_2041_Static.csv", ["case", "year", "opening", "floor", "operating_cash", "commitments", "credit_request", "credit_approval", "investment", "status"], rowsG)
# ---- H candidates, unid, sources, correction
W("Candidate_Evaluation.csv", ["candidate", "evidence", "reading", "status"], [
    ["W1 legacy floor = level coefficient x observed NFC deposits x prior GDP growth", "Floor_Formula_Trace.csv (coefficient constant)", "equals about 27 days of observed-scale operating outflows; a holdings-based scale, not a working-capital requirement", "INTERPRETATION ONLY; coefficient unchanged"],
    ["W2 coverage-days floor from operating outflows", "Observed_Corporate_Ratios.csv, Floor_Coverage_Equivalence.csv", "form is identified (days/365 x outflows, contract payments excluded); the number of days is unidentified", "LIMITED STOP: days only as artificial sensitivity (14/30/45)"],
    ["W3 net trade credit need (receivables+inventory-payables)", "workingcap.net_trade_credit_need", "needs receivable, payable and inventory cycles by industry and size", "UNIDENTIFIED: balance-sheet tables not acquired"],
    ["W4 expected operating cash from opening information", "Expectation_Error.csv", "LAST/MEAN3/LAST_GROWTH are mechanical candidates; errors reported, no coefficient adopted", "ARTIFICIAL candidate set; plan revision reported"],
    ["W5 operating cash volatility is dominated by pre-tax income IF, not only by receivables", "OpCash_Decomposition.csv (IF over GDP, cash gap residual)", "a GDP fall lowers IF, which lowers operating cash and then investment (loop), which a floor/expectation rule cannot break alone", "DIAGNOSTIC"],
    ["W6 contract payments and floor must not overlap", "workingcap.operating_floor", "overlap rejected by construction", "IMPLEMENTED (default OFF)"]])
W("Unidentified.csv", ["item", "why_unidentified", "resolution_condition"], [
    ["receivable, payable, inventory days by industry/size/year", "acquired MOF tables hold cash, loans, retained earnings, sales, profit, labour, capex only", "MOF corporate statistics annual balance sheet and income detail (cell-recorded)"],
    ["required precautionary liquidity (days of outflows)", "holdings are not requirements", "survey or observation of minimum operating balances"],
    ["mapping from model operating outflows to observed sales-based outflows", "model reports value-added GDP and pre-tax income, not sales or costs", "Work export of model sales/cost flows"],
    ["composition of the model cash gap beyond old export receipts and new unpaid exports", "residual kept in OpCash_Decomposition.csv", "Work breakdown of D_nfc_cash_gap"],
    ["expected operating cash coefficients and revision rule", "no observation of firms' plans", "survey/observation"]])
W("Sources.csv", ["source", "table_cell_period_unit_scope"], [["MOF_r6.csv", "MOF corporate statistics FY2023/2024 (all industries ex finance), sales, operating profit, labour cost, capex, cash and deposits, borrowings; unit 100 million JPY -> trillion"], ["2024a1_jp.csv", "SNA FY nominal GDP, cell AF15 (sheet 年度), unit billion JPY"], ["sjlong.csv", "BOJ flow of funds sheet 33 N7/N25 private non-financial corporations 2026Q1 stock, unit 100 million JPY"],
    ["w7 Results", "Work 506bf488 ledger/trace/annual (13 runs x 30 years)"], ["extra primary fetch", "NONE"]])
cn = Rd("cv", "Results/Correction_Notice.csv")
W("Correction_Notice.csv", ["item", "previous_statement", "corrected_value", "where_to_check"], [[r["item"], r["previous_statement"], r["corrected_value"], r["where_to_check"]] for r in cn])
