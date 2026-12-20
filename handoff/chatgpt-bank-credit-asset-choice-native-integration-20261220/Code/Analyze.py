"""Summarize accepted years and enforce physical and book identities."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

root, output = map(Path, sys.argv[1:3])
runs = root / "bank-runs"
results = output / "Results"
results.mkdir(exist_ok=True)
checks = []
all_annual = {}
government_lines = []
iterations = []
choices = []
reserves = []
external_owners = []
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
    credit_full = load(folder, "Credit_Annual").set_index("year")
    for col in ("bank_nfc_screened", "bank_nfc_screen_reason", "signed_operating_cash", "signed_debt_room",
                "debt_nfc_at_screen", "debt_nfc_limit", "reserves_open_proxy", "reserves_close",
                "bank_cash_flow", "reserve_leak_memo", "bank_reserve_close_residual", "equity_open",
                "equity_close", "deposits_created", "deposits_destroyed", "principal_hh", "arrears_nfc_close",
                "loans_open_nfc", "loans_nfc_close", "legacy_loan_net_nfc"):
        if col in credit_full:
            data[col] = credit_full[col]
    for asset, execution in (("NFC", credit_full.executed_nfc), ("HH", credit_full.executed_hh),
                             ("ROW", ext.bank_acquired), ("GOV", market.fin_actual)):
        trace.loc[trace.id.eq(asset), "executed"] = trace.loc[trace.id.eq(asset), "year"].map(execution)
    trace["unapproved"] = trace.requested-trace.approved
    trace["unexecuted_approval"] = trace.approved-trace.executed
    if "bank_reserve_close_residual" in credit_full:
        record(case, "reserve proxy roll", credit_full.bank_reserve_close_residual)
        record(case, "portfolio execution within approval", (-trace.unexecuted_approval).clip(lower=0))
        record(case, "portfolio approval within request", (-trace.unapproved).clip(lower=0))
        record(case, "screened NFC credit", (credit_full.approved_nfc-credit_full.bank_nfc_screened).clip(lower=0))
    reserves.append(credit_full.assign(case=case).reset_index())
    bookfile = folder/"External_Books.csv"
    if bookfile.stat().st_size > 2:
        books = load(folder, "External_Books")
        external_owners.append(books.assign(case=case))
        row_losses = books.groupby("year").writeoff.sum()
        trace.loc[trace.id.eq("ROW"), "book_writeoff"] = trace.loc[trace.id.eq("ROW"), "year"].map(row_losses).fillna(0.)
    for asset, recovered in (("NFC", credit_full.principal_nfc), ("HH", credit_full.principal_hh), ("ROW", ext.bank_recovered)):
        trace.loc[trace.id.eq(asset), "principal_paid"] = trace.loc[trace.id.eq(asset), "year"].map(recovered)
    record(case, "reserve proxy prior close to opening", credit_full.reserves_open_proxy-credit_full.reserves_close.shift())
    record(case, "equity prior close to opening", credit_full.equity_open-credit_full.equity_close.shift())
    record(case, "NFC loan roll", credit_full.loans_open_nfc+credit_full.legacy_loan_net_nfc+
           credit_full.executed_nfc-credit_full.principal_nfc-credit_full.loans_nfc_close)
    record(case, "loan-created deposits", credit_full.deposits_created-credit_full.executed_total)
    record(case, "principal destroys deposits", credit_full.deposits_destroyed-credit_full.principal_repaid)
    record(case, "portfolio liquidity use", capacity.liquidity_before-capacity.liquidity_after-
           trace.groupby("year").liq_used.sum())
    record(case, "portfolio capital use", capacity.capital_before-capacity.capital_after-
           trace.groupby("year").cap_used.sum())
    data["next_year_capacity"] = data.capacity.shift(-1)
    choices.append(trace.assign(case=case))
    fixed_market = load(folder,"Government_Market")
    record(case,"no BOJ underwriting",fixed_market.boj_underwriting,0)
    record(case,"no added reserves",fixed_market.reserves_added,0)
    record(case,"settled government issue within existing offer", (fixed_market.settled-fixed_market.offer).clip(lower=0))
    record(case,"government offer within existing gross frame", (fixed_market.offer-fixed_market.frame).clip(lower=0))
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
    if "unpaid" not in gov:
        raise ValueError("missing unpaid ledger")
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
    if case[2:4] == "E1":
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
                     ("cash_fiscal_delta",1e-8),("price_identity_residual",1e-12),
                     ("credit_controls_residual",1e-8),("external_controls_residual",1e-8),
                     ("government_market_residual",1e-8),("insurance_market_residual",1e-8),
                     ("boj_receipt_residual",1e-8)):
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
    if case[2:4] == "E1" and (folder/"row_servicing.csv").exists() and (folder/"row_servicing.csv").stat().st_size > 100:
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
    return data

fixed = root / "source/handoff/chatgpt-cross-agent-discontinuity-diagnostic-20261220/Results"
cases = ["C1E0", "C1E1", "C2E1", "C1E0L2A"] + [
    c + "E1" + mode for c in ("C1", "C2") for mode in ("L1", "L2A", "L2B", "L3")]
results_by_case = {}
repeat_files = ["Kernel_ON_Annual", "Cash_Annual", "Credit_Annual", "Credit_Choice",
                "Capacity_Choice", "External_Annual", "ledger", "repayments", "Iterations"]
for case in cases + ["C1E1L3repeat"]:
    folder = runs / case / "equilibrium"
    if not (folder / "Kernel_ON_Annual.csv").exists():
        files = list((runs / case).rglob("Kernel_ON_Annual.csv"))
        if len(files) != 1:
            checks.append((case, "missing native result", 1, 0, "STOP"))
            continue
        folder = files[0].parent
    results_by_case[case] = folder
    data = frame(folder, case)
    if case in ("C1E0","C1E1","C2E1"):
        old = load(fixed, case + "_Trace").set_index("year")
        columns = old.select_dtypes("number").columns.intersection(data.columns)
        if not old[columns].isna().equals(data[columns].isna()):
            checks.append((case, "fixed numeric output NA masks", 1, 0, "FAIL"))
        record(case, "fixed report numeric output", data[columns]-old[columns], 1e-8)
    all_annual[case] = data
if "C1E1L3repeat" in results_by_case:
    for name in repeat_files:
        filename = name + ".csv"
        record("C1E1L3repeat", "exact bytes " + name,
               int((results_by_case["C1E1L3repeat"]/filename).read_bytes() !=
                   (results_by_case["C1E1L3"]/filename).read_bytes()), 0)
    del all_annual["C1E1L3repeat"]
off = runs/"OFF"/"Native_Comparison.csv"
if off.is_file():
    off_data = pd.read_csv(off)
    record("M21_OFF", "363 fields/scopes across 30 years", int(len(off_data) != 363 or not off_data.matched_years.eq(30).all()), 0)
    record("M21_OFF", "fixed reference all fields exact", off_data.max_abs_diff, 0)
else:
    checks.append(("M21_OFF","missing native OFF comparison",1,0,"STOP"))
checks_frame = pd.DataFrame(checks, columns=["case","check","max_abs","tolerance","status"])
checks_frame.to_csv(results/"Checks.csv", index=False)
annual = pd.concat(all_annual, names=["case"])
annual.to_csv(results/"Annual.csv", float_format="%.15g")
annual.loc[annual.index.get_level_values("year") >= 2047].to_csv(results/"Binding_Years.csv", float_format="%.15g")
pd.concat(reserves, ignore_index=True).query("case != 'C1E1L3repeat'").to_csv(results/"Bank_Roll.csv", index=False)
pd.concat(external_owners, ignore_index=True).query("case != 'C1E1L3repeat'").to_csv(results/"External_Claims.csv", index=False)
pd.concat(choices, ignore_index=True).query("case != 'C1E1L3repeat'").to_csv(results/"Portfolio.csv", index=False)
pd.concat(iterations, ignore_index=True).query("case != 'C1E1L3repeat'").to_csv(results/"Accepted_Iterations.csv", index=False)
pd.concat(government_lines, ignore_index=True).query("case != 'C1E1L3repeat'").to_csv(results/"Government_Arrears.csv", index=False)
fields = """real_gdp gdp_nominal HH_consumption_real I_firm_real gg_pb AP_GOV
            bank_acquired bank_recovered F_fund F_realized_replacement F_realized_expansion
            capital_close capacity next_year_capacity demand_nfc approved_nfc executed_nfc
            liquidity_before liquidity_after cash_deposit_nfc_close arrears_close""".split()
diffs = {}
for case in all_annual:
    if len(case) > 4 and case[:4] in all_annual:
        diffs[case] = all_annual[case][fields] - all_annual[case[:4]][fields]
for branch in ("L2B", "L3"):
    c1 = "C1E1" + branch
    c2 = "C2E1" + branch
    if c1 in all_annual and c2 in all_annual:
        diffs[c1+"-"+c2] = all_annual[c1][fields]-all_annual[c2][fields]
pd.concat(diffs, names=["comparison"]).to_csv(results/"Annual_Delta.csv", float_format="%.15g")
flows = "real_gdp gdp_nominal HH_consumption_real I_firm_real gg_pb bank_acquired bank_recovered F_realized_replacement F_realized_expansion demand_nfc approved_nfc executed_nfc".split()
rows=[]
for case, delta in diffs.items():
    for metric in fields:
        values = delta[metric]
        rows.append(dict(comparison=case, metric=metric, y2049=values.loc[2049], y2051=values.loc[2051],
                         y2055=values.loc[2055], sum_2027_2055=values.loc[2027:].sum() if metric in flows else np.nan))
pd.DataFrame(rows).to_csv(results/"Windows.csv",index=False,float_format="%.15g")
