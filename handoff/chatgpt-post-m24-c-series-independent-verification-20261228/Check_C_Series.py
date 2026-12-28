"""Independent ledger and solver checks for C-series arms."""
import ast
import csv
import hashlib
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

fixed, runs, b0, out = map(Path,sys.argv[1:])
manifest = {r["path"]:(int(r["bytes"]), r["sha256"]) for r in csv.DictReader((fixed/"Manifest.csv").open())}
prior = pd.read_csv(b0/"Public_Baseline_Annual.csv").set_index(["case","year"])
fixed_cases = pd.read_csv(fixed/"Case_Ledger.csv")
reference = pd.read_csv(fixed/"Annual_Comparison.csv").set_index(["tag","year"])
source_to_tag = fixed_cases.drop_duplicates("source_run").set_index("source_run").tag.to_dict()
status = {tag:int(code) for tag, code in re.findall(r"(?m)^([A-Z0-9_]+) exit=(\d+) ","\n".join(p.read_text() for p in (out/"Logs").glob("*.log") if p.parent==out/"Logs"))}
checks, hashes, metrics, stops, rows, cash_history, annual, trace, corp = [], [], [], [], [], [], [], [], []
start, end = 2027, 2055
solver, div_checks, financial, recipients, portfolio = [], [], [], [], []
job_names=("Independent_Jobs.txt","Remaining_C3_Jobs.txt","Additional_Sensitivity.txt","Additional_Regression.txt","Diagnostic_Seed_Jobs.txt")
for job in dict.fromkeys(line for name in job_names for line in (out/"Config"/name).read_text().splitlines() if line.strip()):
    tag=job.split()[0]
    path=runs/("X_"+tag)
    arm, base=tag.split("_",1)
    if tag not in status:
        rows.append(dict(case=tag,status="IN_PROGRESS" if path.exists() else "NOT_EXECUTED",last_year=None))
        continue
    files=sorted(path.glob("*.csv"))
    for p in files:
        actual=(p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())
        target=manifest.get(f"Raw/{tag}/{p.name}")
        hashes.append(dict(case=tag,file=p.name,bytes=actual[0],sha256=actual[1],
                           comparison="MATCH" if actual==target else "DIFFERENT" if target else "NO_FIXED_FILE"))
    def read(name):
        return pd.read_csv(path/(name+".csv"),low_memory=False)
    def indexed(name):
        return read(name).set_index("year").loc[start:end]
    def check(name,x,limit=1e-8,upper=False):
        a=pd.Series(x,dtype=float)
        maximum=float(a.clip(lower=0).max()) if upper else float(a.abs().max())
        missing=int((~a.map(math.isfinite)).sum())
        checks.append(dict(case=tag,check=name,max_violation=maximum,limit=limit,rows=len(a),missing=missing,
                           result="PASS" if len(a)>0 and missing==0 and maximum<=limit else "FAIL"))
    log=next(path.glob("job/staged/*/Execution.log"),None)
    message=log.read_text(errors="replace") if log else ""
    if status[tag] or not (path/"Kernel_ON_Annual.csv").exists():
        last=re.findall(r"STOP unaccepted year (\d+)",message)
        rows.append(dict(case=tag,status="STOP",last_year=(int(last[-1])-1 if last else None)))
        flow=next(iter(path.rglob("Iterations.csv")),None)
        if flow:
            i=pd.read_csv(flow)
            final=i[i.year==i.year.max()]
            cols=[x for x in ["iteration","phase","branch","cash_fiscal_delta","price_identity_residual",
                              "gdp_residual","household_cash_residual","firm_cash_residual","expenditure_residual",
                              "consumption_residual","income_residual","residual_vector"] if x in final]
            tail=final[cols].tail(120).copy()
            if "residual_vector" in tail:
                values=tail.pop("residual_vector").map(ast.literal_eval)
                tail["max_residual"]=values.map(lambda a:max(map(abs,a)))
                tail["max_residual_position_0based"]=values.map(lambda a:max(range(len(a)),key=lambda j:abs(a[j])))
            trace.extend(tail.assign(case=tag,year=int(final.year.iloc[0])).to_dict("records"))
        stops.append(dict(case=tag,detail=next((s for s in reversed(message.splitlines()) if "STOP" in s),"See solver logs")))
        continue
    k,v,c=(indexed(name) for name in ("Kernel_ON_Annual","Volume_Measure_Annual","Credit_Annual"))
    n=read("Native_Government_Cash").query('account=="GOV_CENTRAL_LOCAL_POOL"').set_index("year").loc[start:end]
    gg=read("Kernel_ON_Fiscal").query('scope=="GENERAL_GOVERNMENT"').set_index("year").loc[start:end]
    ss=read("Native_Government_Cash").query('account=="SOCIAL_SECURITY"').set_index("year").loc[start:end]
    h=indexed("HH_Asset_Annual")
    g=indexed("Government_Market")
    l,r=read("ledger"),read("repayments")
    e=read("enterprise_profit").query('sector=="NFC"').set_index("year")
    i=read("Iterations")
    phase=i.phase.notna() if "phase" in i else pd.Series(False,index=i.index)
    wedge=i[phase].groupby("year").size()
    normal=i[~phase]
    year_count=normal.groupby("year").iteration.max().add(wedge,fill_value=0)
    ordinary=normal.groupby("year").tail(1).set_index("year")
    check("C13Y",year_count,1800)
    check("C13_legacy",i.iteration,1800)
    for year, t in normal.groupby("year"):
        tail = t.tail(120)
        last = tail.iloc[-1]
        if year==2047 or year_count.at[year]>1800:
            for field, limit in (("cash_fiscal_delta",1e-8),("price_identity_residual",1e-12),
                                ("household_cash_residual",1e-8),("firm_cash_residual",1e-8)):
                values = tail[field]
                outside = values.abs().gt(limit)
                solver.append(dict(case=tag,year=year,C13Y=year_count.at[year],field=field,
                    final=last[field],terminal_max_vector=max(map(abs,ast.literal_eval(last.residual_vector))),
                    tail_rows=len(tail),outside=int(outside.sum()),crosses=int(outside.ne(outside.shift()).sum()-1),
                    low=values.min(),high=values.max()))
    check("accepted_original_vector",[max(map(abs,ast.literal_eval(x))) for x in ordinary.residual_vector])
    check("accepted_price",ordinary.price_identity_residual,1e-12)
    check("accepted_cash",ordinary.cash_fiscal_delta)
    check("accepted_expenditure",ordinary.expenditure_residual)
    check("GDP_components",v.gdp_components_residual)
    check("real_resource_ceiling",k.real_volume-k.capacity,1e-8,upper=True)
    check("maintenance_funded_not_above_need",k.F_fin_repl-k.F_repl_wanted,1e-8,upper=True)
    check("GDP_price_bridge",v.real_gdp_constant_price-(v.gdp_nominal-v.price_wedge_in_gdp)/v.deflator)
    check("C29_bank_equity",-c.equity_close,upper=True)
    check("C29_bank_equity_roll", c.equity_open+c.retention_for_equity+c.net_interest_new-c.provision-c.equity_close,1e-8)
    for borrower in ("hh","nfc"):
        check("C27_loan_roll_"+borrower,c["loans_open_"+borrower]+c["executed_"+borrower]-
              c["principal_"+borrower]+c["legacy_loan_net_"+borrower]-c["loans_"+borrower+"_close"],1e-6)
    check("C28_principal_within_repayment_funds",c.principal_nfc-c.repayment_funds_nfc,upper=True)
    check("CB_direct_underwriting",g.boj_underwriting)
    check("C23_gov_cash_conservation",n.deposits_close-n.account_open-n.current_receipts+
          n.current_disbursements-n.old_cash_net-n.financing_net,1e-6)
    def year_sum(frame,col):
        return frame.groupby("year")[col].sum().reindex(range(start,end+1),fill_value=0)
    due=year_sum(l[l.payer.eq("GOV")],"accrued")
    check("C21_government_unpaid_bridge",(n.payables_close-n.payables_open)-
          (due-year_sum(l[l.payee.eq("GOV")],"paid")-year_sum(r[r.payee.eq("GOV")],"paid")
           -n.financing_net-n.account_open+n.deposits_close),1e-8)
    pos=read("Balance_Sheets")
    for label,sector in (("nfc","NFC"),("hh","HH")):
        x=pos[pos.instrument.eq("LOAN")&pos.sector.eq(sector)].set_index("year").loc[start:end]
        check("loan_positions_"+sector,c["loans_"+label+"_close"]-x.close_liability)
    hh=l[~l.item.str.startswith(("capex_purchase","consumption_incl_vat","patient_charge_within_consumption"))]
    rows_fund=indexed("ROW_Funding")
    hh_cash=year_sum(hh[hh.payee.eq("HH")],"paid")-year_sum(hh[hh.payer.eq("HH")],"paid")
    check("HH_consumption_cash",k.HH_native_cash_current-hh_cash-rows_fund.hh_coupon,1e-6)
    ocf=defaultdict(float)
    for frame in (l,r):
        for x in frame.itertuples():
            if x.payer==x.payee:
                continue
            if x.payee=="NFC":
                ocf[x.year]+=x.paid
            if x.payer=="NFC" and x.item!="profit_linked_dividend" and not x.item.startswith("capex_purchase"):
                ocf[x.year]-=x.paid
    div = e.loc[start:end]
    transfer=l[l.item.eq("profit_linked_dividend") & l.payer.eq("NFC")]
    check("nfc_dividend_declaration_to_claim",div.dividend_declared-year_sum(transfer,"accrued"))
    check("nfc_dividend_claim_to_cash",div.explicit_dividend_paid-year_sum(transfer,"paid"))
    for (y, payee), x in l[l.payer.eq("CLR") & l.payee.isin(["HH","NFC","FIN","GOV","SS","ROW","NPISH"]) &
                               l.item.str.startswith("property_income")].groupby(["year","payee"]):
        if y>=2027:
            recipients.append(dict(case=tag,year=y,sector=payee,accrued=x.accrued.sum(),cash=x.paid.sum()))

    uncapped=e[["dividend_proxy"]].dividend_proxy.combine((e.entrepreneurial_profit-e.tax_accrued).clip(lower=0),min)
    expected=pd.Series({year:min(uncapped.at[year],max(ocf[year-1],0)) for year in div.index})
    if "SPE_NFC_DIV=OCF" in job:
        check("dividend_cap_from_prior_cash",div.dividend_declared-expected)
    cf=indexed("Corporate_Funding_Plan")
    prior_nominal=read("Kernel_ON_Annual").set_index("year").gdp_nominal.shift().loc[start:end]
    check("corporate_working_capital_floor_prior_nominal_gdp",
          cf.operating_floor-0.30*367.9669/600*prior_nominal,1e-8)
    check("corporate_discretionary_opening_deposits",
          cf.opening_discretionary-(cf.opening-cf.restricted-cf.operating_floor).clip(lower=0),1e-8)
    check("corporate_self_funds_operating_and_contract_bridge",
          cf.investment_self_funds-(cf.opening_discretionary+cf.operating_cash-cf.contract_commitments).clip(lower=0),1e-8)
    row_resource=path/"ROW_Capacity.csv"
    if row_resource.is_file():
        rc=indexed("ROW_Capacity")
        if "cash_reconciliation_residual" in rc:
            check("ROW_capacity_cash_bridge",rc.cash_reconciliation_residual,1e-8)
    dividend_file=path/"Dividend_Rule_Annual.csv"
    if dividend_file.is_file() and "SPE_NFC_DIV=LINTNER" in job:
        trace_d=indexed("Dividend_Rule_Annual")
        earnings=(e.entrepreneurial_profit-e.tax_accrued).shift().loc[start:end]
        lag_decl=e.dividend_declared.shift().loc[start:end]
        lag_cash=(e.deposits_close-e.deposits_open+e.explicit_dividend_paid+e.explicit_dividend_old_paid)
        lag_cash.at[2026]=e.deposits_close.at[2026]-e.deposits_open.at[2026]+e.dividend_declared.at[2026]
        lag_cash=lag_cash.shift().loc[start:end]
        prev=cf.shift().fillna(0)
        full_floor=prev.operating_floor
        floor = full_floor * (0 if "SPE_NFC_LINTNER_FLOOR=OFF" in job else 1)
        # Determine whether the fixed config explicitly switches the dividend floor off.
        if any("FLOOR" in token and token.endswith(("=OFF","=0")) for token in job.split()):
            floor=full_floor*0
        unfunded=(prev.maintenance_demand-prev.investment_budget).clip(lower=0)
        smooth=(lag_decl+0.3*(0.6*earnings.clip(lower=0)-lag_decl)).clip(lower=0)
        smooth.at[2027]=lag_decl.at[2027]
        cash=(e.deposits_open.loc[start:end]+lag_cash-floor-unfunded).clip(lower=0)
        declared=smooth.combine(cash,min)
        check("lintner_2027_nominal_anchor", [div.dividend_declared.at[2027]-e.dividend_declared.at[2026]])
        check("lintner_previous_accepted_earnings",trace_d.profit_after_tax_prior-earnings)
        check("lintner_prior_deposit_change_before_dividend",trace_d.cash_before_dividend_prior-lag_cash)
        check("lintner_previous_operating_floor",trace_d.operating_floor-floor)
        check("lintner_previous_maintenance_shortfall",trace_d.maintenance_unfunded_prior-unfunded)
        check("lintner_independent_declaration",div.dividend_declared-declared)
        check("lintner_excess_above_clearing_envelope",
              trace_d.div_excess_passed-(div.dividend_declared-div.dividend_proxy).clip(lower=0))
        div_checks.extend(pd.DataFrame(dict(prior_after_tax=earnings,prior_declared=lag_decl,prior_cash_change=lag_cash,
            opening=e.deposits_open.loc[start:end],floor=floor,full_floor=full_floor,maintenance_shortfall=unfunded,
            smooth=smooth,cap=cash,declared=div.dividend_declared,paid=div.explicit_dividend_paid,
            cap_without_floor=(e.deposits_open.loc[start:end]+lag_cash-unfunded).clip(lower=0),
            excess_to_recipients=trace_d.div_excess_passed)).assign(case=tag,year=div.index).to_dict("records"))
    positions=read("Sector_Book")
    loan=positions[positions.instrument.eq("BOJLOAN")].groupby("year")[["asset","liability"]].sum().reindex(k.index,fill_value=0)
    check("CB_loan_sector_book_asset_liability",loan.asset-loan.liability)
    if arm!="OFF3":
        check("CB_loan_sector_book_zero",loan.asset)
    if "facility_draw" in c and arm!="OFF3":
        check("CB_facility_draw_zero",c.facility_draw)
    if "bank_bonds_liquid_at_screen" in c:
        hqla=c.bank_bonds_liquid_at_screen
        check("liquidity_proxy_plus_bonds_less_encumbrance",c.signed_liquidity_at_screen-
              (c.proxy_at_screen+hqla-c.proxy_encumbered-c.liq_min_parameter*c.deposits_at_screen))
        if arm.startswith(("C2","C3")):
            bonds_open=positions[positions.instrument.eq("BOND")&positions.sector.eq("BANK")].set_index("year").asset
            check("hqla_bonds_equal_opening_bank_not_consolidated_fin",
                  hqla-bonds_open.reindex(k.index-1).set_axis(k.index))
        if arm=="C3R":
            u=read("Underwriting_Candidates").query('id=="GOV"').set_index("year")
            room=(5*c.equity_open-hqla).clip(lower=0)
            check("C3R_discretionary_government_purchase_limit",u.approved-room.reindex(u.index),1e-6,upper=True)
        choice=read("Credit_Choice")
        underwrite=read("Underwriting_Candidates")
        portfolio.extend(choice.assign(case=tag,table="CREDIT_CHOICE").to_dict("records"))
        portfolio.extend(underwrite.assign(case=tag,table="UNDERWRITING_CANDIDATES").to_dict("records"))
        financial.extend(pd.DataFrame(dict(signed_liquidity=c.signed_liquidity_at_screen,
            signed_reserve_only=c.signed_reserve_only_liquidity,eligible_bonds=hqla,capital_ratio=c.capital_ratio,
            liquidity_parameter=c.liq_min_parameter,encumbered=c.proxy_encumbered,capital_room=c.cap_capital,
            liquidity_room=c.cap_liquidity,private_requested=c.demand_nfc,private_approved=c.approved_nfc,
            bank_bonds=c.bonds_close,cb_asset=loan.asset)).assign(case=tag,year=c.index).to_dict("records"))
    max_cb=0
    max_collateral_share=0.0
    cb_interest_cum=0.0
    if "cb_draw" in c:
        max_cb=float(c.cb_loan_close.max())
        max_collateral_share=float((c.cb_draw/c.cb_collateral_capacity.replace(0,math.nan)).fillna(0).max())
        cb_interest_cum=float(c.cb_interest.sum())
        check("CB_loan_roll",c.cb_loan_close-c.cb_loan_open-c.cb_draw+c.cb_repaid)
        check("CB_maturity",c.cb_repaid-c.cb_loan_close.shift().fillna(0))
        check("CB_interest",c.cb_interest-.015*c.cb_loan_open)
        check("CB_ceiling",c.cb_draw-c.cb_ceiling,upper=True)
        check("CB_cap_collateral",c.cb_draw-.93*c.cb_bank_bonds_open,upper=True)
        check("CB_collateral_end_of_year",c.cb_loan_close-.93*c.bonds_close,upper=True)
        check("CB_solvent",c.cb_draw.where(c.cb_solvent.ne(1),0))
        check("CB_reserve_loan_interest",c.reserves_close-c.reserves_open_proxy.at[2027]-c.cb_loan_close+c.cb_interest.cumsum())
        re_=read("Bank_Reserve_Entries")
        for key,kind,sign in (("draw","draw",1),("repaid","repayment",-1),("interest","interest",-1)):
            check("CB_ledger_"+key,year_sum(re_[re_.item.eq("central_bank_loan_"+kind)],"signed_proxy_flow")-
                  sign*c["cb_"+key])
        if "SPE_CB_DEMAND=PRIVATE" in job:
            check("CB_government_need_excluded",c.cb_need_for_government)
    personal=path/"Personal_Tax.csv"
    if base.endswith("_N3") and personal.is_file():
        tx=indexed("Personal_Tax")
        check("N3_current_income_tax_displacement",
              tx.displaced-tx.common*tx.transition*tx.coverage,1e-8)
    f=path/"F_Rebate_Annual.csv"
    fr=read("F_Rebate_Annual") if f.exists() else None
    if not base.endswith("_F") and fr is not None and "rebate_booked" in fr:
        check("SQ_N3_F_allocation_inert",fr.rebate_booked.abs()+fr.repayment_paid.abs(),1e-8)
    if fr is not None and "planned_rebate" in fr:
        check("F_planned_rebate_repayment_symmetry",fr.planned_rebate-fr.planned_repayment,1e-6)
        check("F_deferred_roll_planned_vs_executed",
              [fr.planned_rebate.sum()+fr.planned_repayment.sum()-fr.rebate_booked.sum()-
               fr.repayment_paid.sum()-fr.deferred_balance.iloc[-1]],1e-6)
    pay=float(fr.rebate_cash_paid.sum()+fr.repayment_paid.sum()) if fr is not None and "rebate_cash_paid" in fr else None
    deferred=float(fr.deferred_balance.iloc[-1]) if fr is not None and "deferred_balance" in fr else None
    gdp=k.gdp_nominal
    results=pd.DataFrame(dict(real_gdp=v.real_gdp_constant_price,nominal_gdp=gdp,
                  hh_accrual_disposable_income=k.HH_disposable, hh_consumption_real=(k.HH_market_consumption+k.owner_service)/v.deflator,
                  hh_market_consumption_real=v.market_volume_constant_price, hh_cash_receipts=h.cash_receipts,
                  capacity=k.capacity, resource_volume=k.real_volume, desired_volume=k.desired_volume,
                  export_supply_clamp=k.EX_supply_clamp, maintenance_physical_shortfall=k.capital_replacement_shortfall,
                  firm_maintenance_funded=k.F_fin_repl, firm_retention_accrual=div.retention_accrual,
                  hh_consumption_cash_reference=k.HH_native_cash_current,
                  firm_investment_real=k.I_firm/v.deflator, firm_dividends_paid=div.explicit_dividend_paid,
                  gov_unpaid_stock=n.payables_close+ss.payables_close,gov_debt=gg.debt_close, bank_equity=c.equity_close,
                  government_unpaid=n.payables_close,social_unpaid=ss.payables_close,
                  gov_interest=gg.interest_paid,firm_dividends_declared=div.dividend_declared,
                  firm_deposits=div.deposits_close,maintenance_demand=cf.maintenance_demand,
                  maintenance_unfunded=(cf.maintenance_demand-cf.investment_budget).clip(lower=0),
                  firm_credit_request=c.demand_nfc,firm_credit_approval=c.approved_nfc,
                  firm_loans=c.loans_nfc_close,firm_arrears=c.arrears_nfc_close,bank_bonds=c.bonds_close,
                  bank_reserves=c.reserves_close,bank_deposits=c.deposits_close,bank_capital_ratio=c.capital_ratio,
                  bank_signed_liquidity=c.signed_liquidity_at_screen,cb_loan=loan.asset))
    if fr is not None:
        for name in ("planned_rebate","planned_repayment","rebate_booked","repayment_paid","rebate_cash_paid","deferred_balance"):
            if name not in fr:
                continue
            results["f_"+name]=fr.set_index("year")[name]
    annual.extend(results.assign(case=tag,year=k.index).to_dict("records"))
    inv=(k.I_firm/v.deflator).loc[2045:2055]
    threshold=.5*k.I_firm.at[2030]/v.deflator.at[2030]
    cash_history.extend(dict(case=tag,year=year,prior_operating_cash=ocf[year-1],dividend_cap=max(0,ocf[year-1]),
                             declaration=div.at[year,"dividend_declared"],paid=div.at[year,"explicit_dividend_paid"])
                        for year in range(start,end+1))
    if tag in source_to_tag and source_to_tag[tag] in reference.index.get_level_values(0):
        ref=reference.loc[source_to_tag[tag]]
        for key in results.columns.intersection(ref.columns):
            delta=(results[key]-ref[key]).abs()
            metrics.append(dict(case=tag,field=key,max_abs=delta.max(),max_year=delta.idxmax()))
    pub = prior.loc[base] if base in prior.index.get_level_values(0) else None
    def sum_gap(field, column):
        if pub is None: return None
        return float((results[field]-pub[column].loc[start:end]).sum())
    rows.append(dict(case=tag,status="COMPLETE",last_year=end,C13Y=int(year_count.max()),C13=int(i.iteration.max()),
                     minimum_equity=c.equity_close.min(),max_cb=max_cb,
                     reserve_parameter=c.liq_min_parameter.iloc[0],max_cb_collateral_share=max_collateral_share,cb_interest_cum=cb_interest_cum,
                     gov_unpaid_2055=n.payables_close.at[end],social_unpaid_2055=ss.payables_close.at[end],gov_debt_2055=gg.debt_close.at[end],
                     gov_interest_cum=results.gov_interest.sum(),investment_half_years=int((inv<threshold).sum()),
                     investment_zero_years=int(inv.abs().le(1e-8).sum()),
                     consumption_gap_B0=sum_gap("hh_market_consumption_real","consumption_volume"),
                     cash_consumption_reference_gap_B0=sum_gap("hh_consumption_cash_reference","household_consumption_cash_income"),
                     gdp_gap_B0=sum_gap("real_gdp","real_gdp"),dividend_2027=div.at[start,"dividend_declared"],
                     dividend_2055=div.at[end,"dividend_declared"],operating_cash_2026=ocf[2026],
                     last_positive_dividend_year=next((y for y in reversed(div.index) if div.at[y,"dividend_declared"]>1e-8),None),
                     capacity_branch_years=int(ordinary.branch.eq("CAPACITY").sum()),
                     f_rebate_and_repayment_paid=pay,f_deferred_2055=deferred))
for data,name in [(checks,"Independent_Checks.csv"),(hashes,"Independent_Raw_Hashes.csv"),
                  (metrics,"Fixed_Environment_Differences.csv"),(stops,"Stop_Summary.csv"),
                  (rows,"Case_Ledger.csv"),(cash_history,"Dividend_Rebuild.csv"),
                  (annual,"Candidate_Annual.csv"),(trace,"Stop_Iteration_Tail.csv"),(solver,"Solver_Gates.csv"),(div_checks,"Dividend_Independent.csv"),(financial,"Bank_Independent.csv"),(recipients,"Clearing_Property_Recipients.csv"),(portfolio,"Portfolio_Choice.csv")]:
    pd.DataFrame(data).to_csv(out/name,index=False,float_format="%.12g")
