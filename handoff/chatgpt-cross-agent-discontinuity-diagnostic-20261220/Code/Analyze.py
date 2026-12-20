"""Summarize accepted years and enforce physical and book identities."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

root, output = map(Path, sys.argv[1:3])
runs = root / "diagnostic-runs"
results = output / "Results"
results.mkdir(exist_ok=True)
checks = []
all_annual = {}
government_lines = []
iterations = []
choices = []
annual_fields = """gdp_nominal real_gdp capacity capital_open capital_close defl
HH_consumption HH_market_consumption owner_service HH_disposable HH_cash_resource
HH_old_arrears_net_cash HH_Yd HH_C_desired HH_C_financed HH_fund HH_floor
HH_room HH_I_financed HH_housing_inv F_IF F_fund F_room F_floor F_repl_wanted
F_exp_wanted F_fin_repl F_fin_exp I_firm native_replacement_transfer RAT_scale
b10_ordinary_authorized b10_replacement b10_expansion gg_pb gg_debt
DEP_NFC DEP_HH""".split()


def load(folder, name):
    return pd.read_csv(folder / (name + ".csv"))


def indexed(folder, name, columns):
    return load(folder, name).set_index("year").reindex(columns=columns)


def record(case, name, residual, tol=1e-8):
    maxabs = np.max(np.abs(np.nan_to_num(np.asarray(residual, dtype=float))))
    checks.append((case, name, maxabs, tol, "PASS" if maxabs <= tol else "FAIL"))


def frame(folder, case):
    model = load(folder, "Kernel_ON_Annual").set_index("year")
    data = model.reindex(columns=annual_fields + [c for c in model if c.startswith(("D_", "AP_"))])
    cash = load(folder, "Cash_Annual").set_index("year")
    ext = indexed(folder, "External_Annual", """bank_acquired bank_recovered bank_open bank_close
                                                  bank_shared_quote investor_acquired investor_recovered
                                                  investor_open investor_close common_cap due_eligible
                                                  external_cash_created""".split())
    market = indexed(folder, "Government_Market", "fin_actual hh_actual nfc_actual ins_actual hh_secondary unraised".split())
    capacity = indexed(folder, "Capacity_Choice", "liquidity_before liquidity_after capital_before capital_after".split())
    credit = indexed(folder, "Credit_Annual", "cap_liquidity approved_nfc demand_nfc executed_nfc principal_nfc".split())
    data = data.join([ext, market, capacity, credit])
    data["native_deflator"] = model.native_core_deflator
    data.loc[2026,"native_deflator"] = 600/580
    data["HH_consumption_real"] = data.HH_consumption/data.native_deflator
    data["I_firm_real"] = data.I_firm/data.native_deflator
    trace = load(folder,"Credit_Choice")
    choices.append(trace.assign(case=case))
    fixed_market = load(folder,"Government_Market")
    record(case,"no BOJ underwriting",fixed_market.boj_underwriting,0)
    record(case,"no added reserves",fixed_market.reserves_added,0)
    sheets = load(folder,"Balance_Sheets")
    row_dep = sheets.query("sector == 'ROW' and instrument == 'DEP'").set_index("year")
    data["ROW_deposit_open"] = row_dep.open_asset
    data["ROW_deposit_close"] = row_dep.close_asset
    for c in [col for col in model if col.startswith("AR_")]:
        data[c] = model[c]
    data["cash_deposit_nfc_close"] = cash.dep_NFC
    data["cash_deposit_nfc_open"] = cash.dep_NFC.shift()
    data["bop_auto_funding"] = cash.bop_ca_financed
    data["arrears_close"] = cash.payables_close
    data["offset_diagnostic_amount"] = load(folder, "trade_offset").set_index("year").iloc[:,-1]
    journal = load(folder, "accounting_journal")
    for actor in ("HH", "NFC", "FIN"):
        selected = journal.query("sector == @actor").set_index("year")
        for col in ("cash_net", "repayment_net", "financing_net", "accrual_net"):
            data[actor + "_" + col] = selected[col]
    repayments = load(folder, "repayments")
    row = repayments.query("payer == 'ROW'").groupby(["year", "payee"]).paid.sum().unstack(fill_value=0)
    for actor in ("HH", "NFC", "FIN"):
        data["ROW_paid_to_" + actor] = row.get(actor, pd.Series(dtype=float)).reindex(data.index, fill_value=0)
    gov = load(folder, "unpaid_lines").query("payer == 'GOV'").copy()
    gov["origin_year"] = gov.year
    gov["record"] = "new_unpaid"
    paid = repayments.query("payer == 'GOV'").copy()
    paid["record"] = "recovered"
    government_lines.append(pd.concat([gov, paid], ignore_index=True).assign(case=case))
    it = load(folder, "Iterations")
    last = it.groupby("year").tail(1).set_index("year")
    data["iterations_in_accepted_year"] = it.groupby("year").size()
    iterations.append(last.assign(case=case).reset_index())
    obs = pd.read_csv(root/"workspace/handoff/claude-agent-behavior-demand-formation-20261220/Data/Observed_FY2024_Parameters.csv",
                      index_col=0).iloc[:,0]
    zeta = 592.1435/(obs.NFC_os_net+obs.NFC_CFC)
    data["legacy_loan_limit"] = (model.os_nfc+model.NFC_CFC_cash)*zeta
    data["legacy_room_before_floor"] = data.legacy_loan_limit-data.D_nfc_loan_open
    record(case,"legacy credit branch",data.legacy_room_before_floor.clip(lower=0)-data.D_legacy_credit_room)
    data["legacy_committed_draw"] = model.F_borrow_plan - model.credit_draw_nfc
    data["NFC_pre_clamp"] = (data.D_nfc_operating_cash_raw.clip(lower=0) + data.D_nfc_deposit_draw
                             + data.D_external_sale_cash.clip(lower=0) - data.D_principal
                             - data.D_nfc_gov_purchase.clip(lower=0))
    row_j = journal.query("sector == 'ROW'").set_index("year")
    record(case,"ROW deposit cash conservation",row_dep.open_asset + row_j.cash_net +
           row_j.repayment_net + row_j.financing_net - row_dep.close_asset)
    record(case,"no unidentified financing for ROW",row_j.financing_net,1e-8)
    record(case,"ROW nonnegative deposits",np.minimum(0,row_dep.close_asset))
    record(case,"NFC cash clamp",data.NFC_pre_clamp.clip(lower=0)-data.D_nfc_cash_before_credit)
    record(case,"acquisition under common envelope",(ext.bank_acquired+ext.investor_acquired-ext.common_cap).clip(lower=0))
    if not case.endswith(("B","E0")):
        record(case,"unconfirmed offset zero",data.offset_diagnostic_amount,0)
    data["F_realized_replacement"] = np.minimum(data.I_firm,
        data.F_fin_repl * data.RAT_scale + data.native_replacement_transfer)
    data["F_realized_expansion"] = data.I_firm - data.F_realized_replacement
    data["quantity_cap_gap"] = data.capacity - data.real_gdp
    data["repl_funding_slack"] = data.F_fund - data.F_repl_wanted * data.D_business_share
    data["investment_funding_branch"] = np.select(
        [data.F_fund <= 1e-8, data.repl_funding_slack < -1e-8,
         data.F_fund - (data.F_repl_wanted + data.F_exp_wanted) * data.D_business_share < -1e-8],
        ["ZERO", "REPLACEMENT_CONSTRAINED", "EXPANSION_CONSTRAINED"], default="FUNDED")
    data.loc[2026, "investment_funding_branch"] = "ANCHOR"
    record(case, "full 2026–2055", int(list(data.index) != list(range(2026,2056))), 0)
    record(case, "fixed real anchor", model.loc[2026,"real_gdp"]-580, 0)
    record(case, "fixed nominal anchor", model.loc[2026,"gdp_nominal"]-600, 0)
    record(case, "bop auto funding", cash.bop_ca_financed, 0)
    record(case, "minimum NFC cash", np.minimum(0,cash.dep_NFC))
    record(case, "minimum HH cash", np.minimum(0,cash.dep_HH))
    record(case, "FCE payables carry", cash.payables_close.diff() - cash.new_unpaid + cash.repaid)
    record(case, "GOV payables carry", data.AP_GOV.diff() -
           gov.groupby("year").unpaid.sum().reindex(data.index, fill_value=0) +
           paid.groupby("year").paid.sum().reindex(data.index, fill_value=0))
    record(case, "NFC funding decomposition", data.F_fund - data.D_nfc_cash_before_credit - data.F_room)
    record(case, "NFC credit decomposition", data.F_room - data.D_legacy_credit_room - data.D_native_credit_approval)
    record(case, "investment versus financed orders", np.maximum(0, data.I_firm - data.F_fin_repl - data.F_fin_exp))
    record(case, "positive replacement priority", np.minimum(data.F_fin_exp,np.maximum(0,data.F_repl_wanted-data.F_fin_repl)))
    record(case, "consumption market allocation", data.HH_market_consumption -
           (data.HH_C_financed * data.RAT_scale - data.native_replacement_transfer))
    record(case, "investment allocation", data.I_firm -
           ((data.F_fin_repl + data.F_fin_exp) * data.RAT_scale + data.native_replacement_transfer))
    record(case, "closing capital identity",
           model.capital_close - model.capital_open + model.depreciation_real - model.formation_real)
    record(case, "one credit commit per modeled year", int(len(load(folder,"Credit_Annual").query("status == 'COMMITTED'")) != 29),0)
    for col, tol in (("gdp_residual",1e-8),("expenditure_residual",1e-8),
                     ("consumption_residual",1e-8),("income_residual",1e-8),
                     ("cash_fiscal_delta",1e-8),("price_identity_residual",1e-12)):
        record(case, "accepted "+col, last[col], tol)
    for col in ("cash_net","accrual_net","transformed_net","repayment_net"):
        record(case, "bilateral journal "+col, journal.groupby("year")[col].sum())
    for owner, prefix in (("FIN","bank"),("HH","investor")):
        record(case, "assigned stock roll "+owner,
               ext[prefix+"_open"]+ext[prefix+"_acquired"]-ext[prefix+"_recovered"]-ext[prefix+"_close"])
        routed = repayments.query("payer == 'ROW' and payee == @owner and item == 'assigned_external_principal'").groupby("year").paid.sum()
        record(case, "recovery ledger owner "+owner,
               ext[prefix+"_recovered"] - routed.reindex(ext.index,fill_value=0))
    record(case, "external cash created",ext.external_cash_created,0)
    record(case, "single buyer bank-only",ext.investor_acquired,0)
    if not case.endswith("E0") and (folder/"row_servicing.csv").exists() and (folder/"row_servicing.csv").stat().st_size > 100:
        servicing = load(folder, "row_servicing")
        record(case, "bilateral ROW roll", servicing.residual)
        for side, field in (("debtor","AP_ROW"),("creditor","AR_ROW")):
            value = servicing[servicing[side].eq("ROW")].groupby("year").unpaid_close.sum()
            record(case,"ROW claims counterpart "+side,value.reindex(data.index,fill_value=0)-data[field])
        owners = load(folder, "External_Books") if (folder/"External_Books.csv").stat().st_size > 2 else pd.DataFrame()
        if "holder" in owners:
            record(case,"legal holder matches book owner", (owners.holder != owners.owner).astype(int),0)
        for dp in ("AR","AP"):
            other = "AP" if dp == "AR" else "AR"
            if dp == "AR":
                record(case,"system receivables and payables paired",data.filter(regex="^"+dp+"_").sum(axis=1)-
                       data.filter(regex="^"+other+"_").sum(axis=1))
    if case.endswith("E0"):
        fixed = root / "ss-runs" / (case[:2] + "S2")
    elif case.endswith("E1"):
        fixed = root / "row-runs" / case
    elif case.endswith("R"):
        fixed = runs / "C1E1"
    else:
        fixed = None
    if fixed:
        old = load(fixed, "Kernel_ON_Annual").set_index("year")
        num = old.select_dtypes("number").columns
        record(case, "fixed or repeat numerical equality",model[num]-old[num],0)
        for name in ("Cash_Annual","Government_Market","Credit_Annual","ledger","repayments","Iterations"):
            record(case, "fixed or repeat exact bytes "+name,
                   int((fixed/(name+".csv")).read_bytes() != (folder/(name+".csv")).read_bytes()),0)
    return data


for case in ("C1E0","C2E0","C1E1","C2E1","C1A","C2A","C1B","C2B","C1R"):
    folder = runs / case
    if not (folder / "Kernel_ON_Annual.csv").is_file():
        checks.append((case,"year run did not deliver annual table",1,0,"STOP"))
        continue
    data = frame(folder, case)
    if len(data) == 30 and case != "C1R":
        all_annual[case] = data
    data.to_csv(results / (case + "_Trace.csv"), float_format="%.13g")
pd.concat(government_lines, ignore_index=True).to_csv(results/"Government_Arrears.csv",index=False)
pd.concat(choices, ignore_index=True).to_csv(results/"Portfolio_Branches.csv",index=False)
pd.concat(iterations, ignore_index=True).to_csv(results/"Accepted_Iterations.csv",index=False)
pd.DataFrame(checks,columns=["case","check","max_abs","tolerance","status"]).to_csv(results/"Checks.csv",index=False)
metrics = """real_gdp gdp_nominal HH_consumption HH_consumption_real I_firm I_firm_real gg_pb capital_close capacity AP_GOV
 DEP_NFC DEP_HH HH_cash_resource arrears_close bank_acquired bank_recovered F_fund
 liquidity_after fin_actual hh_actual nfc_actual AP_NFC AP_FIN AP_ROW AP_HH AP_SS AP_NPISH AP_UNID AP_CLR""".split()
comparisons = {}
for c in ("C1","C2"):
    for a,b in (("E1","E0"),("A","E1"),("B","E1")):
        if c+a in all_annual and c+b in all_annual:
            comparisons[f"{c}{a}-{c}{b}"] = all_annual[c+a][metrics]-all_annual[c+b][metrics]
for e in ("E0","E1","A","B"):
    if "C1"+e in all_annual and "C2"+e in all_annual:
        comparisons[f"C1{e}-C2{e}"] = all_annual["C1"+e][metrics]-all_annual["C2"+e][metrics]
for a,b in (("E1","E0"),("A","E1"),("B","E1")):
    keys = [f"{c}{a}-{c}{b}" for c in ("C1","C2")]
    if all(k in comparisons for k in keys):
        comparisons[f"Cx({a}-{b})"] = comparisons[keys[0]]-comparisons[keys[1]]
pd.concat(comparisons, names=["comparison"]).to_csv(results/"Annual_Delta.csv",float_format="%.12g")
flows = "real_gdp gdp_nominal HH_consumption HH_consumption_real I_firm I_firm_real gg_pb bank_acquired bank_recovered fin_actual hh_actual nfc_actual".split()
summaries=[]
branches=[]
for case, data in all_annual.items():
    for name,g in data.query("year >= 2027").groupby("investment_funding_branch"):
        branches.append((case,name,g.index.min()))
for case,diff in comparisons.items():
    for field in diff:
        y=diff[field].abs()
        for tol in (1e-8, .5):
            branches.append((case,field+" abs > "+str(tol),y.index[y > tol].min()))
    for start in (2027,2049,2055):
        for field in diff:
            values=diff[field].loc[start:2055]
            total=field in flows and start != 2055
            summaries.append((case,start,2055,field,"FLOW_SUM" if total else "2055_VALUE",
                              values.sum(min_count=1) if total else values.iloc[-1]))
pd.DataFrame(summaries,columns=["comparison","from","to","metric","aggregation","delta"]).to_csv(
    results/"Windows.csv",index=False,float_format="%.12g")
pd.DataFrame(branches,columns=["case_or_comparison","branch_or_threshold","first_year"]).to_csv(
    results/"First_Years.csv",index=False)
