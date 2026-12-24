"""Compare local native runs with fixed Work hashes and Claude cross-environment aggregates."""
import argparse, ast, hashlib
from pathlib import Path
import pandas as pd

TOL=1e-8
PAIRS={"IQ0":"IQ0","IF0":"IF0","IN0":"IN0","IQ02":"IQ02","FLN":"FLN3","DF":"DF"}

def read(root,name):
    return pd.read_csv(root/(name+".csv"),float_precision="round_trip",low_memory=False)

def identity(left,right):
    def files(root):
        return {p.name:(p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest()) for p in root.glob("*.csv")}
    a,b=files(left),files(right)
    return [dict(file=f,actual_size=a.get(f,(None,None))[0],actual_sha256=a.get(f,(None,None))[1],
                 reference_size=b.get(f,(None,None))[0],reference_sha256=b.get(f,(None,None))[1],
                 match=f in a and f in b and a[f]==b[f]) for f in sorted(a.keys()|b.keys())]

def main():
    parser=argparse.ArgumentParser()
    for arg in ("runs","work_base","claude","out"):
        parser.add_argument(arg,type=Path)
    a=parser.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    published=read(a.claude/"Data","Annual_Comparison")
    assert len(published)==1189 and published.case.nunique()==41
    assert not published.duplicated(["case","year"]).any()
    assert all(list(d.year)==list(range(2027,2056)) for _,d in published.groupby("case"))
    assert published.hh_primary_income.isna().all()
    runs,checks,comparisons,lineages,digests=[],[],[],[],[]
    for tag, ref in PAIRS.items():
        root=a.runs/tag
        if not (root/"Kernel_ON_Annual.csv").is_file():
            runs.append(dict(case=tag,status="NO_COMMITTED_CSV",years=0))
            continue
        for raw in sorted(root.glob("*.csv")):
            digests.append(dict(case=tag,file=raw.name,bytes=raw.stat().st_size,
                                sha256=hashlib.sha256(raw.read_bytes()).hexdigest()))
        k=read(root,"Kernel_ON_Annual").set_index("year")
        cash=read(root,"Cash_Annual").set_index("year")
        credit=read(root,"Credit_Annual").set_index("year")
        market=read(root,"Government_Market").set_index("year")
        row=read(root,"ROW_Capacity").set_index("year")
        claim=read(root,"Claim_Roll")
        book=read(root,"Balance_Sheets")
        ledger=read(root,"ledger")
        tax=read(root,"Policy_Tax").set_index("year")
        ext=read(root,"External_Finance_Annual").set_index("year")
        scopes=read(root,"Native_Government_Scopes")
        positions=read(root,"External_Annual").set_index("year")
        acquisitions=read(root,"External_Acquisitions")
        iteration=read(root,"Iterations").groupby("year").tail(1).set_index("year")
        end=int(k.index.max())
        runs.append(dict(case=tag,status="COMPLETE" if end==2055 else "LIMITED_STOP",
                         years=len(k),last=end,real_gdp_last=k.real_gdp.iloc[-1],
                         first_deposit_below_1=next(iter(cash.loc[(cash.index>=2030)&(cash.dep_NFC<1)].index),None)))
        def check(name, values, tol=TOL):
            x=pd.Series(values).dropna()
            maximum=x.abs().max()
            checks.append(dict(case=tag,check=name,count=len(x),max_abs=maximum,tol=tol,
                               status="PASS" if len(x) and maximum<=tol else "DIFFERENCE" if len(x) else "NO_DATA"))
        check("contiguous_accepted_years",[int(list(k.index)!=list(range(2026,end+1)))],0)
        check("current_cash_conservation",cash.filter(regex="^cash_in_").sum(axis=1)-cash.filter(regex="^cash_out_").sum(axis=1))
        check("claim_roll",claim.open+claim.accrued+claim.acquired-claim.transferred-claim.repaid-claim.extinguished-claim.close)
        check("forced_claim_extinguishment",claim.extinguished,0)
        check("government_issue",market.fin_actual+market.hh_actual+market.nfc_actual+market.ins_actual+market.unabsorbed-market.offer)
        check("government_fin_within_approval",(market.fin_actual-market.fin_approved).clip(lower=0))
        check("BOJ_underwriting",market.boj_underwriting,0)
        check("new_reserve_creation_from_issue",market.reserves_added,0)
        check("BOP_automatic_funding",cash.bop_ca_financed,0)
        check("ROW_deposit_roll",row.close_actual-row.opening_actual-row.opening_financing-row.incoming_cash+row.outgoing_cash)
        check("ROW_deposit_carry",row.opening_actual-row.close_actual.shift())
        check("aggregate_balance_sheet",book.loc[book.instrument.isin(["DEP","LOAN","BOND","FUND"])].assign(
              net=lambda x:x.close_asset-x.close_liability).groupby(["year","instrument"]).net.sum())
        check("no_double_interest",credit.net_interest_new)
        check("GDP_cash_expenditure",k.gdp_nominal-k.cash_delivery_gdp_expenditure)
        last=iteration.loc[iteration.index.isin(k.index)]
        check("accepted_last_mapping_residual",last.residual_vector.map(lambda v: max(map(abs,ast.literal_eval(v)))))
        check("accepted_last_cash_residual",last.cash_fiscal_delta)
        check("accepted_iterations_over_1800",(last.iteration-1800).clip(lower=0),0)
        if tag=="IF0":
            expected_standard=pd.Series({y:.10 if y<2030 else .08 if y<2033 else .05 for y in tax.index})
            expected_food=pd.Series({y:.01 if y<2030 else .08 if y<2033 else .05 for y in tax.index})
            check("F_baseline_existing_standard_tax_schedule",tax.rate_standard-expected_standard)
            check("F_baseline_existing_food_tax_schedule",tax.rate_food-expected_food)

        check("ROW_paid_within_eligible_resources",(row.clearing_payment-row.eligible_opening-row.eligible_cash).clip(lower=0))
        bought=positions.investor_acquired+positions.bank_acquired
        check("external_buying_within_joint_cap",(bought-positions.common_cap).clip(lower=0))
        check("external_buying_within_due",(bought-positions.due_eligible).clip(lower=0))
        check("external_holdings_roll",positions.investor_open+positions.bank_open+bought
              -positions.investor_recovered-positions.bank_recovered+positions.valuation
              -positions.investor_close-positions.bank_close)
        check("external_transfer_no_created_funds",positions.external_cash_created,0)
        if not acquisitions.empty:
            issued=acquisitions.groupby("year").acquired.sum().reindex(bought.index,fill_value=0.)
            check("external_transfer_matches_acquisition_detail",issued-bought)
        if "lin_release" in row:
            dom,foreign=row.lin_domestic_origin_in,row.lin_row_origin_in
            carry=cash.dep_CLR.shift().reindex(row.index)
            weight=dom/(dom+foreign).where(dom+foreign>0)
            release=pd.concat([weight.fillna(0.)*row.lin_clr_to_row,dom],axis=1).min(axis=1)
            pool=dom+foreign+row.lin_other_origin_in+carry-row.lin_clr_to_domestic-row.lin_clr_to_row
            check("CLR_pool_with_previous_deposit",pool)
            check("CLR_domestic_weight",weight.fillna(0.)-row.lin_w)
            check("CLR_attributed_release",release-row.lin_release)
            check("CLR_other_origin",row.lin_other_origin_in)
            check("ROW_released_funds_nonnegative",row.lin_release.clip(upper=0))
            lineages.append(pd.DataFrame(dict(case=tag,year=row.index,prior_close=carry.values,
                domestic_in=dom.values,row_origin_excluded=foreign.values,
                domestic_weight=weight.fillna(0.).values,release=release.values,pool_residual=pool.values)))
        exports=ledger.loc[ledger.payer.eq("ROW")&ledger.payee.eq("NFC")&ledger.item.eq("exports")].groupby("year").accrued.sum()
        check("external_export_order_record",exports-ext.current_export_cash-ext.export_new_unpaid)
        prior=published.loc[published.case.eq(ref)].set_index("year")
        metrics={
            "gdp_nominal":k.gdp_nominal,"gdp_real":k.real_gdp,"hh_disposable_accrual":k.HH_disposable,
            "hh_cash_income_Yd":k.HH_Yd,"hh_cash_resource":k.HH_cash_resource,"hh_consumption":k.HH_consumption,
            "nfc_capex":k.NFC_capex,"hh_capex":k.HH_capex,"nfc_deposit":cash.dep_NFC,
            "nfc_loans_close":credit.loans_nfc_close,"nfc_credit_demand":credit.demand_nfc,
            "nfc_credit_approved":credit.approved_nfc,"bank_liquidity_cap":credit.cap_liquidity,
            "bank_liquidity_ratio":credit.liquidity_ratio,"bank_capital_ratio":credit.capital_ratio,
            "fin_deposit":cash.dep_FIN,"tax_rate_standard":tax.rate_standard,"tax_rate_food":tax.rate_food,
            "nominal_tax":k.nominal_tax,"gov_debt_gg":k.gg_debt,
            "gov_unfunded_central_local":scopes.loc[scopes.scope.isin(["CENTRAL","LOCAL"])].groupby("year").funding_uncovered.sum(),
            "gov_payable_close":claim.loc[claim.debtor.eq("GOV")].groupby("year").close.sum().reindex(k.index,fill_value=0.),
            "all_new_unpaid":cash.new_unpaid,"all_repaid":cash.repaid,
            "row_debtor_close":claim.loc[claim.debtor.eq("ROW")].groupby("year").close.sum(),
            "export_order":exports,"export_new_unpaid":ext.export_new_unpaid,"export_recovery":ext.export_old_recovery,
            "row_payment":row.clearing_payment,"row_restricted_deposit":row.restriction_close,
            "iterations":iteration.iteration+1,
            "max_residual_last_iter":iteration.filter(regex="_residual$").abs().max(axis=1),
        }
        for key, series in metrics.items():
            reference=prior[key]
            actual=series.reindex(reference.index)
            valid=actual.notna()&reference.notna()
            diff=(actual-reference).loc[valid].abs()
            # Compare to the ten-significant-digit published representation
            # independently of the model's accounting tolerance.
            rounded=actual.loc[valid].map(lambda x:float(format(x,".10g")))
            differences=(rounded-reference.loc[valid]).abs()
            magnitude=reference.loc[valid].abs()
            import numpy as np
            half_step=(.5*10.**(np.floor(np.log10(magnitude.where(magnitude>0)))-9)).fillna(0.)
            comparisons.append(dict(case=tag,reference=ref,metric=key,matched_years=int(valid.sum()),
                 beyond_publication_rounding_and_model_noise=int((diff>half_step+TOL).sum()),
                 missing_mismatches=int((actual.isna()^reference.isna()).sum()),
                 max_abs=diff.max(),cells_different_at_10_significant_digits=int((differences>0).sum()),
                 above_accounting_tolerance=int((diff>TOL).sum())))
    for name, rows in (("Raw_Digests",digests),("Execution",runs),("Independent_Checks",checks),("Claude_Cell_Comparison",comparisons),
                       ("SQ_Reference_Identity",identity(a.runs/"IQ0",a.work_base)),
                       ("SQ_Repeat_Identity",identity(a.runs/"IQ02",a.runs/"IQ0"))):
        pd.DataFrame(rows).to_csv(a.out/(name+".csv"),index=False)
    if lineages:
        pd.concat(lineages,ignore_index=True).to_csv(a.out/"CLR_Reconstruction.csv",index=False)

if __name__=="__main__":
    main()
