"""Deterministic analysis. usage: python3 -I -B analyze.py <inputs> <out_dir>"""
import os, sys, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, hhasset as H
TOL = 1e-8
CASES = ["ASQ", "AF", "AN3", "ABOTH", "ARSQ", "ARF", "ARN3", "ARBOTH", "AR08", "AR09", "AKIND", "AREPEAT", "AOFF"]
def fl(x):
    try: return float(x)
    except Exception: return None
def wr(out, name, header, rows):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header)
        for r in rows: w.writerow([repr(x) if isinstance(x, float) else x for x in r])
FOF_ITEMS = [("現金・預金", "DEPOSIT", "DIRECT"), ("現金", "DEPOSIT", "DIRECT"), ("流動性預金", "DEPOSIT", "DIRECT"), ("定期性預金", "DEPOSIT", "DIRECT"), ("外貨預金", "FOREIGN", "DIRECT"), ("債務証券", "BOND", "DIRECT"), ("国債・財投債", "BOND", "DIRECT"), ("事業債", "BOND", "DIRECT"), ("株式等・投資信託受益証券", "EQUITY_FUND", "MIXED"), ("上場株式", "EQUITY_FUND", "DIRECT"),
             ("非上場株式", "EQUITY_FUND", "DIRECT_ILLIQUID"), ("投資信託受益証券", "EQUITY_FUND", "INTERMEDIATED"), ("保険・年金・定型保証", "INSURANCE_PENSION", "INTERMEDIATED_NOT_FREE_CASH"), ("生命保険受給権", "INSURANCE_PENSION", "INTERMEDIATED_NOT_FREE_CASH"), ("年金保険受給権", "INSURANCE_PENSION", "INTERMEDIATED_NOT_FREE_CASH"), ("年金受給権", "INSURANCE_PENSION", "INTERMEDIATED_NOT_FREE_CASH"),
             ("対外証券投資", "FOREIGN", "DIRECT_FOREIGN"), ("貸出", "LOAN", "LIABILITY_SIDE"), ("住宅貸付", "LOAN", "LIABILITY_SIDE"), ("消費者信用", "LOAN", "LIABILITY_SIDE"), ("企業間・貿易信用", "OTHER", "NA"), ("未収・未払金", "OTHER", "NA"), ("預け金", "OTHER", "NA"), ("合計", "TOTAL", "NA")]

def main(inp, out):
    os.makedirs(out, exist_ok=True)
    # 1 FoF household stock (2026-03-31) with valuation adjustment; units 100 million JPY -> trillion JPY
    R = [r for r in C.rows(inp, "st", "Data/Extracted/sjfy.csv") if r["sector"] == "家計"]; d = {}
    for r in R: d.setdefault(r["item"], {}).setdefault((r["account_kind"], r["column_header"]), fl(r["value"]) if r["value"] != "" else None)
    g = lambda it, k, h: (d.get(it, {}).get((k, h)))
    tr = lambda v: None if v is None else v / 1e4
    tot = tr(g("合計", "STOCK", "資産(A)")); rows = []
    for it, cls, route in FOF_ITEMS:
        sa, sl = tr(g(it, "STOCK", "資産(A)")), tr(g(it, "STOCK", "負債(L)")); fa, fl_ = tr(g(it, "FINANCIAL_FLOW", "資産(A)")), tr(g(it, "FINANCIAL_FLOW", "負債(L)")); aa, al = tr(g(it, "ADJUSTMENT", "資産(A)")), tr(g(it, "ADJUSTMENT", "負債(L)"))
        rows.append((it, cls, route, sa, sl, fa, fl_, aa, al, None if sa is None else sa / tot, "FoF_FY2025_flow_and_2026-03-31_stock; OBSERVED; 1e8JPY->trn"))
    wr(out, "HH_FoF_Stock_Flow_Valuation.csv", ["item", "class", "route", "stock_asset_trn", "stock_liability_trn", "flow_asset_trn", "flow_liability_trn", "valuation_adj_asset_trn", "valuation_adj_liability_trn", "share_of_total_assets", "status"], rows)
    # 2 SNA household balance sheet CY2023/2024
    S = C.rows(inp, "st", "Data/Extracted/2024si4_jp.csv"); rows = [(r["period"], r["period_basis"], r["item"], fl(r["value"]) / 1e3, "SNA_CY_END; OBSERVED; 1e9JPY->trn") for r in S if r["value"] != ""]
    wr(out, "HH_SNA_Balance_Sheet.csv", ["period", "basis", "item", "value_trn", "status"], rows)
    # 3 SNA income / saving CY2024 and financial flows FY/CY 2024
    I = C.rows(inp, "st", "Data/Extracted/2024i5_jp.csv"); keys = ("2.4 ", "3.2 ", "4.1 ", "4.2 ", "（参考）貯蓄率", "1.4 ", "2.6 ", "2.1 ", "2.2 ")
    rows = [(r["period"], r["period_basis"], r["item"].replace("\u3000", " ").strip()[:60], fl(r["value"]) / (1e3 if "JPY_BILLION" == r["unit"] else 1.0), "SNA household account; OBSERVED") for r in I if r["period"] == "2024" and r["period_basis"] == "CY" and r["item"].startswith(keys)]
    wr(out, "HH_SNA_Income_Saving_2024.csv", ["period", "basis", "item", "value_trn_or_pct", "status"], rows)
    F = C.rows(inp, "st", "Data/Extracted/2024c4_jp.csv"); rows = [(r["period"], r["period_basis"], r["account_kind"], r["item"].replace("\u3000", " ").strip()[:40], fl(r["value"]) / 1e3, "SNA household financial account (transactions, not valuation); OBSERVED") for r in F if r["account_kind"] == "FINANCIAL_FLOW" and r["period"] == "2024" and r["value"] != ""]
    wr(out, "HH_SNA_Financial_Flows_2024.csv", ["period", "basis", "kind", "item", "value_trn", "status"], rows)
    # 4 model saving on fixed paths
    A = C.rows(inp, "w10", "Results/Annual.csv"); by = {c: sorted([r for r in A if r["case"] == c], key=lambda r: int(r["year"])) for c in CASES}
    rows = []; summ = []
    for c in CASES:
        sr = []
        for r in by[c]:
            dsp, con = fl(r["HH_disposable"]), fl(r["cash_delivery_household_consumption"])
            sv = None if con is None else dsp - con; rate = None if con is None else sv / dsp
            rows.append((c, int(r["year"]), dsp, con, sv, rate))
            if rate is not None: sr.append((rate, sv))
        summ.append((c, len(sr), min(x for x, _ in sr), sum(x for x, _ in sr) / len(sr), max(x for x, _ in sr), min(v for _, v in sr), sum(1 for _, v in sr if v < 0)))
    wr(out, "HH_Model_Saving_FixedPaths.csv", ["case", "year", "HH_disposable", "cash_delivery_consumption", "implied_saving_diagnostic", "implied_saving_rate"], rows)
    wr(out, "HH_Model_Saving_Summary.csv", ["case", "years_with_consumption", "min_rate", "mean_rate", "max_rate", "min_saving", "years_negative_saving"], summ)
    # 5 liquidity references (artificial floors are NOT derived from these)
    fb = {r[0]: r for r in csv.reader(open(os.path.join(out, "HH_FoF_Stock_Flow_Valuation.csv"), encoding="utf-8"))}
    cons = [fl(r["value"]) for r in I if r["period"] == "2024" and r["period_basis"] == "CY" and r["item"].startswith("4.1 ")][0] / 1e3
    dep = float(fb["現金・預金"][3]); liq = float(fb["流動性預金"][3]); loans = float(fb["貸出"][4])
    ref = [("FoF_deposits_2026-03-31", dep, "trn"), ("FoF_liquid_deposits", liq, "trn"), ("SNA_consumption_CY2024", cons, "trn"), ("deposits_in_months_of_consumption", dep / cons * 12, "months"), ("liquid_deposits_in_months_of_consumption", liq / cons * 12, "months"), ("FoF_household_loans_liability", loans, "trn"), ("loans_over_deposits", loans / dep, "ratio")]
    wr(out, "HH_Liquidity_Reference.csv", ["item", "value", "unit"], [(a, b, c_) + () for a, b, c_ in ref])
    # 6 artificial sensitivity of asset demand (common parameters, identical for all policies)
    base = dict(mu={"BOND": 0.015, "EQ": 0.07, "FOR": 0.08}, sigma={"BOND": 0.04, "EQ": 0.17, "FOR": 0.15}, rf=0.005, lam=2.0, share=1.0)
    scen = {"BASE": {}, "RET_EQ_UP": {"mu_EQ": 0.10}, "RET_EQ_DOWN": {"mu_EQ": 0.02}, "RISK_UP": {"risk_x": 1.5}, "SUPPLY_ZERO_EQ": {"sup_EQ": 0.0}, "FOREIGN_NO_BASIS": {}, "INCOME_X0.9": {"inc": 0.9}}
    rows = []
    for c in CASES:
        for r in by[c]:
            y = int(r["year"]); con = fl(r["cash_delivery_household_consumption"])
            if y not in (2041, 2055) or con is None: continue
            dsp = fl(r["HH_disposable"])
            for sn, p in scen.items():
                mu = dict(base["mu"]); mu["EQ"] = p.get("mu_EQ", mu["EQ"]); sg = {k: v * p.get("risk_x", 1.0) for k, v in base["sigma"].items()}
                fnd = H.household_funds(0.0, dsp * p.get("inc", 1.0), con, 0.0, 0.0); w = H.target_weights(H.asset_scores(mu, sg, base["rf"], base["lam"])); des = H.desired_purchases(fnd["investable"], w, base["share"])
                sup = {k: 1e9 for k in des}; sup["EQ"] = p.get("sup_EQ", 1e9); ex = H.execute(des, sup, {k: 1e9 for k in des}, fnd["investable"])
                fr = H.foreign_demand(des["FOR"], None, 0.0, None)   # no currency/settlement basis in fixed inputs
                exe = dict(ex["executed"]); exe["FOR"] = fr["executed"]; deposit_resid = fnd["investable"] - sum(exe.values())
                rows.append((c, y, sn, fnd["investable"], fnd["living_unpaid"], des["BOND"], des["EQ"], des["FOR"], exe["BOND"], exe["EQ"], exe["FOR"], fr["status"], deposit_resid, "ARTIFICIAL_SENSITIVITY_NOT_OBSERVED(common parameters for all policies; fixed-input flow view, not endogenous)"))
    wr(out, "Asset_Demand_Sensitivity.csv", ["case", "year", "scenario", "investable", "living_unpaid", "desired_BOND", "desired_EQ", "desired_FOR", "executed_BOND", "executed_EQ", "executed_FOR", "foreign_status", "deposit_residual", "label"], rows)
    # 7 double-count guard against fixed ROW acquisition by firms
    rows = []
    for c in CASES:
        for r in by[c]:
            iss = fl(r["ROW_issue"]); 
            if iss is None: continue
            cash = fl(r["ROW_nfc_cash_credit"]) or 0.0; firm_acq = iss  # cash purchase (cash credit) or in-kind exchange of claims: both absorb the issue
            rows.append((c, int(r["year"]), iss, cash, firm_acq, H.remaining_supply(iss, firm_acq), "FIRM_FIXED_ACQUISITION_" + ("CASH" if cash > 0 else "IN_KIND_EXCHANGE")))
    wr(out, "Double_Count_Guard_ROW_Supply.csv", ["case", "year", "row_issue", "nfc_cash_credit", "firm_fixed_acquisition", "remaining_supply_for_households", "control"], rows)
    # 8 scope reference
    D = C.rows(inp, "cf", "Results/Domestic_Holder_Observable.csv"); S2 = C.rows(inp, "cf", "Results/Scope_Audit.csv")
    ref = [("holder_currency_table", r["holder"] + "/" + r["currency"] + "/" + r["side"], r["value_trn"], r["status"]) for r in D if r["holder"] == "others" and r["side"] == "assets"] + [("scope_audit", r["item"], r["value_trn"], r["note"]) for r in S2]
    ref.append(("household_holder_note", "households not separable in BOJ currency table ('others' includes households, insurers, pensions)", "", "UNID: no household-specific currency split"))
    wr(out, "Scope_Reference.csv", ["kind", "item", "value", "note"], ref)
    cand = [("H1_FUNDS_THEN_ALLOCATION", "debt service(contract) -> living -> floor -> investable; allocation only from investable", "separates living/contract from investable funds", "LIMITED_OFF_DEFAULT_NOT_ADOPTED"),
            ("H2_SCORE_WEIGHTS", "weights from excess return minus risk penalty (artificial lambda, share); observed composition reference only", "demand candidate; coefficients artificial", "LIMITED_OFF_DEFAULT_NOT_ADOPTED"),
            ("H3_FORCE_OBSERVED_COMPOSITION", "force FoF shares", "forbidden: observed composition is reference", "FORBIDDEN"),
            ("H4_FOREIGN_EXECUTION", "execute foreign asset purchases", "no currency, supply or settlement basis", "LIMITED_STOP_DEMAND_ONLY"),
            ("H5_INSURANCE_PENSION_AS_CASH", "use insurance/pension claims as free cash", "forbidden", "FORBIDDEN"),
            ("H6_RESIDUAL_DEPOSIT_PLUG", "fill residual with deposits/credit", "fictitious funds", "FORBIDDEN")]
    wr(out, "Candidate_Evaluation.csv", ["candidate", "basis", "effect", "status"], cand)
    un = [("household_opening_balance_sheet_in_model", "not exported by the fixed Work (HH_disposable only)"), ("household_debt_service_and_principal_repayment", "FoF liability stock only; no contract schedule"), ("household_expected_return_and_risk", "uncalibrated; artificial sensitivity only"), ("household_foreign_asset_currency_supply_settlement", "no basis; demand only"), ("look_through_of_investment_trusts_and_insurance_to_foreign_assets", "not observed"), ("scope_gap_FoF_FY_vs_SNA_CY", "FoF household (2026-03-31) vs SNA household incl. sole proprietors (CY2024) differ in date and scope")]
    dres = sum(float(fb[k][3]) for k in ("現金", "流動性預金", "定期性預金", "外貨預金")) - dep
    eres = float(fb["上場株式"][3]) + float(fb["非上場株式"][3]) + float(fb["投資信託受益証券"][3]) - float(fb["株式等・投資信託受益証券"][3])
    un_extra = [("deposit_components_residual", "named components minus total = %r trn; other deposit types not itemised in the extracted rows" % dres), ("equity_components_residual", "named components minus total = %r trn; other equity (e.g. non-listed categories) not itemised" % eres)]
    wr(out, "Unidentified.csv", ["item", "status"], [(a, b + " | UNIDENTIFIED_KEPT_AS_NONE") for a, b in un] + [(a, b + " | UNIDENTIFIED_KEPT_AS_NONE_NOT_PLUGGED") for a, b in un_extra])
    wr(out, "Correction_Notice.csv", ["item", "value"], [("carry_correction", "1.93 -> 1.93e-14 maintained (truncation misreading of scientific notation)")])

if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
