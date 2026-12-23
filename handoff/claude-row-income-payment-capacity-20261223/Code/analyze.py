"""Deterministic analysis. usage: python3 -I -B analyze.py <inputs> <out_dir>"""
import os, sys, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, rowcap as R
TOL = 1e-8
def fl(x):
    try: return float(x)
    except Exception: return None
def wr(out, name, header, rows):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header)
        for r in rows: w.writerow([repr(x) if isinstance(x, float) else x for x in r])
CASES = ["ASQ", "AF", "AN3", "ABOTH", "ARSQ", "ARF", "ARN3", "ARBOTH", "AR08", "AR09", "AKIND", "AREPEAT", "AOFF"]
LAB = {"ASQ": "SQ ROWなし", "AF": "F ROWなし", "AN3": "N3共通個人税 ROWなし", "ABOTH": "N3置換100% ROWなし", "ARSQ": "SQ 現金15", "ARF": "F 現金15", "ARN3": "N3共通個人税 現金15", "ARBOTH": "N3置換100% 現金15", "AR08": "N3置換100% 現金15 初期0.8", "AR09": "N3置換100% 現金15 初期0.9", "AKIND": "N3置換100% 現物交換", "AREPEAT": "N3置換100% 現金15 再実行", "AOFF": "N3置換100% 現金15 候補A OFF"}

def main(inp, out):
    os.makedirs(out, exist_ok=True)
    A = C.rows(inp, "w10", "Results/Annual.csv"); by = {c: sorted([r for r in A if r["case"] == c], key=lambda r: int(r["year"])) for c in CASES}
    # 1 annual ROW cash
    rows = []
    for c in CASES:
        for r in by[c]:
            rows.append((c, LAB[c], int(r["year"]), fl(r["row_current_export_cash"]), fl(r["row_old_export_cash_received_by_nfc"]), fl(r["row_receipt_end"]), fl(r["ROW_issue"]), fl(r["ROW_nfc_cash_credit"]), fl(r["ROW_coupon_paid"]), fl(r["ROW_principal_paid"]), fl(r["ROW_row_bond_face"]),
                         fl(r["closing_nfc_deposit"]), fl(r["arrears_nfc_close"]), fl(r["unfunded_prior_uses"]), fl(r["contract_total_due_nfc"]), fl(r["I_firm"]), fl(r["real_gdp"]), fl(r["bop_ca_financed"])))
    wr(out, "ROW_Cash_Annual.csv", ["case", "label", "year", "current_export_cash", "old_export_cash_received", "row_receipt_end", "row_issue", "nfc_cash_credit", "coupon_paid", "principal_paid", "bond_face_close", "closing_nfc_deposit", "arrears_nfc_close", "unfunded_prior_uses", "contract_total_due_nfc", "I_firm", "real_gdp_fixed_input_readout", "bop_ca_financed"], rows)
    # 2 window 2039-43 and condition meaning
    rows = []
    for c in CASES:
        P = by[c]; w = [r for r in P if 2039 <= int(r["year"]) <= 2043]; cur = [fl(r["row_current_export_cash"]) or 0.0 for r in w]; old = [fl(r["row_old_export_cash_received_by_nfc"]) or 0.0 for r in w]
        issue = [fl(r["ROW_issue"]) or 0.0 for r in P]; cred = [fl(r["ROW_nfc_cash_credit"]) or 0.0 for r in P]
        face = [fl(r["ROW_row_bond_face"]) or 0.0 for r in P]; cpn = [fl(r["ROW_coupon_paid"]) or 0.0 for r in P]; pr = [fl(r["ROW_principal_paid"]) or 0.0 for r in P]
        dev_c = max([abs(cpn[i] - 0.03 * face[i - 1]) for i in range(1, len(P))] or [0.0]); dev_p = max([abs(pr[i] - issue[i - 5]) for i in range(5, len(P))] or [0.0])
        allcur = [fl(r["row_current_export_cash"]) for r in P if fl(r["row_current_export_cash"]) is not None]
        rows.append((c, LAB[c], sum(cur), sum(1 for v in cur if abs(v) < 1e-9), sum(old), sum(issue), sum(cred), max(face), dev_c, dev_p, sum(1 for v in allcur if abs(v) < 1e-9), len(P),
                     "ROW_ISSUE_AND_CASH_CREDIT" if sum(cred) > 0 else ("ROW_ISSUE_NO_CASH_CREDIT(IN_KIND_CLAIM_EXCHANGE)" if sum(issue) > 0 else "NO_ROW_BOND_ISSUE(ROW_SECTOR_STILL_ACTIVE)")))
    wr(out, "Window_2039_43_and_Condition_Meaning.csv", ["case", "label", "sum_current_export_cash_2039_43", "years_current_cash_zero_2039_43", "sum_old_export_cash_2039_43", "sum_issue_2026_55", "sum_nfc_cash_credit", "max_bond_face", "max_abs_coupon_minus_3pct_prior_face", "max_abs_principal_minus_issue_lag5", "years_current_cash_zero_all", "years", "condition_meaning"], rows)
    # 3 focus flows
    F = C.rows(inp, "w10", "Results/Cash_Transactions_Focus.csv"); rows = []
    for c in CASES:
        for y in ("2041", "2042", "2044"):
            g = [r for r in F if r["case"] == c and r["year"] == y and "ROW" in (r["payer"], r["payee"])]
            if not g: continue
            d = {(r["payer"], r["payee"], r["item"]): (fl(r["paid"]), fl(r["accrued"])) for r in g}
            ex = d.get(("ROW", "NFC", "exports"), (None, None)); dv = d.get(("ROW", "NFC", "property_income_external_direct_dividend_holder"), (None, None))
            im = d.get(("NFC", "ROW", "import_content_of_exports"), (0.0, 0.0)); cx = d.get(("NFC", "ROW", "capex_purchase_import_content"), (0.0, 0.0))
            rows.append((c, int(y), ex[1], ex[0], dv[1], dv[0], im[0], cx[0], im[0] + cx[0], (ex[1] or 0) - (ex[0] or 0)))
    wr(out, "Focus_ROW_NFC_Flows.csv", ["case", "year", "exports_accrued", "exports_cash_paid", "dividend_accrued", "dividend_cash_paid", "import_content_cash", "capex_import_cash", "nfc_cash_to_row", "export_unpaid_current_year"], rows)
    # 4 receipt constraint from earlier ROW delivery
    N = C.rows(inp, "cr", "Results/ROW_Need_Decomposition.csv"); rows = []
    for r in N:
        alld = fl(r["all_disbursed"]); imp = fl(r["linked_import_cash_received"]); rows.append((r["case"], int(r["year"]), imp, fl(r["current_export_cash_paid"]), fl(r["old_export_claim_recovery"]), fl(r["other_disbursed"]), alld, alld - imp, (alld - imp) / alld if alld else None, fl(r["export_unpaid_close"]), fl(r["closing_deposit"])))
    wr(out, "Receipt_Constraint.csv", ["case", "year", "linked_import_cash_received", "current_export_cash_paid", "old_export_claim_recovery", "other_disbursed", "all_disbursed", "disbursed_minus_linked_import_receipts_UNIDENTIFIED_SOURCE", "unidentified_share_of_disbursed", "export_claims_unpaid_close", "closing_deposit_fixed_input"], rows)
    rows = []
    for r in N:
        y = int(r["year"])
        if 2039 <= y <= 2043:
            op, rec, cur = fl(r["export_unpaid_open"]), fl(r["old_export_claim_recovery"]), fl(r["current_export_cash_paid"])
            rows.append((r["case"], y, op, rec, rec / op, fl(r["export_new_unpaid"]), cur, "CURRENT_CASH_ZERO" if abs(cur) < 1e-9 else "CURRENT_CASH_POSITIVE_EXCEPTION_RULE_UNID"))
    wr(out, "Current_Cash_Zero_Cause.csv", ["case", "year", "export_claims_unpaid_open", "old_claim_recovery", "recovery_over_open_stock", "export_new_unpaid", "current_export_cash_paid", "status"], rows)
    # 5 invoice collection from fixed reference paths
    FP = C.rows(inp, "w9", "Results/Four_Policy_Fixed_Paths.csv"); rows = []
    for c in sorted({r["case"] for r in FP}):
        P = [r for r in FP if r["case"] == c]
        for i, r in enumerate(P):
            if i == 0 or not P[i - 1]["row_current_export_invoice"]: continue
            pv = fl(P[i - 1]["row_current_export_invoice"]); old = fl(r["row_old_export_cash_received_by_nfc"])
            rows.append((c, int(r["year"]), fl(r["row_current_export_invoice"]), fl(r["row_current_export_cash"]), pv, old, old / pv, fl(r["closing_overdue_nfc"]), fl(r["row_closing_model_deposit"])))
    wr(out, "Invoice_Collection_Reference.csv", ["case", "year", "export_invoice", "current_export_cash", "prior_year_invoice", "old_cash_received", "collection_ratio_old_over_prior_invoice", "closing_overdue_nfc", "row_closing_model_deposit"], rows)
    # 6 capacity sensitivity (ARTIFICIAL, static on fixed observed amounts)
    rows = []
    for c in ("ARSQ", "ARF", "ARN3", "ARBOTH", "AR08", "AR09", "AKIND", "AREPEAT"):
        P = by[c]
        for i, r in enumerate(P):
            y = int(r["year"])
            if y < 2039 or not r["ROW_issue"]: continue
            cpn, red = fl(r["ROW_coupon_paid"]), fl(r["ROW_principal_paid"]); pool = fl(r["row_old_export_cash_received_by_nfc"])
            for h in (0.0, 0.5, 0.75, 0.9, 0.95, 1.0):
                q = R.haircut(pool, h)["pool"]
                for order in ("CONTRACT_FIRST", "CLAIMS_FIRST"):
                    s = R.settle(0.0, q, cpn, red, [(y - 1, pool)], order)
                    rows.append((c, y, h, order, pool, q, cpn, red, s["coupon_paid"], s["redemption_paid"], s["claims_total_paid"], s["coupon_unpaid"] + s["redemption_unpaid"], pool - s["claims_total_paid"], "ARTIFICIAL_SENSITIVITY_NOT_OBSERVED"))
    wr(out, "Capacity_Sensitivity.csv", ["case", "year", "haircut", "order", "observed_pool", "pool_after_haircut", "coupon_due", "redemption_due", "coupon_paid", "redemption_paid", "export_claims_paid", "contract_unpaid", "export_claims_shortfall_vs_observed_pool", "label"], rows)
    # 7 four-policy summary 2039-55 and 2041 branch triple
    rows = []
    for c in CASES:
        w = [r for r in by[c] if 2039 <= int(r["year"]) <= 2055]; g = lambda k: [fl(r[k]) or 0.0 for r in w]
        rows.append((c, LAB[c], len(w), sum(g("row_old_export_cash_received_by_nfc")), sum(g("ROW_issue")), sum(g("ROW_nfc_cash_credit")), sum(g("ROW_coupon_paid")), sum(g("ROW_principal_paid")), max(g("ROW_row_bond_face")), min(g("closing_nfc_deposit")), sum(g("unfunded_prior_uses")),
                     sum(1 for v in g("unfunded_prior_uses") if v > TOL), max(g("arrears_nfc_close")), sum(g("contract_total_due_nfc")), fl(w[-1]["real_gdp"])))
    wr(out, "Four_Policy_Summary_2039_55.csv", ["case", "label", "years", "sum_old_export_cash", "sum_issue", "sum_nfc_cash_credit", "sum_coupon", "sum_principal", "max_face", "min_closing_nfc_deposit", "sum_unfunded_prior_uses", "years_unfunded_prior_uses", "max_arrears_nfc", "sum_contract_due", "real_gdp_2055_fixed_input_readout_not_endogenous_effect"], rows)
    E = C.rows(inp, "w10", "Results/Focus_Years.csv")
    wr(out, "Branch_2041_Retained.csv", ["case", "year", "principal_nfc", "approved_nfc", "executed_nfc", "I_firm", "real_gdp", "note"], [(r["case"], int(r["year"]), fl(r["principal_nfc"]), fl(r["approved_nfc"]), fl(r["executed_nfc"]), fl(r["I_firm"]), fl(r["real_gdp"]), "BRANCH_RETAINED_NO_SELECTION") for r in E if r["case"] in ("ARBOTH", "AR08", "AR09", "AKIND") and r["year"] == "2041"])
    # 8 scope, candidates, unidentified, correction
    S = C.rows(inp, "cr", "Results/Scope_Audit.csv"); O = C.rows(inp, "cr", "Results/ROW_Obligations_Observed.csv")
    sc = [("scope", r["item"], r["value_trn"], r["note"]) for r in S] + [("observed_stock_or_income", r["instrument"], r["japan_asset_stock_2025_end(ROW liability)"], f"FY2025 income receivable {r['fy2025_income_receivable_from_ROW']}; REFERENCE_ONLY, not free cash") for r in O]
    sc.append(("rule", "japan_view_vs_world", "", "Japan-view ROW account (BOP/IIP counterpart) is not world income or liquidity; observed stocks/flows are NOT spendable cash"))
    wr(out, "Scope_Reference.csv", ["kind", "item", "value", "note"], sc)
    cand = [("R1_RECEIPT_LIMITED_CONTRACT_FIRST", "existing diagnostic condition maintained: ROW pays only from opening deposit + confirmed receipts; coupon -> redemption -> export claims oldest-first", "keeps unpaid as claims; no fictitious cash", "LIMITED_OFF_DEFAULT_NOT_ADOPTED"),
            ("R2_CLAIMS_FIRST", "separate change candidate (not baseline): would starve coupon/redemption under haircut", "see Capacity_Sensitivity", "DIAGNOSTIC_ONLY_NOT_ADOPTED"),
            ("R3_PRO_RATA", "separate change candidate", "equal fraction of all dues", "DIAGNOSTIC_ONLY_NOT_ADOPTED"),
            ("R4_CURRENCY_CONVERSION", "needs contract basis for FX leg", "none in fixed inputs", "LIMITED_STOP_NO_CONTRACT"),
            ("R5_THIRD_COUNTRY_OR_FOREIGN_BANK_FUNDING", "no observed liquidity", "none", "LIMITED_STOP_UNIDENTIFIED"),
            ("R6_CANDIDATE_A_COMPANY_CONTRACT", "kept as undeveloped control from previous Work; not changed", "-", "MAINTAINED_NOT_ADOPTED")]
    wr(out, "Candidate_Evaluation.csv", ["candidate", "basis", "effect", "status"], cand)
    un = [("source_of_ROW_old_recovery_pool_beyond_linked_import_receipts", "native pool composition not exported (only NFC-level flows in Cash_Transactions_Focus)"), ("ROW_receipts_from_households_government_banks", "not in fixed Work outputs"), ("third_country_transactions", "none observed"), ("ROW_bank_liquidity_and_borrower_split", "single ROW agent in model"), ("currency_of_export_invoices", "no currency tag"), ("ROW_closing_deposit_in_fixed_input", "|closing deposit| <= 1.7e-11 in all 120 rows (no negative beyond tolerance); ROW holds no liquidity buffer"), ("coupon_vs_claim_priority_inside_native", "native code not executed here")]
    wr(out, "Unidentified.csv", ["item", "status"], [(a, b + " | UNIDENTIFIED_KEPT_AS_NONE") for a, b in un])
    wr(out, "Correction_Notice.csv", ["item", "value"], [("carry_correction", "1.93 -> 1.93e-14 maintained (truncation misreading of scientific notation)")])

if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
