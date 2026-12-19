"""Build the machine-readable baseline intake (Work schema spe-agent-baseline-v1) and the source/conversion/unidentified ledgers.
Usage: python3 -I make_baseline.py <Work Extracted dir> <delivery dir>   (requires Data/Observed_Parameter_Trace.csv, Opening_Balance_Sheet_BOJ2026Q1.csv, Opening_Build_Trace.csv, Results/Scenario_Annual_All.csv)"""
import sys, json, math, pandas as pd
EX, OUT = sys.argv[1:3]; D, RS = f"{OUT}/Data", f"{OUT}/Results"
tr = pd.read_csv(f"{D}/Observed_Parameter_Trace.csv"); op = pd.read_csv(f"{D}/Opening_Balance_Sheet_BOJ2026Q1.csv"); ot = pd.read_csv(f"{D}/Opening_Build_Trace.csv")
SEC = {"gdp": "ECONOMY", "gni": "ECONOMY", "HH": "HH", "NFC": "NFC", "FIN": "FIN", "GG": "GOV", "NPISH": "NPISH", "ROW": "ROW"}
obs = []
for _, r in tr.iterrows():
    pre = r.key.split("_")[0]; side = "PAYMENT" if r.key.endswith("_pay") else "RECEIPT" if r.key.endswith("_rec") else "BALANCE"
    obs.append(dict(sector=SEC[pre], item=r.key, period="FY2024", timing="FLOW", side=side, unit="JPY_TRN_NOMINAL",
        definition=f"{r['item'].strip()} | SNA FY2024 (April 2024-March 2025), nominal, as printed in the original table (net/gross as in the label; CFC separate)", source_ref=f"{r.raw_file}!{r.sheet}!{r.cell}", value=float(r.value_trn), status="OBSERVED"))
MISSING = [("ECONOMY", "full_instrument_by_counterparty_matrix", "BOJ flow-of-funds bilateral matrix not retrieved in the Work extraction"), ("FIN", "institution_reserve_assets", "reserve assets by institution not retrieved"),
           ("GOV", "compensation_of_employees_by_payer_GG", "payer-sector split of compensation not in the extracted tables"), ("NPISH", "compensation_of_employees_by_payer_NPISH", "same"),
           ("ECONOMY", "scheme_level_pension_entitlement_adjustment", "only the household-sector aggregate (-0.866) is extracted"), ("SS", "fund_balances_by_scheme", "scheme-level reserve and legal drawdown conditions not confirmed")]
for s, i, why in MISSING: obs.append(dict(sector=s, item=i, period="FY2024", timing="FLOW", side="BALANCE", unit="JPY_TRN_NOMINAL", definition=i, source_ref="not_retrieved", value=None, status="MISSING", missing_reason=why))
opn = []
for _, r in op.iterrows():
    st = {"OBSERVED_PRIMARY": "OBSERVED", "DERIVED_CLASSIFICATION": "DERIVED", "MODEL_FIXED": "DIAGNOSTIC"}[r.status]
    opn.append(dict(sector=r.sector, item=f"{r.instrument}", period="2026", timing="OPEN", side="ASSET" if r.side == "A" else "LIABILITY", unit="JPY_TRN_NOMINAL",
        definition=f"{r.instrument} stock, financial accounts 2026-03 end used as 2026 opening (no rescaling, no revaluation); {r.note if isinstance(r.note, str) else ''}".strip(), source_ref=r.source_id, value=float(r.value_trn), status=st))
A = pd.read_csv(f"{RS}/Scenario_Annual_All.csv"); f = A[(A.scenario.str.startswith("I4")) & (A.year == 2026)].iloc[0]
flw = []
for c, dfn in (("gdp_nominal", "nominal GDP (fixed B12-12 path)"), ("comp_total", "compensation of employees (income-formation model; wages + employer contributions)"), ("os_hh", "HH net operating surplus/mixed income incl. imputed rent"), ("os_nfc", "NFC net operating surplus"), ("os_fin", "FIN net operating surplus"),
               ("cfc_model_nominal", "consumption of fixed capital, model (B11 delta 0.0779 x K); differs from SNA CFC"), ("ss_cash", "SS cash benefits (observed cash share applied)"), ("ss_inkind_market", "SS in-kind benefits purchased from market producers"), ("ss_inkind_nonmarket", "SS in-kind non-market provision (not a cash flow; unidentified payee)")):
    flw.append(dict(sector="ECONOMY" if c in ("gdp_nominal", "cfc_model_nominal") else c.split("_")[1].upper() if c.startswith("os_") else "HH" if c == "comp_total" else "SS", item=c, period="2026", timing="FLOW", side="RECEIPT", unit="JPY_TRN_NOMINAL", definition=dfn, source_ref="Code/run_income.py scenario I4, year 2026 (anchor year; formation 0)", value=float(f[c]), status="DERIVED"))
doc = dict(schema="spe-agent-baseline-v1", model_year=2026, producer="Claude income-formation build", observed_accounts=obs, opening_2026=opn, flows_2026=flw)
json.dump(doc, open(f"{D}/Baseline_Intake_2026.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# validate with a verbatim port of the Work validator (Code/Connect.py: load_baseline)
unique = set()
for section in ("observed_accounts", "opening_2026", "flows_2026"):
    for r in doc[section]:
        key = tuple(r[k] for k in ("sector", "item", "period", "timing", "side"))
        assert all(isinstance(k, str) and k.strip() for k in (*key, r["source_ref"], r["definition"])); assert (section, key) not in unique and r["unit"] in ("JPY_TRN_NOMINAL", "JPY_TRN_REAL_2026"); unique.add((section, key))
        exp = {"opening_2026": ("2026", "OPEN"), "flows_2026": ("2026", "FLOW")}
        assert section not in exp or (r["period"], r["timing"]) == exp[section]; assert r["status"] in ("OBSERVED", "DERIVED", "MISSING", "DIAGNOSTIC")
        if r["status"] == "MISSING": assert r["value"] is None and r.get("missing_reason")
        else: assert type(r["value"]) in (int, float) and math.isfinite(r["value"])
print("baseline intake validated:", {k: len(doc[k]) for k in ("observed_accounts", "opening_2026", "flows_2026")})
# ledgers
src = pd.read_csv(f"{OUT}/Data/Source_Ledger_Work_Reference.csv") if False else None
conv = [("NFC deposits (cash)", "BOJ sjlong 2026-03 end STOCK, JPY 100 million", "/1e4 -> trillion; used as 2026 opening without rescaling", "OBSERVED value 367.9669"), ("NFC loans", "BOJ sjlong 2026-03 end STOCK", "/1e4; booked as LOAN liability", "OBSERVED value 592.1435"),
        ("HH deposits/liabilities/insurance-pension", "BOJ sjlong 2026-03 end", "/1e4; HH liabilities total booked as LOAN", "OBSERVED"), ("HH OTHER, NFC OTHER", "total financial assets minus DEP (and FUND)", "classification residual of observed totals, no revaluation", "DERIVED"),
        ("GOV/SS opening", "B12-12 fixed fiscal openings", "kept (instrument composition not in fixed model)", "MODEL_FIXED"), ("FY2024 flows -> model-year ratios", "SNA FY2024 originals", "ratio to FY2024 GDP 642.41 x model nominal GDP (k = GDP_t/642.41), not a forecast of any item", "ASSUMPTION"),
        ("HH primary income P_t", "fixed b5_wage_bill (0.6 x GDP 2026)", "interpreted as HH net primary income (observed 0.590 of GDP) and decomposed by observed composition", "HYPOTHESIS H1 (tested in Results/Double_Count_Test_Old_Share.csv)"),
        ("CFC by sector", "SNA CFC shares applied to model CFC (0.0779 K)", "model CFC ~22% of GDP vs SNA 27.2%; difference kept, anchor not changed", "DEFINITION DIFFERENCE"), ("GFCF by sector", "SNA GFCF shares applied to fixed realised formation", "model formation share differs from SNA (21.6% vs 27.8% of GDP)", "ASSUMPTION"),
        ("cash/in-kind share", "GG benefits paid: cash 74.53 / in-kind 77.15", "cash share 0.4915; in-kind market purchases share = HH in-kind market 55.79 / GG in-kind paid", "ASSUMPTION"), ("property income & other transfers", "SNA sector tables", "settled via clearing account CLR; bilateral matrix not available", "UNIDENTIFIED COUNTERPARTY")]
pd.DataFrame(conv, columns=["item", "source", "conversion", "status"]).to_csv(f"{D}/Source_Conversion_Ledger.csv", index=False)
uni = [("UNID", "demand_remainder_unidentified", "fixed demand path minus (HH+NPISH consumption + realised formation + non-cash GG/NPISH CFC): government consumption, net exports, inventories are not separately paid", "reported annually in Results/Unidentified_Items_Annual.csv"),
       ("UNID", "gov_expenditure_unclassified_payee", "fixed GG primary expenditure minus SS benefits, public GFCF and subsidies", "reported"), ("UNID", "ss_inkind_nonmarket_provision_unclassified", "non-market in-kind provision has no cash payee", "reported"),
       ("UNID", "imputed_contribution_unclassified_payer", "imputed social contributions (2.2 trn in 2026) with no identified payer", "reported"), ("UNID", "other_revenue_unclassified_payer", "GG revenue other than tax and contributions", "reported"),
       ("CLR", "property_income / other_current_transfers", "bilateral counterparties unavailable; CLR net lending shown, not allocated", "reported"), ("ECONOMY", "pension_entitlement_adjustment", "scheme-level not extracted; model cash basis excludes it", "not modelled"),
       ("ECONOMY", "statistical_discrepancy", "FY2024 6.43 trn kept observed; not allocated", "not modelled"), ("SS", "legal_drawdown_conditions", "unconfirmed; drawdown scenario is diagnostic", "diagnostic only")]
pd.DataFrame(uni, columns=["account", "item", "why_unidentified", "treatment"]).to_csv(f"{D}/Unidentified_Ledger.csv", index=False)
pd.DataFrame(obs).drop(columns=["definition"]).to_csv(f"{D}/Observed_Baseline_Accounts_FY2024.csv", index=False)
