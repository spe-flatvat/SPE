"""Independent checks over public model identities and local run files."""
import argparse
import ast
import csv
import hashlib
import math
from pathlib import Path

import pandas as pd

TOL = 1e-8
CASES = ("OFF","E","A","B","CRR","CRP","CR","INTEGRATED")

def read(directory, name):
    return pd.read_csv(directory/(name+".csv"), float_precision="round_trip", low_memory=False)

def adverse_history(credit):
    """Use period-opening exposures and net movements, not gross loss events."""
    outstanding = credit["incremental_loans_close"]
    arrears = credit["arrears_nfc_close"]
    changes = arrears.diff().fillna(arrears)
    eligible_delta = changes.where(changes.abs() > 1e-9, 0.)
    # This model's opening exposure history uses NFC incremental principal.
    exposure = outstanding.shift(fill_value=0.).cumsum().shift(fill_value=0.)
    into = eligible_delta.clip(lower=0.).cumsum().shift(fill_value=0.)
    out = -eligible_delta.clip(upper=0.).cumsum().shift(fill_value=0.)
    annual = (into/exposure.where(exposure > 1e-12)).fillna(0.).clip(0.,1.)
    cumulative = (1.-(1.-annual)**5).clip(lower=.001)
    loss = .5*(1.-(out/into.where(into>1e-12)).fillna(0.).clip(0.,1.))
    return cumulative, loss, (cumulative*loss/5.).clip(lower=.0001)

def hashes(root):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.glob("*.csv")}

def main():
    parser = argparse.ArgumentParser()
    for arg in ("runs","baseline","claude_results","out"):
        parser.add_argument(arg,type=Path)
    parser.add_argument("--ea-results",type=Path)
    parser.add_argument("--bank-results",type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    check_rows, cases, cross, identity = [], [], [], []
    fixed = read(args.claude_results,"Case_Summary")
    fixed["year_num"] = pd.to_numeric(fixed.year, errors="coerce")
    other={}
    if args.ea_results:
        other["E"]=other["A"]=read(args.ea_results,"Case_Summary")
    if args.bank_results:
        other["B"]=read(args.bank_results,"Case_Summary")
    for tag in CASES:
        directory=args.runs/tag
        if not (directory/"Kernel_ON_Annual.csv").exists():
            cases.append(dict(case=tag, status="NO_COMMITTED_CSV", accepted_years=0))
            continue
        core=read(directory,"Kernel_ON_Annual").set_index("year")
        g=read(directory,"Government_Market").set_index("year")
        cash=read(directory,"Cash_Annual").set_index("year")
        credit=read(directory,"Credit_Annual").set_index("year")
        credit=credit.loc[credit.status.ne("FIXED_ANCHOR")]
        choice=read(directory,"Credit_Choice")
        cap=read(directory,"Capacity_Choice").set_index("year")
        invoice=read(directory,"Bank_Interest_Invoices")
        cohort=read(directory,"Credit_Cohorts")
        stocks=read(directory,"Balance_Sheets")
        funds=read(directory,"Corporate_Funding_Plan").set_index("year")
        last=int(core.index.max())
        stop={}
        if last<2055 and (directory/"Iterations.csv").is_file():
            attempts=read(directory,"Iterations")
            attempts=attempts.loc[attempts.year>last]
            if not attempts.empty:
                ending=attempts.iloc[-1]
                residual=ending.get("residual_vector")
                stop=dict(stopped_year=int(ending.year), final_iteration=int(ending.iteration),
                          max_map_residual=max(map(abs,ast.literal_eval(residual))) if isinstance(residual,str) else None,
                          finance_residual=ending.get("cash_fiscal_delta"))
        cases.append(dict(case=tag, status="COMPLETE" if last==2055 else "LIMITED_STOP",
                          accepted_years=len(core), final_year=last, real_gdp_last=core.real_gdp.iloc[-1],
                          new_nfc_lending=credit.executed_nfc.sum(),
                          bank_bonds_2037=g.fin_actual.get(2037),
                          unraised_2037=g.unraised.get(2037),**stop))
        def check(name, values, limit=TOL):
            finite=pd.Series(values).dropna()
            maximum=finite.abs().max()
            check_rows.append(dict(case=tag, test=name, count=len(finite),
                                   max_abs=maximum, tolerance=limit,
                                   status="PASS" if len(finite) and maximum<=limit else
                                          "NO_DATA" if finite.empty else "DIFFERENCE"))
        check("accepted_span", [int(list(core.index)!=list(range(2026,last+1)))],0)
        check("issue_face", g.fin_actual+g.hh_actual+g.nfc_actual+g.ins_actual+g.unabsorbed-g.offer)
        check("boj_auto_underwriting",g.boj_underwriting,0)
        check("bop_auto_financing",cash.bop_ca_financed,0)
        check("liquidity_limit",(choice.groupby("year").liq_used.sum()-cap.liquidity_before).clip(lower=0))
        check("capital_limit",(choice.groupby("year").cap_used.sum()-cap.capital_before).clip(lower=0))
        check("portfolio_screen",(choice.approved-choice.screened).clip(lower=0))
        check("loan_execution_above_approval",(credit.executed_nfc-credit.approved_nfc).clip(lower=0))
        check("interest_potential",invoice.potential-invoice.rate*invoice.stock_open)
        check("interest_cash_plus_unpaid",invoice.cash+invoice.unpaid-invoice.accrued)
        check("double_booked_interest",credit.net_interest_new)
        balanced=stocks[stocks.instrument.isin(["DEP","LOAN","BOND","FUND"])].groupby(["year","instrument"])[["close_asset","close_liability"]].sum()
        check("assets_and_liabilities",balanced.close_asset-balanced.close_liability)
        check("cash_delivery_gdp",core.gdp_nominal-core.cash_delivery_gdp_expenditure)
        nfc=cohort[cohort.borrower.eq("NFC")].copy()
        nfc["remaining"]=nfc.original-nfc.paid_to_date
        check("nfc_cohort_principal", nfc.remaining-nfc.normal-nfc.overdue)
        if tag=="E":
            price_floor=funds.operating_floor.shift()*core.gdp_nominal.shift()/core.gdp_nominal.shift(2)
            expected=funds.operating_cash.shift().rolling(3,min_periods=1).mean()
            previous_cash=funds.opening.clip(lower=0)-price_floor
            own=(previous_cash.clip(lower=0)+expected-credit.opening_due_nfc-credit.scheduled_nfc).clip(lower=0)
            check("expectation_opening_own_funds",funds.opening_planned_own-own)
            planned=(funds.maintenance_demand+funds.expansion_demand).shift()
            request=(planned-own-funds.legacy_room.shift()).clip(lower=0.)
            check("expectation_opening_loan_application",funds.opening_application-request)
        if tag=="A":
            ratios=choice[(choice.screened>TOL)&(choice.approved>TOL)&choice["rank"].gt(0)].copy()
            ratios["common_share"]=ratios.approved/ratios.screened
            check("proportional_share_for_joint_discretionary_orders",
                  ratios.groupby("year").common_share.agg(lambda g:g.max()-g.min() if len(g)>1 else math.nan))
        if tag.startswith("CR"):
            # Separate NFC from the consolidated incremental stock using the cohort roll.
            model=credit.copy()
            model["incremental_loans_close"]=nfc.groupby("year").remaining.sum().reindex(model.index,fill_value=0.)
            pcum,lgd,el=adverse_history(model)
            check("opening_credit_history_pcum",credit.cr_pcum-pcum)
            check("loss_given_censored",credit.cr_loss_given-lgd)
            check("annual_expected_loss",credit.cr_el-el)
            quote=(.0056+.0004+el).clip(lower=.0061) if tag!="CRR" else .0061
            check("loan_quote",credit.cr_quote-quote)
            if tag!="CRR":
                nfc["premium"]=nfc.remaining*(nfc.origin.map(credit.cr_quote).fillna(.0061)-.0061).clip(lower=0)
                predicted=nfc.groupby("year").premium.sum()
                predicted.index+=1
                nfc_invoice=invoice[invoice.payer.eq("NFC")&invoice.kind.eq("loan")].set_index("year")
                expected_premium=predicted.reindex(nfc_invoice.index,fill_value=0.)
                check("premium_at_open_cohort_not_current_quote",nfc_invoice.stock_open*(nfc_invoice.rate-.0061)-expected_premium)
                bilateral=read(directory,"ledger").query("payer == 'NFC' and payee == 'FIN' and item == 'direct_loan_interest'").groupby("year")[["accrued","paid"]].sum()
                check("interest_claim_matches_cash_ledger",nfc_invoice.accrued-bilateral.accrued)
                check("interest_paid_matches_cash_ledger",nfc_invoice.cash-bilateral.paid)
            if tag=="CR":
                rho=credit.cr_hurdle_rho
                reference=(core.os_nfc/core.capital_close).shift()
                check("prior_accepted_operating_return",rho-reference)
                rejected=(rho.notna()&(rho<credit.cr_quote-1e-15)).astype(int)
                check("firm_hurdle_indicator",credit.cr_hurdle_declined-rejected,0)
                check("zero_request_after_refusal",credit.loc[rejected.eq(1),"demand_nfc"],0)
        cv="CR0" if tag=="OFF" else tag
        prior=fixed.loc[fixed.case.eq(cv)&fixed.year_num.notna()].set_index("year_num")
        if not prior.empty:
            for key, actual in (("real_gdp",core.real_gdp),("investment",funds.investment),
                                ("bank_bond_executed",g.fin_actual),("gov_unraised",g.unraised),
                                ("nfc_loan_executed",credit.executed_nfc)):
                diff=(actual-prior[key]).dropna().abs()
                cross.append(dict(case=tag, reference="CR_fixed", metric=key, matched_years=len(diff),
                                  max_absolute_difference=diff.max(),
                                  years_above_model_tolerance=int((diff>TOL).sum())))
        if tag in other:
            prior=other[tag].loc[lambda r:r.case.eq(tag)].copy()
            prior["year_num"]=pd.to_numeric(prior.year,errors="coerce")
            prior=prior.dropna(subset=["year_num"]).set_index("year_num")
            fields={"real_gdp":core.real_gdp,"investment":funds.investment,"gov_unraised":g.unraised}
            fields["bank_bond_executed" if tag=="B" else "bank_gov_actual"]=g.fin_actual
            fields["nfc_loan_approved" if tag=="B" else "credit_approval"]=credit.approved_nfc
            for key,actual in fields.items():
                diff=(actual-prior[key]).dropna().abs()
                cross.append(dict(case=tag, reference="B_BF_fixed" if tag=="B" else "E_A_fixed", metric=key, matched_years=len(diff),
                                  max_absolute_difference=diff.max(),
                                  years_above_model_tolerance=int((diff>TOL).sum())))
        if tag=="OFF":
            base,new=hashes(args.baseline),hashes(directory)
            for name in sorted(base.keys()|new.keys()):
                identity.append(dict(file=name,match=base.get(name)==new.get(name),
                                     candidate_sha256=new.get(name),fixed_runtime_sha256=base.get(name)))
    repeat=[]
    if (args.runs/"INTEGRATED"/"Kernel_ON_Annual.csv").is_file():
        left,right=hashes(args.runs/"OFF"),hashes(args.runs/"INTEGRATED")
        for name in sorted(left.keys()|right.keys()):
            repeat.append(dict(file=name, match=left.get(name)==right.get(name),
                               off_sha256=left.get(name),repeat_sha256=right.get(name)))
    variants=[]
    if all((args.runs/c/"Kernel_ON_Annual.csv").exists() for c in ("B","CRR")):
        left,right=hashes(args.runs/"B"),hashes(args.runs/"CRR")
        for name in sorted(left.keys()|right.keys()):
            variants.append(dict(file=name, match=left.get(name)==right.get(name)))
    for name,rows in (("B_CRR_Identity",variants),("Repeat_Identity",repeat),("Validation",check_rows),("Cases",cases),("Baseline_Identity",identity),
                      ("Claude_Numeric_Comparison",cross)):
        pd.DataFrame(rows).to_csv(args.out/(name+".csv"),index=False)

if __name__=="__main__":
    main()
