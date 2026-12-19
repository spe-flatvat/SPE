"""Mapping / evidence / unidentified-ledger / scheme-flow / dependency tables. Usage: python3 -I -B make_tables.py <Work ON dir> <Work delivery root> <Extracted dir> <Data> <Results>"""
import sys, hashlib, json, os
import pandas as pd, numpy as np
sys.dont_write_bytecode = True
ON, WROOT, EXT, DATA, RES = sys.argv[1:6]
L0 = pd.read_csv(f"{RES}/Agent_Ledger_S0_work_replay.csv"); L4 = pd.read_csv(f"{RES}/Agent_Ledger_S4_integrated.csv")
def amt(item, y, col="accrual_trn", payer=None, payee=None, L=L0):
    d = L[(L.year == y) & (L.item.str.startswith(item))]
    if payer: d = d[d.payer == payer]
    if payee: d = d[d.payee == payee]
    return float(d[col].sum())
rows = []
def M(fiscal_item, payer, payee, funding, cash, consol, work_item, obs, status, note, fp=None, fq=None, LL=None):
    r = dict(fiscal_item=fiscal_item, payer=payer, payee=payee, funding_source=funding, cash_or_noncash=cash, consolidation=consol, work_transaction_item=work_item,
             observed_fy2024_evidence=obs, status=status, note=note)
    for y in (2026, 2027, 2055): r[f"accrual_{y}_trn"] = amt(work_item, y, payer=fp, payee=fq, L=(LL if LL is not None else L0)) if work_item and not work_item.startswith(("-", "(")) else np.nan
    rows.append(r)
M("Tax: consumption tax (VAT) + product taxes", "NFC(producers)", "GOV", "producer cash receipts", "cash", "GG revenue; central/local split not modelled", "consumption_tax", "2024s6_jp.csv DV? (1.生産物に課される税 40.38 trn; VAT 31.94)", "IDENTIFIED", "payer is the legal remitter (producer); burden on HH is via price")
M("Tax: other production taxes", "NFC", "GOV", "producer cash", "cash", "GG revenue", "other_production_tax", "2024s6_jp.csv (2)生産に課されるその他の税 15.70 trn", "IDENTIFIED", "")
M("Tax: income & wealth taxes (HH)", "HH", "GOV", "HH deposits", "cash", "GG revenue", "income_tax", "2024s6_jp.csv 8.所得・富等に課される経常税 70.44 trn (HH+corp not split here)", "PARTIAL", "HH/corp split fixed by Work; capital taxes (3.55 trn) inside")
M("Tax: corporate income tax", "NFC / FIN", "GOV", "corporate deposits", "cash", "GG revenue", "corporate_tax", "2024s6_jp.csv (1)所得に課される税 59.57 trn", "IDENTIFIED", "")
M("Social contributions: employer actual", "NFC", "SS (scheme split S2)", "employer deposits", "cash", "SS revenue; scheme shares from MHLW R06-syukei2", "employer_contribution", "2024s6_jp.csv a.雇主の現実社会負担 38.04 trn; R06-14 employers 39.37 trn", "IDENTIFIED", "scheme allocation by observed contribution shares (S2)")
M("Social contributions: household actual", "HH", "SS (scheme split S2)", "HH deposits", "cash", "SS revenue", "household_contribution", "2024s6_jp.csv b.家計の現実社会負担 43.49 trn; R06-14 insured 43.68 trn", "IDENTIFIED", "")
M("Social contributions: imputed (unclassified payer)", "UNID", "SS", "none (imputed)", "NONCASH", "imputed: offsets in SNA by imputed non-pension benefits (2.17 trn)", "imputed_contribution_unclassified_payer", "2024s6_jp.csv (2)帰属社会負担 2.17 trn", "IDENTIFIED_AS_NONCASH", "S1 removes it from cash settlement and books it on a non-cash memo ledger; SS cash is lowered accordingly")
M("Cash social benefits (pensions, family, unemployment)", "SS (PEN/OTH)", "HH", "scheme receipts; own reserve only in scenario S4b", "cash", "SS outlay; HH income", "ss_cash_benefits", "2024s6_jp.csv (1)現金による社会保障給付 62.20 trn; R06-31 pensions 56.52 trn", "IDENTIFIED", "pension/other split by R06-syukei2 benefits (PEN 93.2%)")
M("In-kind social benefits: market purchases (medical, LTC)", "SS (MED/LTC)", "NFC (+import content to ROW)", "scheme receipts", "cash", "SS outlay; provider revenue; not HH income", "ss_inkind_market_purchases", "2024s6_jp.csv ｂ.現物社会移転（市場産出の購入）55.79 trn", "IDENTIFIED", "MED 78.5% / LTC 21.5% (R06-syukei2)")
M("In-kind social benefits: non-market provision", "SS (OTH)", "NFC producer aggregate (+import content)", "scheme receipts / public funds", "cash (production cost routing)", "must not be demand twice: provision cost already in government/NPISH production", "ss_inkind_nonmarket_provision_via_producer_aggregate", "2024s6_jp.csv ａ.現物社会移転（非市場産出）21.36 trn", "PARTIAL", "route via producer aggregate kept (Work); OTH scheme absorbs it")
M("Government purchases of goods, services and staff (incl. wages)", "GOV", "NFC producer aggregate (+import content to ROW)", "GOV deposits (tax + issuance)", "cash", "GG consumption of purchased goods; wage part is also HH income through NFC wage -> no second demand", "gov_goods_services_and_staff_via_producer_aggregate", "GG compensation of employees: NOT found in extracted tables (2024a4/a1/s6 contain no GG comp row)", "PARTIAL_UNIDENTIFIED_SPLIT", "direct GOV->HH wage route needs GG compensation (statistics not in fixed set); kept via producer aggregate to avoid double demand")
M("Public investment (GFCF)", "GOV", "NFC (+import content to ROW)", "GOV deposits", "cash", "GG GFCF 24.54 trn (2024s6 DV?)", "capex_purchase", "2024s6_jp.csv ２２．総固定資本形成 24.54 trn", "IDENTIFIED", "", fp="GOV")
M("Production subsidies", "GOV", "NFC", "GOV deposits", "cash", "GG outlay", "production_subsidies", "2024s6_jp.csv ２．（控除）補助金 7.07 trn", "IDENTIFIED", "")
M("Intra-government transfer central/local -> SS", "GOV", "SS", "GOV deposits", "cash", "CONSOLIDATED AWAY in GG primary expenditure (Fiscal_Agent_Reconciliation: sum of scopes - GG = intra transfers)", "gov_to_ss_transfer", "2024s6_jp.csv (2)一般政府内の経常移転 76.95 trn; R06-14 public cost 58.41 trn", "IDENTIFIED", "allocated to schemes by observed public-fund shares (S2)")
M("Social assistance cash benefits (non-SS)", "GOV", "HH", "GOV deposits", "cash", "GG outlay", "gov_social_assistance_cash_identified", "2024s6_jp.csv DV47 10.16 trn", "IDENTIFIED_PARTIAL (S1)", "carved out of the unidentified GOV outlay (GDP-scaled, uncalibrated)", LL=L4)
M("Current transfers abroad (international cooperation)", "GOV", "ROW", "GOV deposits", "cash", "GG outlay", "gov_current_transfer_abroad_identified", "2024s6_jp.csv DV51 0.51 trn + DV76 capital 0.23 trn", "IDENTIFIED_PARTIAL (S1)", "", LL=L4)
M("Other transfers n.e.c., capital transfers to residents, residual outlays", "GOV", "UNID", "GOV deposits", "cash", "GG outlay; recipient NOT identified", "gov_other_outlay_not_purchase_unidentified_payee", "2024s6_jp.csv DV52 10.94 trn n.e.c.; capital transfers to residents 4.62 trn (recipient sectors unknown)", "UNIDENTIFIED", "stays in UNID; stock accumulates (see Unidentified_Ledger.csv); 2026 anchor-year uses item gov_expenditure_unclassified_payee (114.96 trn)")
M("Property income: government interest paid", "GOV / SS", "FIN", "GOV deposits (incl. issuance)", "cash", "GG interest; PB vs financing: interest is below the PB line", "gg_interest_paid", "2024s6_jp.csv (1)利子 支払 8.13 trn", "IDENTIFIED", "")
M("Property income: government interest received", "FIN", "GOV / SS", "FIN (issuer)", "cash", "GG receipt", "gg_interest_received", "2024s6_jp.csv (1)利子 受取 8.82 trn", "IDENTIFIED", "SS share allocated by capital-income shares (PEN 81.5%)")
M("Property income: private sector (dividends, interest, rent) and foreign", "CLR pool", "HH/NFC/FIN/NPISH/ROW", "pool receipts", "cash", "CLR is a closure pool: bilateral counterparties not identified", "property_income_received", "2024ffm2_jp.csv item 2 (HH 32.26 trn; NPISH 0.65 trn)", "UNIDENTIFIED_BILATERAL (pooled)", "amount = CLR->sectors only (property income received); discrepancy booked as non-payable closure residual (S1)", fp="CLR")
M("Exports of goods and services / imports content", "ROW <-> NFC", "-", "ROW receipts + BOP financial account", "cash", "BOP: CA surplus financed by FIN foreign claims (S1)", "exports", "BOP financial account = net foreign claim accumulation (assumption, not calibrated to NIIP)", "IDENTIFIED (BOP conduit assumption)", "2026 anchor year has no export line in the Work ledger (demand remainder instead)")
M("Government bond issuance / redemption (financing)", "GOV <-> FIN", "-", "fiscal kernel financing flow", "financing (not income, not demand)", "financing flow carried into funding = opening deposit + financing", "(financing flow; Data/Financing_Flows_Derived.csv)", "Kernel_ON_Fiscal net_issuance / uncovered_need", "IDENTIFIED", "repayment of payables is NOT financing and NOT income")
M("Arrears repayment (this work)", "debtor", "creditor", "debtor deposits above floor, FIFO (uncalibrated priority)", "cash settlement of existing debt", "excluded from claims/income/GDP demand", "-", "-", "NEW", "Repayment_Lines_*.csv")
pd.DataFrame(rows).to_csv(f"{DATA}/Fiscal_Item_to_Agent_Transaction_Mapping.csv", index=False, float_format="%.6f")

# Unidentified ledger by year (S0 vs S1)
S0 = pd.read_csv(f"{RES}/Stage_Annual_S0_work_replay.csv").set_index("year"); S1 = pd.read_csv(f"{RES}/Stage_Annual_S1_counterparty_closure_identification.csv").set_index("year")
L1 = pd.read_csv(f"{RES}/Agent_Ledger_S4_integrated.csv")
u = []
for y in S0.index:
    g0 = L0[(L0.year == y) & (L0.payer == "GOV") & (L0.payee == "UNID")].accrual_trn.sum()
    ident = L1[(L1.year == y) & L1.item.str.endswith("_identified")].accrual_trn.sum()
    u.append(dict(year=y, gov_to_unid_accrual_S0=g0, identified_in_S1=ident, remaining_unidentified_gov_payment=g0 - ident,
                  unid_deposit_close_S0=S0.loc[y, "dep_UNID"], unid_deposit_close_S1=S1.loc[y, "dep_UNID"],
                  clr_discrepancy_memo_S1=S1.loc[y, "memo_closure_residual"], bop_ca_financed_S1=S1.loc[y, "bop_ca_financed"],
                  unid_anchor_year_demand_remainder_unpaid_S0=L0[(L0.year == y) & (L0.payer == "UNID") & (L0.item == "demand_remainder_unidentified")].eval("accrual_trn-paid_trn").sum()))
pd.DataFrame(u).to_csv(f"{RES}/Unidentified_Ledger.csv", index=False, float_format="%.8f")

# scheme-level flow ledger (S4), long format
x = L1[L1.payer.str.startswith("SS_") | L1.payee.str.startswith("SS_")].copy(); x["scheme"] = np.where(x.payer.str.startswith("SS_"), x.payer, x.payee)
x["direction"] = np.where(x.payer.str.startswith("SS_"), "outflow", "inflow")
x.groupby(["year", "scheme", "direction", "item"])[["accrual_trn", "paid_trn"]].sum().reset_index().to_csv(f"{RES}/SS_Scheme_Flow_Ledger_S4.csv", index=False, float_format="%.8f")

# medical flow mapping (2026, 2027, 2055 from S4)
mc = pd.read_csv(f"{ON}/Medical_Claims.csv").set_index("year")
med = []
for y in (2026, 2027, 2055):
    m = L1[(L1.year == y)]
    med.append(dict(year=y, medical_bill_trn=mc.loc[y, "baseline_medical_bill_trn"], patient_burden_model_trn=mc.loc[y, "baseline_patient_model_trn"],
        patient_burden_observed2024_trn=mc.loc[y, "baseline_patient_observed_2024_trn"], insurer_and_public_model_trn=mc.loc[y, "baseline_insurance_and_public_model_trn"],
        scheme_MED_inkind_market_accrual=m[(m.payer == "SS_MED") & m.item.str.startswith("ss_inkind_market")].accrual_trn.sum(),
        scheme_MED_inkind_market_paid=m[(m.payer == "SS_MED") & m.item.str.startswith("ss_inkind_market")].paid_trn.sum(),
        scheme_MED_contributions=m[(m.payee == "SS_MED") & m.item.str.contains("contribution")].accrual_trn.sum(),
        scheme_MED_public_funds=m[(m.payee == "SS_MED") & (m.item == "gov_to_ss_transfer")].accrual_trn.sum(),
        provider_receipts_NFC_from_MED=m[(m.payer == "SS_MED") & (m.payee == "NFC")].paid_trn.sum(),
        note="Work medical bill (Medical_Claims.csv) is not re-derived; scheme-level MED in-kind market purchases are the cash route; patient burden is HH consumption (not SS)"))
pd.DataFrame(med).to_csv(f"{RES}/Medical_Flow_Mapping.csv", index=False, float_format="%.6f")

# Financing flows derived
import sys as _s; _s.path.insert(0, __file__.rsplit("/", 1)[0])
from inputs import load_work
W = load_work(ON)
ff = [dict(year=y, sector=s, financing_flow_trn=v) for y in W["years"] for s, v in W["fin"][y].items()]
pd.DataFrame(ff).to_csv(f"{DATA}/Financing_Flows_Derived.csv", index=False, float_format="%.12g")
pd.DataFrame([dict(sector=s, opening_deposit_2026_trn=v) for s, v in W["opening"].items()]).to_csv(f"{DATA}/Opening_Deposits_Derived.csv", index=False, float_format="%.12g")

# fixed dependencies with real hashes
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
deps = []
for f in ("Transactions.csv", "Balance_Sheets.csv", "Bilateral_Arrears.csv", "Kernel_ON_Fiscal.csv", "Kernel_ON_Annual.csv", "Medical_Claims.csv"):
    deps.append(dict(role="Work M21 agent-ON fixed result (commit bfa7394ad572c3caf758cf5e01e5dd15619fbcab)", path=f"handoff/chatgpt-native-agent-bidirectional-continuation-20261220/Results/ON/{f}", sha256=sha(f"{ON}/{f}"), bytes=os.path.getsize(f"{ON}/{f}")))
for f in ("R06-syukei2.csv", "R06-14.csv", "R06-31.csv", "MHLW_001618016.csv", "2024s6_jp.csv", "2024a1_jp.csv", "2024ffm2_jp.csv"):
    p = f"{EXT}/{f}"
    if os.path.exists(p): deps.append(dict(role="Work primary statistics (commit 6d68061c)", path=f"handoff/chatgpt-primary-statistics-acquisition-20261219/Data/Extracted/{f}", sha256=sha(p), bytes=os.path.getsize(p)))
pd.DataFrame(deps).to_csv(f"{DATA}/Fixed_Dependencies.csv", index=False)
print(len(rows), "mapping rows;", len(deps), "dependencies")
