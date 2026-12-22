"""Collect completed native outcomes and retain any partial execution evidence separately."""
import hashlib
from pathlib import Path
import sys
import pandas as pd

YEARS = list(range(2026,2056))
TOL = 1e-8
MEASURES = ("real_gdp","gdp_nominal","I_firm","capital_close","HH_disposable",
            "cash_delivery_household_consumption","nominal_tax","gg_pb","gg_debt")
CREDIT = ("demand_nfc","approved_nfc","executed_nfc","principal_nfc","arrears_nfc_close")
TRACE = ("opening_nfc_deposit","closing_nfc_deposit","row_old_export_cash_received_by_nfc",
         "row_closing_model_deposit","row_current_export_cash")
ROW = ("issue","nfc_cash_credit","coupon_paid","principal_paid","row_bond_face")


def read(folder,name):
    return pd.read_csv(folder/(name+".csv"),float_precision="round_trip",low_memory=False)


def sha(folder):
    return {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in folder.glob("*.csv")}


def main(runs, work_runs, old_work, new_work, out):
    fixed = pd.concat([read(old_work,"Annual"),read(new_work,"Annual")],ignore_index=True).set_index(["case","year"])
    inputs=read(Path(__file__).parent,"Cases")
    comparison, completed, differences, funding, checks, partial, stopping = [], [], [], [], [], [], []
    def compare(case, other, what):
        lhs, rhs=sha(runs/case),sha(other)
        if not lhs or not rhs:
            return
        assert set(lhs)==set(rhs),(case,set(lhs)^set(rhs))
        for p in sorted(rhs):
            comparison.append(dict(check=what,file=p,expected=rhs[p],actual=lhs[p],match=lhs[p]==rhs[p]))
    compare("CP_ROW_OFF",work_runs/"RF_BOTH","OFF")
    if all((runs/k/"Corporate_Funding_Plan.csv").is_file() for k in ("CP_ROW_BOTH","CP_ROW_REPEAT")):
        a=read(runs/"CP_ROW_BOTH","Kernel_ON_Annual")
        b=read(runs/"CP_ROW_REPEAT","Kernel_ON_Annual")
        if len(a)==len(b)==30:
            compare("CP_ROW_REPEAT",runs/"CP_ROW_BOTH","REPEAT")
    table=pd.DataFrame(comparison)
    table.to_csv(out/"Byte_Identity.csv",index=False)
    if not table.empty:
        assert table.match.all(),table.loc[~table.match,"file"].tolist()
    for c in inputs.itertuples(index=False):
        folder=runs/c.case
        if c.case in ("CP_ROW_OFF","CP_ROW_REPEAT"):
            continue
        if not (folder/"Kernel_ON_Annual.csv").exists():
            stopping.append(dict(case=c.case,last_accepted=None,status="NO_FINAL_OUTPUT"))
            continue
        macro=read(folder,"Kernel_ON_Annual").set_index("year")
        if not list(macro.index)==YEARS:
            partial.append(macro[list(MEASURES)].reset_index().assign(case=c.case))
            stopping.append(dict(case=c.case,last_accepted=int(max(macro.index)),status="INCOMPLETE"))
            continue
        plan=read(folder,"Corporate_Funding_Plan").set_index("year")
        credit=read(folder,"Credit_Annual").set_index("year")
        timing=read(folder,"Intraperiod_Accepted").set_index("year")
        cash=read(folder,"Cash_Annual").set_index("year")
        assert list(plan.index)==YEARS[1:]
        assert cash.bop_ca_financed.eq(0.).all()
        assert (plan.opening-timing.opening_nfc_deposit).abs().le(TOL).all()
        assert (plan.opening-cash.dep_NFC.shift().loc[plan.index]).abs().le(TOL).all()
        assert (plan.deposit_close-cash.dep_NFC.loc[plan.index]).abs().le(TOL).all()
        residual=plan.opening_discretionary+plan.operating_cash-plan.contract_commitments
        assert (residual.clip(lower=0.)-plan.investment_self_funds).abs().le(TOL).all()
        expected=(plan.maintenance_demand+plan.expansion_demand-plan.investment_self_funds-plan.legacy_room).clip(lower=0.)
        assert (expected-credit.demand_nfc.loc[plan.index]).abs().le(TOL).all()
        assert (credit.executed_nfc.loc[plan.index]<=credit.approved_nfc.loc[plan.index]+TOL).all()
        assert (plan.credit_executed-credit.executed_nfc.loc[plan.index]).abs().le(TOL).all()
        core=macro[list(MEASURES)].join(credit[list(CREDIT)]).join(timing[list(TRACE)])
        core=core.join(plan[["operating_floor","opening_discretionary","investment_self_funds",
                            "operating_cash","contract_commitments","expected_operating_cash_lagged"]])
        if (folder/"ROW_Funding.csv").is_file():
            row=read(folder,"ROW_Funding").set_index("year")
            core=core.join(row[list(ROW)].reindex(YEARS,fill_value=0.))
            assert (timing.r2_excluded_year_end_row_settlement.dropna()-row.nfc_cash_credit).abs().le(TOL).all()
        else:
            for k in ROW:
                core[k]=0.
        core["bop_ca_financed"]=cash.bop_ca_financed
        prior=fixed.loc[c.reference]
        common=[k for k in core if k in prior and pd.api.types.is_numeric_dtype(prior[k])]
        delta=core[common]-prior[common]
        years=delta.index[delta.abs().gt(TOL).any(axis=1)]
        checks.append(dict(case=c.case,years=len(core),first_difference=int(years[0]) if len(years) else None,
                           cumulative_real_gdp_difference=delta.real_gdp.sum(),status="PASS"))
        completed.append(core.reset_index().assign(case=c.case,reference=c.reference))
        differences.append(delta.reset_index().assign(case=c.case,reference=c.reference))
        funding.append(plan.reset_index().assign(case=c.case))
    for name, frames in (("Annual",completed),("Annual_Differences",differences),
                         ("Corporate_Funding_Ledger",funding),("Partial_Annual",partial)):
        if frames:
            pd.concat(frames,ignore_index=True).to_csv(out/(name+".csv"),index=False)
    pd.DataFrame(checks).to_csv(out/"Checks.csv",index=False)
    pd.DataFrame(stopping,columns=["case","last_accepted","status"]).to_csv(out/"Execution_Status.csv",index=False)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
