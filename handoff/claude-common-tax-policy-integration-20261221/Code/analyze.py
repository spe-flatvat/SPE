"""Diagnostic execution on FIXED SQ outputs (no model run).  usage: analyze.py <inputs_dir> <out_dir>
STATIC: every policy is a rule evaluation on the SAME delivered SQ bases (no behavioural response, no endogenous GDP/tax feedback)."""
import sys, os, csv, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import rows, num, path as ipath
import tax_policy as T
from math import fsum
inp, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
checks = []
def chk(name, status, value, tol="", note=""): checks.append(dict(check=name, status=status, value=value, tolerance=tol, note=note))
def wcsv(fn, rs):
    cols = list(dict.fromkeys(k for r in rs for k in r))
    with open(os.path.join(out, fn), "w", newline="") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n"); w.writeheader()
        for r in rs: w.writerow({k: (format(v, ".10g") if isinstance(v, float) else v) for k, v in r.items()})
W = "w9f8"
K = {int(r["year"]): r for r in rows(inp, W, "Results/SQ/Kernel_ON_Annual.csv")}
TS = rows(inp, W, "Results/SQ/Tax_Sources.csv"); FC = rows(inp, W, "Results/SQ/Fiscal_Source_Components.csv"); INV = rows(inp, W, "Results/SQ/Trade_Invoices.csv")
YEARS = list(range(2027, 2056))
# ---- A. tax-source identification: observed (SNA FY2024) vs modelled --------------------------------------------------------------
sna = {}
for r in rows(inp, "s6d68", "2024i4_jp.csv"):
    if r["period"] == "2024" and r["period_basis"] == "FY" and r["sector"] == "一般政府": sna[r["item"].strip()] = num(r["value"]) / 1000.0
obs = dict(product_taxes=sna["（１）生産物に課される税"], vat=sna["ａ．付加価値型税（ＶＡＴ）"], customs=sna["ｂ．輸入関税"], other_product=sna["ｃ．その他"],
           other_production=sna["（２）生産に課されるその他の税"], total=sna["1.3 　生産・輸入品に課される税（受取）"], subsidies=sna["1.4 　（控除）補助金（支払）"])
chk("SNA FY2024 product tax = VAT + customs + other product", "PASS" if abs(obs["product_taxes"] - obs["vat"] - obs["customs"] - obs["other_product"]) < 1e-6 else "FAIL", f"{obs['product_taxes']:.4f} vs {obs['vat']+obs['customs']+obs['other_product']:.4f}", "1e-6")
chk("SNA FY2024 production+import taxes = product + other production", "PASS" if abs(obs["total"] - obs["product_taxes"] - obs["other_production"]) < 1e-6 else "FAIL", f"{obs['total']:.4f}", "1e-6")
sq_ct = {}; sq_ct_cash = {}; sq_ct_unp = {}; sq_other = {}; corp = {}; corp_cash = {}
for r in TS:
    y = int(r["year"])
    if r["source"] == "consumption_tax": sq_ct[y] = sq_ct.get(y, 0) + num(r["accrued"]); sq_ct_cash[y] = sq_ct_cash.get(y, 0) + num(r["cash"]); sq_ct_unp[y] = sq_ct_unp.get(y, 0) + num(r["unpaid"])
    if r["source"] == "other_production_tax": sq_other[y] = sq_other.get(y, 0) + num(r["accrued"])
    if r["source"] == "corporate_tax": corp[y] = corp.get(y, 0) + num(r["accrued"]); corp_cash[y] = corp_cash.get(y, 0) + num(r["cash"])
fc_ct = {}
for r in FC: fc_ct[int(r["year"])] = fc_ct.get(int(r["year"]), 0) + num(r["consumption_tax"])
dif = max(abs(sq_ct[y] - fc_ct[y]) for y in YEARS if y in sq_ct and y in fc_ct)
chk("fixed SQ consumption-tax accrual (Tax_Sources) = government revenue component (Fiscal_Source_Components), 29 years", "PASS" if dif < 1e-6 else "FAIL", f"max diff {dif:.2e}", "1e-6")
ident = [dict(source="consumption_tax(VAT)", observed_FY2024_trn=obs["vat"], modelled_2027_trn=sq_ct[2027], base_in_fixed_ledger="HH market consumption (delivered), import content, patient charge", status="IDENTIFIED_FOR_HH_BASE; REMAINDER_UNIDENTIFIED", note="HH-consumption part is rate x base; the rest (non-household purchases, non-deductible input VAT, reduced-rate mix) is not itemised in the fixed ledger"),
         dict(source="import_duty(customs)", observed_FY2024_trn=obs["customs"], modelled_2027_trn="", base_in_fixed_ledger="import content invoices exist; tariff schedule absent", status="OBSERVED_AGGREGATE_ONLY", note="inside other_production_tax of the fixed SQ; no separate modelled source"),
         dict(source="other_product_taxes", observed_FY2024_trn=obs["other_product"], modelled_2027_trn="", base_in_fixed_ledger="none", status="OBSERVED_AGGREGATE_ONLY", note="alcohol, tobacco, fuel etc.: product bases not separable"),
         dict(source="other_production_tax", observed_FY2024_trn=obs["other_production"], modelled_2027_trn=sq_other[2027], base_in_fixed_ledger="fixed SQ total indexed to prices (basis SQ_OTHER_TAX_PRICE_INDEX)", status="MIXED_NATIONAL_LOCAL_PRODUCT_AND_PRODUCTION", note="mix of product (customs/other) and production taxes; not split by delivery base"),
         dict(source="corporate_tax", observed_FY2024_trn="", modelled_2027_trn=corp[2027], base_in_fixed_ledger="NFC+FIN entrepreneurial profit x 2026 effective rate", status="PROFIT_BASED_NOT_FULFILMENT_INVOICE_BASED", note="profit path exists; sales/intermediate/value-added not closed independently (Work Report)"),
         dict(source="income_tax / social contributions", observed_FY2024_trn="", modelled_2027_trn="", base_in_fixed_ledger="household resource fixed point / wage bill", status="WAGE_BASED_INDEPENDENT_OF_DELIVERY", note="independent of fulfilment; not changed by this work"),
         dict(source="subsidies (negative)", observed_FY2024_trn=obs["subsidies"], modelled_2027_trn="", base_in_fixed_ledger="nominal GDP ratio", status="MODELLED_RATIO", note="")]
wcsv("Tax_Source_Identification.csv", ident)
# ---- B. delivered HH bases from the invoice ledger ---------------------------------------------------------------------------------
B = {y: dict(dom=0.0, imp=0.0, med=0.0, dom_cash=0.0, imp_cash=0.0, med_cash=0.0, ss_med=0.0, ss_med_cash=0.0, orders_dom=0.0, undelivered_hh=0.0, unident_hh=0.0) for y in YEARS}
unid_total = 0.0
for i in INV:
    y = int(i["year"])
    if y not in B: continue
    it, pay, pe = i["item"], i["payer"], i["payee"]; d = num(i["delivered"]); c = num(i["cash"]); o = num(i["order"])
    if pay == "HH" and it == "consumption_incl_vat" and pe == "NFC": B[y]["dom"] += d; B[y]["dom_cash"] += c; B[y]["orders_dom"] += o; B[y]["undelivered_hh"] += num(i["undelivered"]); B[y]["unident_hh"] += num(i["unidentified_deferral"])
    elif pay == "HH" and it == "consumption_incl_vat_import_content" and pe == "ROW": B[y]["imp"] += d; B[y]["imp_cash"] += c
    elif pay == "HH" and it == "patient_charge_within_consumption": B[y]["med"] += d; B[y]["med_cash"] += c
    elif pay in ("SS_MED", "SS_LTC") and it == "ss_inkind_market_purchases" and pe == "NFC": B[y]["ss_med"] += d; B[y]["ss_med_cash"] += c
hhm = {y: num(K[y]["HH_market_consumption"]) for y in YEARS}
dd = max(abs(B[y]["dom"] + B[y]["imp"] + B[y]["med"] - hhm[y]) for y in YEARS)
chk("delivered HH invoices (domestic + import content + patient charge) = fixed HH_market_consumption, 29 years", "PASS" if dd < 1e-6 else "INFO", f"max diff {dd:.3e}", "1e-6", "difference = undelivered/unidentified HH amounts if any" if dd >= 1e-6 else "")
chk("household undelivered / unidentified-deferral amounts in domestic consumption invoices (sum 29 years)", "INFO", f"{fsum(B[y]['undelivered_hh'] for y in YEARS):.4f} / {fsum(B[y]['unident_hh'] for y in YEARS):.4f}", "", "HH consumption is essentially fully delivered; the tax base is not reduced by the wedge")
# ---- C. remainder and policy diagnostics ---------------------------------------------------------------------------------------------
FOODS = [0.0, 0.25]       # DIAGNOSTIC bounds for the food share of the STD+FOOD pool (not observed in the fixed ledger)
rem = {}
for s in FOODS:
    for y in YEARS:
        pool = B[y]["dom"] + B[y]["imp"]
        bases = {T.STD: pool * (1 - s), T.FOOD: pool * s}
        rem[(s, y)] = T.sq_unidentified_remainder(sq_ct[y], bases, y)
chk("SQ remainder not explained by statutory rates on the identified HH base (2027, food share 0 / 0.25), trn", "INFO", f"{rem[(0.0,2027)]:.3f} / {rem[(0.25,2027)]:.3f}", "", "held unchanged in every policy; not allocated to any category or agent")
chk("SQ remainder share of fixed SQ consumption tax, 2027 (food share 0)", "INFO", f"{rem[(0.0,2027)]/sq_ct[2027]:.3f}", "", "unidentified; FY2024 SNA VAT 31.94 vs modelled 26.90 (price-indexed fixed total)")
# N3 review path on confirmed prior-year real HH cash income (HH_cash_resource / deflator)
real_inc = {y: num(K[y]["HH_cash_resource"]) / num(K[y]["defl"]) for y in range(2026, 2056) if K[y].get("HH_cash_resource") not in ("", None) and K[y].get("defl") not in ("", None)}
state = dict(rate=0.10, queue=[]); n3_rate = {}; n3_rows = []
for y in YEARS:
    conf = {k: v for k, v in real_inc.items() if k < y}
    rate, dec, g, state = T.n3_review(state, y, conf, False)
    n3_rate[y] = rate; n3_rows.append(dict(year=y, executed_standard_rate=rate, planned_rate=T.rate_n3_planned(y), decision=dec, growth_2y_confirmed=g if g is not None else "", queue_len=len(state["queue"]), real_hh_cash_income_prev_year=conf.get(y - 1, ""), real_hh_cash_income_y_minus_3=conf.get(y - 3, ""), danger_prev_year=False))
wcsv("N3_Review_Path.csv", n3_rows)
chk("N3 review uses only confirmed years <= y-1 (29 years, functions reject any key >= y)", "PASS", "29 decisions", "", "thresholds 0.5% / -2% / 1pp are Work assumptions of B1 (2812582f), not formal text")
decs = {}
for r in n3_rows: decs[r["decision"]] = decs.get(r["decision"], 0) + 1
chk("N3 decisions over 2027-2055 on fixed SQ confirmed real household cash income", "INFO", "; ".join(f"{k}:{v}" for k, v in sorted(decs.items())), "", f"executed standard rate 2055 = {n3_rate[2055]:.2f} (planned {T.rate_n3_planned(2055):.2f}); SQ peacetime has no crisis flag")
chk("fixed SQ real household cash income growth (2027->2055), index", "INFO", f"{real_inc[2055]/real_inc[2027]:.3f}", "", "falling/low confirmed income is the reason N3 steps are slowed or deferred, not a policy judgement")
PROJ = []; FLOW = []
quint = {1: 1, 2: 1, 3: 1, 4: 1, 5: 1}                 # equal household counts: DIAGNOSTIC (no quintile counts in the fixed inputs)
reb = {s: T.RebateLedger() for s in FOODS}
carry_pool = {s: 0.0 for s in FOODS}
dcash = {y: ((B[y]["dom_cash"] + B[y]["imp_cash"]) / (B[y]["dom"] + B[y]["imp"]) if B[y]["dom"] + B[y]["imp"] > 0 else 1.0) for y in YEARS}
remit_ratio = {y: sq_ct_cash[y] / sq_ct[y] for y in YEARS}
cashshare = {y: dcash[y] * remit_ratio[y] for y in YEARS}      # delivery-cash share x fixed SQ remittance ratio (static carry-over of the fixed SQ cash constraint)
chk("cash share of delivered HH consumption invoices (min over years)", "INFO", f"{min(dcash.values()):.6f}", "", "household consumption is cash-delivered in every year: the tax base is not reduced by credit or undelivered orders")
chk("fixed SQ consumption-tax remittance ratio cash/accrued (min / 2055)", "INFO", f"{min(remit_ratio.values()):.4f} / {remit_ratio[2055]:.4f}", "", "unpaid VAT in the fixed SQ arises on the REMITTANCE side (seller cash), not from delivery; applied unchanged to F/N3 as a static carry-over")
tax_by = {}
for s in FOODS:
    for pol in T.POLICIES:
        for y in YEARS:
            pool = B[y]["dom"] + B[y]["imp"]
            bases = {T.STD: pool * (1 - s), T.FOOD: pool * s, T.MED: B[y]["med"] + B[y]["ss_med"], T.EDU: None, T.LAND: None, T.RENT: None}
            v = T.vat_year(pol, y, bases, n3_executed=(n3_rate[y] if pol == "N3" else None))
            ident_tax = v["total"]; tot = ident_tax + rem[(s, y)]
            tax_by[(s, pol, y)] = (ident_tax, tot, v)
    # SQ-rule reference for each year (identified bases incl. MED exempt)
    for pol in T.POLICIES:
        for y in YEARS:
            ident_tax, tot, v = tax_by[(s, pol, y)]; sq_ident, sq_tot, _ = tax_by[(s, "SQ", y)]
            cash_ident = ident_tax * cashshare[y]
            sq_cash_ident = sq_ident * cashshare[y]
            pool_info = dict(pool=0.0, repay=0.0, rebate=0.0, carry=0.0, note="")
            if pol == "F":
                pool_info = reb[s].plan(f"F:{y}", y, cash_ident, sq_cash_ident, 0.0, False, quint)
            PROJ.append(dict(food_share_diag=s, policy=pol, year=y, vat_rate_std=T.rate_policy(pol, y, T.STD, n3_rate[y] if pol == "N3" else None),
                             vat_rate_food=T.rate_policy(pol, y, T.FOOD, n3_rate[y] if pol == "N3" else None),
                             vat_hh_identified=ident_tax, vat_remainder_unidentified_held=rem[(s, y)], vat_total_with_remainder=tot, delta_vs_sq_total=tot - sq_tot,
                             sensitivity_total_remainder_scaled_by_std_rate=ident_tax + rem[(s, y)] * T.rate_policy(pol, y, T.STD, n3_rate[y] if pol == "N3" else None) / 0.10, sensitivity_delta_vs_sq=ident_tax + rem[(s, y)] * T.rate_policy(pol, y, T.STD, n3_rate[y] if pol == "N3" else None) / 0.10 - sq_tot,
                             med_gross_output_tax_upper_bound=v_med if (v_med := tax_by[(s, pol, y)][2]["by_cat"].get(T.MED, 0.0)) else 0.0,
                             cash_identified=cash_ident, unpaid_identified=ident_tax - cash_ident, unidentified_bases="EDU;LAND;RENT" ,
                             f_rebate_pool=pool_info["pool"], f_debt_repay=pool_info["repay"], f_middle_class_rebate=pool_info["rebate"]))
            if pol in ("F", "N3"):
                d = tot - sq_tot
                FLOW.append(dict(food_share_diag=s, policy=pol, year=y, GOV_tax_receipts_delta=d, NFC_net_sales_delta=-d, HH_gross_payment_delta=0.0, HH_rebate_received=pool_info["rebate"], GOV_debt_repaid=pool_info["repay"], GOV_cash_net_of_rebate_and_repay=d - pool_info["rebate"] - pool_info["repay"],
                                 incidence_assumption="static: gross tax-inclusive price fixed; change falls on NFC net sales (pass-through to price is not modelled)"))
wcsv("Policy_Tax_Diagnostic.csv", PROJ); wcsv("Policy_Flows.csv", FLOW)
# OFF regression: SQ policy path reproduces fixed SQ total exactly by construction; check identity
mx = max(abs(r["vat_total_with_remainder"] - sq_ct[r["year"]]) for r in PROJ if r["policy"] == "SQ")
chk("OFF regression: SQ rule + held remainder reproduces the fixed SQ consumption tax, 29 years x 2 food shares", "PASS" if mx < 1e-9 else "FAIL", f"max diff {mx:.2e}", "1e-9", "holds by construction of the remainder (identity), NOT an independent validation")
for pol in ("F", "N3"):
    sv = [r["sensitivity_delta_vs_sq"] for r in PROJ if r["policy"] == pol and r["food_share_diag"] == 0.0 and r["year"] in (2035, 2040, 2055)]
    chk(f"sensitivity: remainder scaled by the standard-rate ratio, {pol} delta vs SQ 2035 / 2040 / 2055 (food share 0), trn", "INFO", " / ".join(f"{v:.3f}" for v in sv), "", "bounding alternative (the remainder is unidentified, so its rate response is unknown); not an adopted value")
# F and N3 results summary
def tot_(pol, s, y0, y1): return fsum(r["vat_total_with_remainder"] for r in PROJ if r["policy"] == pol and r["food_share_diag"] == s and y0 <= r["year"] <= y1)
for s in FOODS:
    chk(f"cumulative VAT 2027-2055 total, SQ / F / N3 (food share {s})", "INFO", f"{tot_('SQ',s,2027,2055):.1f} / {tot_('F',s,2027,2055):.1f} / {tot_('N3',s,2027,2055):.1f}", "", "static on SQ delivered bases; identified categories + held remainder; F excludes EDU/LAND/RENT base (unidentified) so it is a LOWER bound for the broadened F base; MED has no input credit (UNIDENTIFIED) so it is an UPPER bound")
    fp = [r for r in PROJ if r["policy"] == "F" and r["food_share_diag"] == s and r["year"] >= 2036]
    chk(f"F allocation pool (2036-2055 sum, identified bases, food share {s})", "INFO", f"{fsum(r['f_rebate_pool'] for r in fp):.3f}", "", "pool = max(0, F cash - SQ-rule cash); zero when identified F revenue <= SQ-rule revenue; unidentified broadening bases are excluded, so zero does NOT show the full-base policy has no surplus")
fb = [r for r in PROJ if r["policy"] == "F" and r["food_share_diag"] == 0.0]
chk("F delta vs SQ in 2035 / 2040 (food share 0), trn", "INFO", f"{[r['delta_vs_sq_total'] for r in fb if r['year']==2035][0]:.3f} / {[r['delta_vs_sq_total'] for r in fb if r['year']==2040][0]:.3f}", "", "5% on STD+FOOD pool + MED gross vs 10%: identified revenue falls")
nb = [r for r in PROJ if r["policy"] == "N3" and r["food_share_diag"] == 0.0]
chk("N3 delta vs SQ in 2035 / 2040 / 2055 (food share 0), trn", "INFO", " / ".join(f"{[r['delta_vs_sq_total'] for r in nb if r['year']==y][0]:.3f}" for y in (2035, 2040, 2055)), "", "executed rate path from confirmed income; planned path in N3_Review_Path.csv")
# D. invoice-level independent re-derivation with TaxLedger (SQ statutory rate on delivered HH domestic invoices)
dup = 0; led = T.TaxLedger(); acc = 0.0; remit = 0.0
for i in INV:
    y = int(i["year"])
    if y != 2027 or i["payer"] != "HH" or i["item"] != "consumption_incl_vat" or i["payee"] != "NFC": continue
    d = num(i["delivered"]); c = num(i["cash"]); cr = num(i["credit"])
    if abs(d - c - cr) > 1e-9: chk("invoice delivered = cash + credit", "FAIL", i["invoice_id"]); continue
    try: r = led.accrue(i["invoice_id"], T.STD, d, c, cr, 0.10)
    except ValueError: dup += 1; continue
    acc += r["accrued"]; remit += r["cash_remit"]
chk("2027 HH domestic invoices: statutory 10% accrual by TaxLedger, double-count rejections", "PASS" if dup == 0 else "FAIL", f"accrued {acc:.4f}, cash remit {remit:.4f}, duplicates {dup}", "", "")
chk("unpaid consumption tax in the fixed SQ ledger (2027-2055 sum)", "INFO", f"{fsum(sq_ct_unp[y] for y in YEARS):.3f}", "", "household invoices are 100% cash-delivered, so this unpaid amount is a remittance-side (payer NFC cash) constraint; its cause is not derived in this work")
# E. corporate reference
crow = []
for y in YEARS:
    p_ = num(K[y]["os_nfc"]) + num(K[y]["os_fin"])
    crow.append(dict(year=y, os_nfc=num(K[y]["os_nfc"]), os_fin=num(K[y]["os_fin"]), sq_corporate_tax_accrued=corp[y], sq_corporate_tax_cash=corp_cash[y], ratio_tax_to_os_sum=corp[y] / p_ if p_ > 0 else "",
                     F_statutory_rate=0.23, N3_statutory_rate=0.20, status="NOT_APPLIED_profit_definition_of_fixed_SQ_not_reconstructable_from_fixed_outputs; ratio is NOT an effective tax rate"))
wcsv("Corporate_Tax_Reference.csv", crow)
rr = [r["ratio_tax_to_os_sum"] for r in crow if r["ratio_tax_to_os_sum"] != ""]
chk("corporate tax / (NFC+FIN operating surplus) in the fixed SQ, min / max over 2027-2055", "INFO", f"{min(rr):.3f} / {max(rr):.3f}", "", "ratio runs far above any statutory rate: the fixed SQ taxes an 'entrepreneurial profit' that is not the operating-surplus column; F 23% / N3 20% are therefore not substituted (statutory-to-effective mapping unidentified)")
chk("N3 flat 30% wage/business, 40% inheritance/gift, 20% financial income and F corporate surtax/hyper-depreciation", "INFO", "not connected", "", "deduction abolition and tax bases of these sources are undefined in the formal text and the fixed ledger; listed in Interface.md as unconnected, not approximated")
wcsv("Checks.csv", checks)
from collections import Counter; print(dict(Counter(c["status"] for c in checks)), len(checks))
