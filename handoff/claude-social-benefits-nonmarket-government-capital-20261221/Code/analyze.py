"""Static structure analysis (no model re-run).  usage: analyze.py <inputs_dir> <results_dir>"""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, gov_social as G
inp, out = sys.argv[1:3]
R = lambda tag, rel: C.rows(inp, tag, rel)
f = lambda x: float(x) if x not in ("", None) else float("nan")
def put(name, header, rows):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(header); w.writerows(rows)
# ---------------- Work 2026 facts
fr = [r for r in R("wk", "Results/Anchor_Fiscal_Rules.csv") if r["series"] == "SQ_ANCHOR"][0]
tx = [r for r in R("wk", "Results/Anchor_Transactions.csv") if r["series"] == "SQ_ANCHOR" and r["variant"] == "ANCHOR_DIAGNOSTIC"]
txf = [r for r in R("wk", "Results/Anchor_Transactions.csv") if r["series"] == "SQ_ANCHOR" and r["variant"] == "FIXED"]
def T(rows, payer, payee, item, k="accrued"):
    v = [f(r[k]) for r in rows if r["payer"] == payer and r["payee"] == payee and r["item"] == item]; assert len(v) == 1, (payer, payee, item); return v[0]
payroll, imputed, dom_sup, unm_sup = f(fr["government_payroll_budget"]), f(fr["public_imputed_held"]), f(fr["public_domestic_supplies"]), f(fr["foreign_or_unmapped_supplies_held"])
wage, empl = f(fr["public_wage"]), f(fr["public_employer"]); dem_orig, dem_res, dem_id = f(fr["anchor_demand_original"]), f(fr["anchor_demand_residual"]), f(fr["identified_demand"])
out_orig, out_res = f(fr["government_outlay_original"]), f(fr["government_outlay_residual"])
R_acc = T(tx, "GOV", "UNID", "gov_expenditure_unclassified_payee"); R_cash = T(tx, "GOV", "UNID", "gov_expenditure_unclassified_payee", "paid")
assist, abroad = T(tx, "GOV", "HH", "gov_social_assistance_cash_identified"), T(tx, "GOV", "ROW", "gov_current_transfer_abroad_identified")
ss_acc, ss_cash = T(tx, "SS_OTH", "UNID", "ss_inkind_nonmarket_provision_unclassified"), T(tx, "SS_OTH", "UNID", "ss_inkind_nonmarket_provision_unclassified", "paid")
nt_acc = sum(f(r["accrued"]) for r in tx if r["payer"] == "UNID" and r["payee"] == "GOV")
subs26 = T(tx, "GOV", "NFC", "production_subsidies")
dep = {(r["sector"], r["variant"]): r for r in R("wk", "Results/Anchor_Deposit_and_Financing.csv") if r["series"] == "SQ_ANCHOR"}
unid_close = f(dep[("UNID", "ANCHOR_DIAGNOSTIC")]["close_asset"]); unid_fixed = f(dep[("UNID", "FIXED")]["close_asset"])
imp_share = unm_sup / (unm_sup + dom_sup)
# ---------------- regular-year (2027) facts
up = [r for r in R("inc", "Results/Government_Upstream.csv") if r["year"] == "2027"][0]
rc = [r for r in R("inc", "Results/Government_Residual_Costs.csv") if r["year"] == "2027"][0]
tr27 = R("inc", "Results/Transactions.csv"); t27 = lambda payer, payee, item: sum(f(r["amount_nominal_trn"]) for r in tr27 if r["year"] == "2027" and r["payer"] == payer and r["payee"] == payee and r["item"] == item)
capex_nfc, capex_row = t27("GOV", "NFC", "capex_purchase"), t27("GOV", "ROW", "capex_purchase_import_content")
sup_nfc, sup_row = t27("GOV", "NFC", "gov_supplies_via_producer_aggregate"), t27("GOV", "ROW", "gov_supplies_via_producer_aggregate_import_content")
ssn_nfc, ssn_row = t27("SS", "NFC", "ss_inkind_nonmarket_provision_via_producer_aggregate"), t27("SS", "ROW", "ss_inkind_nonmarket_provision_via_producer_aggregate_import_content")
ssm_nfc, ssm_row = t27("SS", "NFC", "ss_inkind_market_purchases"), t27("SS", "ROW", "ss_inkind_market_purchases_import_content")
imp27 = t27("GOV", "HH", "government_imputed_compensation")
nc = [r for r in R("inc", "Results/noncash.csv") if r["year"] == "2027" and r["item"] == "government_imputed_compensation"]
pay27, sup27, gcap27, dep27, ext27, subs27, unk27 = [f(up[k]) for k in ("payroll", "supplies", "gross_capital", "depreciation", "external_budget", "subsidies", "unknown")]
np_paid27 = f(rc["gov_other_outlay_not_purchase_unidentified_payee_paid"]); ast27, abr27 = f(rc["gov_social_assistance_cash_identified_paid"]), f(rc["gov_current_transfer_abroad_identified_paid"])
r_pay, r_sup = payroll / pay27, (dom_sup + unm_sup) / sup27; r_ext = (out_orig + subs26) / ext27
# ---------------- 1 evidence tie
tie = [
 ["E1", "2027 identity: external_budget = payroll+supplies+gross_capital+subsidies+unknown", ext27, pay27 + sup27 + gcap27 + subs27 + unk27, ext27 - (pay27 + sup27 + gcap27 + subs27 + unk27), "model identity (inc)"],
 ["E2", "2027 gross capital = capex purchase NFC + import content ROW (cash purchase, CFC not removed)", gcap27, capex_nfc + capex_row, gcap27 - (capex_nfc + capex_row), "regular-year Transactions"],
 ["E3", "2027 supplies = domestic NFC + import ROW", sup27, sup_nfc + sup_row, sup27 - (sup_nfc + sup_row), "regular-year Transactions"],
 ["E4", "2027 payroll = cash wage + employer contribution + imputed", pay27, t27("GOV", "HH", "government_cash_wage") + t27("GOV", "SS", "employer_contribution") + imp27, pay27 - (t27("GOV", "HH", "government_cash_wage") + t27("GOV", "SS", "employer_contribution") + imp27), "regular-year Transactions"],
 ["E5", "2026 external-budget level (old residual + subsidies) vs 2027 external_budget: ratio", r_ext, None, None, "ratio of totals"],
 ["E6", "2026/2027 payroll ratio (fixed budgets)", r_pay, None, None, "fixed budgets"],
 ["E7", "2026/2027 supplies ratio (domestic+unmapped)", r_sup, None, None, "fixed budgets"],
 ["E8", "E5 lies between E6 and E7 (consistent with old residual still containing gross capital)", min(r_pay, r_sup) <= r_ext <= max(r_pay, r_sup), None, None, "test"],
 ["E9", "If gross capital were NOT in the 2026 residual: old residual / 2027 (payroll+supplies+unknown) = excess ratio", out_orig / (pay27 + sup27 + unk27), None, None, "contrast (1.27 vs ~0.99)"],
 ["E10", "import share: Work 2026 unmapped/(unmapped+domestic)", imp_share, None, None, "fixed input"],
 ["E11", "import share 2027 capex", capex_row / gcap27, None, None, "regular rule"],
 ["E12", "import share 2027 supplies", sup_row / sup27, None, None, "regular rule"],
 ["E13", "import share 2027 SS non-market in-kind via producer aggregate", ssn_row / (ssn_nfc + ssn_row), None, None, "regular rule"],
 ["E14", "import share 2027 SS market purchases", ssm_row / (ssm_nfc + ssm_row), None, None, "regular rule"],
]
put("Evidence_Regular_Rule_Tie.csv", ["id", "statement", "value_a", "value_b", "difference", "basis"], tie)
# ---------------- 2 capital / CFC trace (revises the previous 24.378 reading)
gc_est = gcap27 * r_pay; gc_lo, gc_hi = gcap27 * min(r_pay, r_sup), gcap27 * max(r_pay, r_sup)
np_est = np_paid27 * r_pay
block = R_cash - unm_sup - imputed
trace = [
 ["excess_over_2027_rule_previous", out_orig - (pay27 + sup27 + unk27), "previous Claude: 2026 old residual 114.959 minus 2027 payroll+supplies+unknown (24.378)"],
 ["2027_gross_capital_paid_as_purchase", gcap27, f"capex NFC {capex_nfc:.6f} + ROW {capex_row:.6f}; CFC (depreciation memo {dep27:.6f}) is NOT removed from cash in the regular rule"],
 ["2027_depreciation_memo", dep27, "memo cost item; not a cash removal in the regular rule"],
 ["2027_net_fixed_capital", f(up["net_fixed_capital"]), "gross - depreciation"],
 ["2026_gross_capital_estimate_payroll_ratio", gc_est, "2027 gross capital x (2026/2027 payroll ratio); estimate, not observed"],
 ["2026_gross_capital_estimate_low", gc_lo, "x min(payroll,supplies ratio)"], ["2026_gross_capital_estimate_high", gc_hi, "x max(payroll,supplies ratio)"],
 ["2026_not_purchase_unidentified_estimate", np_est, "2027 paid not-purchase unidentified-payee x payroll ratio"],
 ["2026_residual_cash_block_after_unmapped_imputed", block, "R_cash - unmapped supplies - imputed held"],
 ["block_minus_(capex_est+not_purchase_est)", block - (gc_est + np_est), "closure of the rule-consistent reading (small => consistent)"],
 ["ratio_block_to_2027_block", block / (gcap27 + np_paid27), "vs payroll ratio (E6)"],
 ["observed_GG_gross_fixed_capital_FY2024", 2.2362 + 21.7864, "EZ147+EZ94 (net fixed assets + CFC); model estimate / observed"],
 ["estimate_over_observed", gc_est / (2.2362 + 21.7864), "ratio"],
 ["previous_S3c_CFC_noncash_removal", 22.218154867, "WITHDRAWN: inconsistent with the model's own regular rule (gross capital is a cash purchase)"],
 ["previous_S3b_excess_as_capital_to_NFC", 22.218154867, "SUPERSEDED: by domestic/import split below (NFC share 1-import share)"]]
put("Capital_CFC_Trace.csv", ["item", "value_trn", "note"], trace)
# ---------------- 3 observed in-kind by supplier, 2023/2024
s6 = R("sna", "Data/Extracted/2024s6_jp.csv")
def s(item, period, sector):
    v = [f(r["value"]) for r in s6 if r["item"] == item and r["period"] == period and r["sector"] == sector and r["status"] == "OBSERVED"]; return v[0] / 1000 if v else None
rows = []
for per in ("2023", "2024"):
    for lab, item in (("nonmarket_inkind", "ａ．現物社会移転（非市場産出）"), ("market_purchase_inkind", "ｂ．現物社会移転（市場産出の購入）"), ("individual_consumption_total", "（１）現物社会移転（個別消費支出）"), ("final_consumption", "１７．最終消費支出")):
        v = {sec: s(item, per, sec) for sec in ("中央政府", "地方政府", "社会保障基金", "合計")}
        der = None
        if v["中央政府"] is None and None not in (v["合計"], v["地方政府"], v["社会保障基金"]): der = v["合計"] - v["地方政府"] - v["社会保障基金"]
        rows.append([per, lab, v["中央政府"], v["地方政府"], v["社会保障基金"], v["合計"], der, "central blank in source for FY2024: derived = total - local - SS (includes unallocated)" if der is not None else "observed"])
put("Observed_InKind_By_Supplier.csv", ["fy", "item", "central", "local", "ss", "total", "central_derived", "note"], rows)
def share(per, sec, a="ａ．現物社会移転（非市場産出）", b="（１）現物社会移転（個別消費支出）"): return s(a, per, sec) / s(b, per, sec)
bound = []
for per in ("2023", "2024"):
    bound.append([per, "GG-wide non-market share of individual in-kind", share(per, "合計"), "applied by the model to the SS in-kind total"])
    bound.append([per, "SS-specific non-market share", share(per, "社会保障基金"), "supplier = social security funds"])
    bound.append([per, "local-government non-market share", share(per, "地方政府"), "supplier = local government"])
    bound.append([per, "share of GG non-market in-kind supplied by local government", s("ａ．現物社会移転（非市場産出）", per, "地方政府") / s("ａ．現物社会移転（非市場産出）", per, "合計"), "supplier concentration"])
    bound.append([per, "share of GG market-purchased in-kind paid by SS", s("ｂ．現物社会移転（市場産出の購入）", per, "社会保障基金") / s("ｂ．現物社会移転（市場産出の購入）", per, "合計"), "funding/purchasing concentration"])
bound.append(["model2026", "model non-market share (17.830/(market 46.567+17.830))", ss_acc / (ss_acc + T(tx, "SS_MED", "NFC", "ss_inkind_market_purchases") + T(tx, "SS_LTC", "NFC", "ss_inkind_market_purchases")), "SS_OTH nonmarket over SS in-kind total (MED+LTC market + OTH non-market)"])
put("Share_Boundary_And_Year_Difference.csv", ["fy", "measure", "value", "note"], bound)
# ---------------- 3b cost composition of government production by scope (observed FY2024)
og = {r["item"]: r for r in R("pc", "Results/Observed_GFS_FY2024.csv")}
comp_rows = []
for sc_ in ("CENTRAL", "LOCAL", "SS", "GG"):
    cmp_, gds, cfc_ = f(og["compensation of employees"][sc_]), f(og["use of goods and services"][sc_]), f(og["consumption of fixed capital"][sc_]); tot = cmp_ + gds + cfc_
    nm = {"CENTRAL": 1.9017, "LOCAL": 17.1572, "SS": 2.301, "GG": 21.3599}[sc_]
    comp_rows.append([sc_, cmp_, gds, cfc_, tot, cmp_ / tot, gds / tot, cfc_ / tot, nm, nm / tot, "non-market in-kind (SNA s6 a.; central derived) over the scope's own production cost; cost split is an observed ratio, NOT an allocation of the model's payments"])
put("NonMarket_Output_Cost_Composition.csv", ["scope", "compensation", "goods_services", "cfc", "total_cost", "share_comp", "share_goods", "share_cfc", "nonmarket_inkind", "nonmarket_over_cost", "note"], comp_rows)
# ---------------- 4 duplication test
obs_comp, obs_goods, obs_cfc, obs_net = 30.8778, 25.14, 21.7864, 2.2362
mk27, nm27 = ssm_nfc + ssm_row, ssn_nfc + ssn_row
model_with = pay27 + sup27 + gcap27 + mk27 + nm27; model_wo = model_with - nm27
obs_mk = s("ｂ．現物社会移転（市場産出の購入）", "2024", "合計"); obs_nm = s("ａ．現物社会移転（非市場産出）", "2024", "合計")
obs_tot = obs_comp + obs_goods + (obs_cfc + obs_net) + obs_mk
dup = [["model 2027: payroll", pay27, obs_comp, pay27 / obs_comp, "GG compensation (observed FY2024)"], ["model 2027: supplies", sup27, obs_goods, sup27 / obs_goods, "use of goods and services"],
       ["model 2027: gross capital (purchase)", gcap27, obs_cfc + obs_net, gcap27 / (obs_cfc + obs_net), "gross fixed capital (net fixed assets + CFC)"],
       ["model 2027: SS market in-kind purchases", mk27, obs_mk, mk27 / obs_mk, "market-purchased in-kind social transfers"],
       ["model 2027: SS non-market in-kind via producer aggregate", nm27, obs_nm, nm27 / obs_nm, "observed non-market in-kind = a redistribution of own output costs (comp+goods+CFC), NOT an additional expense in GFS"],
       ["TOTAL purchases/payments, model WITH non-market", model_with, obs_tot, model_with / obs_tot, "observed excludes non-market in-kind (already inside comp+goods+CFC)"],
       ["TOTAL purchases/payments, model WITHOUT non-market", model_wo, obs_tot, model_wo / obs_tot, "bound if the non-market provision duplicates payroll+supplies"],
       ["difference WITH - observed", model_with - obs_tot, None, None, "duplication not excluded (+) / removal overshoots (-): see next row"],
       ["difference WITHOUT - observed", model_wo - obs_tot, None, None, "evidence does not decide between the two readings (years differ: 2027 vs FY2024)"]]
put("Duplication_Test.csv", ["item", "model_trn", "observed_trn", "ratio", "note"], dup)
# ---------------- 5 candidate formation 2026 (diagnostic; not adopted)
ssc_nfc, ssc_row = G.producer_aggregate_split(ss_acc, ss_cash, imp_share)["NFC"], G.producer_aggregate_split(ss_acc, ss_cash, imp_share)["ROW"]
cap = G.capex_split(gc_est, imp_share)
cand = [  # id, name, evidence_status, party, accrued, cash, nature
 ("C1", "imputed compensation held in the cash residual -> non-cash", "IDENTIFIED_ITEM (same item is a non-cash item in regular years)", "HH", imputed, 0.0, "NONCASH_IMPUTED", imputed),
 ("C2", "import content of supplies (unmapped) -> ROW", "IDENTIFIED_BY_RULE (same import coefficient as the domestic split)", "ROW", unm_sup, unm_sup, "CASH_PAYMENT", 0.0),
 ("C3a", "gross capital, domestic part -> NFC (purchase)", "ESTIMATED_RULE_CONSISTENT (amount = 2027 gross capital x payroll ratio)", "NFC", cap["NFC"][0], cap["NFC"][1], "CASH_PAYMENT", 0.0),
 ("C3b", "gross capital, import content -> ROW", "ESTIMATED_RULE_CONSISTENT", "ROW", cap["ROW"][0], cap["ROW"][1], "CASH_PAYMENT", 0.0),
 ("C4a", "SS_OTH non-market provision, domestic part -> NFC (producer aggregate)", "RULE_CONSISTENT_BUT_DUPLICATION_UNRESOLVED", "NFC", ssc_nfc[0], ssc_nfc[1], "CASH_PAYMENT", 0.0),
 ("C4b", "SS_OTH non-market provision, import content -> ROW", "RULE_CONSISTENT_BUT_DUPLICATION_UNRESOLVED", "ROW", ssc_row[0], ssc_row[1], "CASH_PAYMENT", 0.0)]
cr = []
for cid, nm, st, party, acc, cash, nat, rem in cand:
    cr.append([cid, nm, st, party, acc, cash, nat, rem])
put("Candidates_2026.csv", ["id", "description", "evidence_status", "party", "accrued", "cash", "nature", "cash_removed_two_sided"], cr)
# scenario deposit effects (relative to the booked 2026 anchor); UNID also receives -payments
def eff(ids):
    e = {}
    gov_gain = 0.0
    for cid, nm, st, party, acc, cash, nat, rem in cand:
        if cid not in ids: continue
        if cid.startswith("C4"):
            e[party] = e.get(party, 0.0) + cash; e["UNID"] = e.get("UNID", 0.0) - cash
        else:
            e[party] = e.get(party, 0.0) + cash; e["UNID"] = e.get("UNID", 0.0) - cash - rem
            if rem: e["GOV"] = e.get("GOV", 0.0) + rem
    return e
scen = [("S0_booked_anchor", []), ("SA_identified_only", ["C1", "C2"]), ("SB_SA_plus_capital_estimate", ["C1", "C2", "C3a", "C3b"]), ("SC_SB_plus_SS_nonmarket_rule", ["C1", "C2", "C3a", "C3b", "C4a", "C4b"])]
sc_rows = []
for name, ids in scen:
    e = eff(ids); tot = sum(e.values())
    dem_red = sum(c[4] for c in cand if c[0] in ids and c[0] in ("C3a", "C4a"))
    sc_rows.append([name, "+".join(ids) or "-", e.get("NFC", 0.0), e.get("ROW", 0.0), e.get("GOV", 0.0), e.get("UNID", 0.0), tot, unid_close + e.get("UNID", 0.0), dem_red, dem_res - dem_red, "NOT_ADOPTED (diagnostic bound; recomputation required)"])
put("Scenario_Deposit_Effects_2026.csv", ["scenario", "candidates", "dep_NFC", "dep_ROW", "dep_GOV", "dep_UNID", "sum_effects", "unid_deposit_2026_after", "demand_remainder_reduction", "demand_remainder_after", "status"], sc_rows)
# remaining UNID waterfall
wf = [["unid_deposit_2026_work_anchor_diagnostic", unid_close, "Work anchor diagnostic (all 4 series identical)", "OBSERVED_IN_WORK"],
      ["GOV->UNID residual cash", R_cash, "gov_expenditure_unclassified_payee (accrued %.6f; identified assistance %.6f + abroad %.6f already split)" % (R_acc, assist, abroad), "FIXED_INPUT"],
      ["  of which imputed compensation held", imputed, "C1 non-cash item", "IDENTIFIED_ITEM"], ["  of which import content of supplies (unmapped)", unm_sup, "C2 -> ROW", "IDENTIFIED_BY_RULE"],
      ["  of which gross capital (estimate)", gc_est, "C3 -> NFC %.6f / ROW %.6f" % (cap["NFC"][1], cap["ROW"][1]), "ESTIMATED_RULE_CONSISTENT"],
      ["  of which not-purchase payee unidentified (estimate)", R_cash - imputed - unm_sup - gc_est, "benefits/other expense etc.; payee None", "UNIDENTIFIED(None)"],
      ["SS_OTH->UNID non-market provision cash", ss_cash, "C4 rule-consistent but duplication unresolved", "RULE_CONSISTENT_BUT_DUPLICATION_UNRESOLVED"],
      ["UNID->GOV non-tax (payer unidentified)", -nt_acc, "Work S1 classified by nature (payer UNID kept); residual %.6f" % f(fr["non_tax_residual"]), "NATURE_CLASSIFIED_PAYER_NONE"],
      ["check: components - deposit", R_cash + ss_cash - nt_acc - unid_close, "should be ~0", "IDENTITY"]]
put("UNID_Remaining_Waterfall_2026.csv", ["item", "value_trn", "note", "status"], wf)
# demand remainder overlap
dm = [["remainder_original_2026", dem_orig, "UNID->NFC non-cash accrual"], ["reduced_by_Work_S3a (domestic payroll+employer+supplies)", dem_id, "Work"], ["remainder_after_Work", dem_res, ""],
      ["candidate C3a domestic capex", cap["NFC"][0], "public investment inside the remainder"], ["candidate C4a domestic SS non-market", ssc_nfc[0], "inside government consumption (individual, non-market)"],
      ["remainder_after_SC", dem_res - cap["NFC"][0] - ssc_nfc[0], "must stay >= 0 (test)"],
      ["import-content parts (C2, C3b, C4b) do not reduce the domestic remainder", unm_sup + cap["ROW"][0] + ssc_row[0], "paid to ROW; not domestic demand"],
      ["remainder composition not identifiable further", None, "private investment, exports, inventories are not separate transactions in 2026 -> None kept"]]
put("Demand_Remainder_Overlap.csv", ["item", "value_trn", "note"], dm)
# cash/financing/BS link
fin = [[sector, f(dep[(sector, "ANCHOR_DIAGNOSTIC")]["close_asset"]), f(dep[(sector, "ANCHOR_DIAGNOSTIC")]["financing_net"]), f(dep[(sector, "ANCHOR_DIAGNOSTIC")]["cash_net"])] for sector in ("GOV", "SS", "HH", "NFC", "ROW", "UNID")]
link = [["GOV financing_net 2026 (Work)", f(dep[("GOV", "ANCHOR_DIAGNOSTIC")]["financing_net"]), "C1 changes the GOV cash outlay by +%.6f -> financing need -%.6f (gov_cash_effect), must be re-derived by the fiscal financing step, not patched" % (imputed, imputed)],
        ["ROW deposit 2026 (Work)", f(dep[("ROW", "ANCHOR_DIAGNOSTIC")]["close_asset"]), "C2/C3b/C4b raise ROW inflows (import payments): BOP closure must remain free of automatic funding"],
        ["SS_OTH unpaid 2026 (Work)", ss_acc - ss_cash, "stays a payable of SS_OTH; payee class (NFC/ROW) only if C4 adopted"],
        ["opening BS 2027 link", None, "end-2026 deposits by holder feed the 2027 opening BS once; FIN deposit liability = sum of holders (internal pair): all candidate effects net to 0 across holders"]]
put("Cash_Financing_BS_Link.csv", ["item", "value_trn", "condition"], link)
# ---------------- 6 debt gap decomposition
ann = R("wk", "Results/Annual.csv"); A = {(r["series"], int(r["year"])): r for r in ann}
pairs = [("SQ_ANCHOR", "SQ_BS"), ("F_ANCHOR", "F_BS"), ("N3_ANCHOR", "N3_BS"), ("N3_BOTH_ANCHOR", "N3_BOTH_BS")]
yrs = list(range(2027, 2056)); drows, summ = [], []
for a, b in pairs:
    col = lambda s, c: [f(A[(s, y)][c]) for y in yrs]
    res = G.gap_decomposition(col(a, "gg_debt"), col(b, "gg_debt"), col(a, "gg_pb"), col(b, "gg_pb"), col(a, "uncovered_need"), col(b, "uncovered_need"))
    cum = dict(pb=0.0, io=0.0, unf=0.0); prev = 0.0
    ua, ub = col(a, "uncovered_need"), col(b, "uncovered_need")
    for r in res:
        y = yrs[r["t"]]; step = r["gap"] - prev; prev = r["gap"]
        from_pb, from_io, from_unf = -r["d_pb"], r["d_need"] + r["d_pb"], -r["d_unc"]
        cum["pb"] += from_pb; cum["io"] += from_io; cum["unf"] += from_unf
        drows.append([a, b, y, r["gap"], step, from_pb, from_io, from_unf, step - (from_pb + from_io + from_unf), cum["pb"], cum["io"], cum["unf"]])
    gap_end = res[-1]["gap"]
    onset = lambda u: next((yrs[t] for t in range(1, len(u)) if u[t] - u[t - 1] > 10), None)
    big = [r for r in drows if r[0] == a and abs(r[4]) > 1.0]
    summ.append([a, b, gap_end, cum["pb"], cum["io"], cum["unf"], gap_end - (cum["pb"] + cum["io"] + cum["unf"]), onset(ua), onset(ub),
                 sum(r[4] for r in big), (sum(r[4] for r in big) / gap_end if gap_end else None), ",".join(str(r[2]) for r in big)])
put("Debt_Gap_Decomposition_Annual.csv", ["anchor", "comparator", "year", "gap_debt_A_minus_B", "gap_step", "from_PB", "from_interest_and_other", "from_unfunded_need", "identity_residual", "cum_PB", "cum_interest_other", "cum_unfunded"], drows)
put("Debt_Gap_Summary.csv", ["anchor", "comparator", "gap_2055", "cum_from_PB", "cum_from_interest_other", "cum_from_unfunded_need", "unexplained_after_three", "unfunded_onset_year_anchor", "unfunded_onset_year_comparator", "sum_of_steps_in_material_years(|step|>1)", "share_of_gap_in_material_years", "material_years"], summ)
# scope-ledger consistency (anchor series only)
gs = R("wk", "Results/Government_Scopes.csv"); chk = []
for a, b in pairs:
    for y in (2045, 2050, 2055):
        sc = [r for r in gs if r["series"] == a and int(r["year"]) == y]
        unc = sum(f(r["funding_uncovered"]) for r in sc); iss = sum(f(r["net_issuance"]) for r in sc)
        need = f(A[(a, y)]["gg_debt"]) - f(A[(a, y - 1)]["gg_debt"]) + f(A[(a, y)]["uncovered_need"])
        chk.append([a, y, f(A[(a, y)]["uncovered_need"]), unc, iss, f(A[(a, y)]["gg_debt"]) - f(A[(a, y - 1)]["gg_debt"]), need, sum(f(r["interest_paid"]) - f(r["interest_received"]) for r in sc), need + f(A[(a, y)]["gg_pb"])])
put("Scope_Ledger_Consistency.csv", ["series", "year", "annual_uncovered_need", "sum_scope_funding_uncovered", "sum_scope_net_issuance", "annual_debt_change", "need_debt_change_plus_uncovered", "sum_scope_net_interest", "implied_interest_and_other(need+PB)"], chk)
print("analyze done", unid_close, R_cash, gc_est, block - gc_est - np_est)
