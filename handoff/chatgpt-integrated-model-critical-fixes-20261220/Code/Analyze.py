"""Build fixed-anchor, cash, fiscal and transmission deliverables from native outputs."""
import argparse
from pathlib import Path

import pandas as pd


def read(root, name):
    return pd.read_csv(root / (name + ".csv"))


def annual(root):
    return read(root, "Kernel_ON_Annual").set_index("year")


def reconcile(root, out):
    cash = read(root, "Cash_Annual").set_index("year")
    journal = read(root, "accounting_journal")
    ss_names = ["SS_LTC", "SS_MED", "SS_OTH", "SS_PEN"]
    journal = journal[journal.sector != "SS"].copy()
    ss = journal[journal.sector.isin(ss_names)].drop(columns="sector").groupby("year").sum()
    ss["sector"] = "SS"
    cash["dep_SS"] = cash[["dep_" + name for name in ss_names]].sum(axis=1)
    journal = pd.concat([journal, ss.reset_index()], ignore_index=True)
    # The 2026 opening is a separate fixed-stock initialization. For each
    # endogenous year use the actual prior close on the same FCE cash basis.
    journal = journal[journal.year > 2026].copy()
    journal["opening"] = [cash.at[y-1, "dep_"+s] for y,s in
                          zip(journal.year, journal.sector)]
    journal["closing"] = [cash.at[y, "dep_"+s] for y,s in
                          zip(journal.year, journal.sector)]
    journal["delta"] = journal.closing - journal.opening
    journal["pre_reconciliation_gap"] = journal.delta - journal.cash_net
    journal["residual"] = journal.pre_reconciliation_gap - journal.repayment_net - journal.financing_net
    assert journal.residual.abs().max() <= 1e-6
    journal.sort_values(["year", "sector"]).to_csv(out / "Cash_Reconciliation.csv", index=False)
    return journal.residual.abs().max()


def fiscal(root, out):
    a = annual(root)
    m = read(root,"Government_Market").set_index("year")
    unpaid = read(root,"unpaid_lines").groupby(["year","payer"]).unpaid.sum()
    cash = read(root,"ledger")
    repayment = read(root,"repayments")
    accrual = read(root,"Kernel_ON_Fiscal").set_index(["year","scope"])
    ss = read(root,"Public_SS_Annual").dropna(subset=["deposit_close"])
    rows = []
    for year in a.index[a.index > 2026]:
        for sector, scopes in (("GOV",["CENTRAL","LOCAL"]), ("SS",["SOCIAL_SECURITY"])):
            f = accrual.loc[[(year,name) for name in scopes]]
            ap_names = [sector] if sector == "GOV" else ["SS_PEN","SS_MED","SS_LTC","SS_OTH"]
            issued = f.net_issuance.sum(min_count=1)
            domestic = cash[cash.year.eq(year)]
            paid_out = domestic[domestic.payer.isin(ap_names)]
            paid_in = domestic[domestic.payee.isin(ap_names)]
            old = repayment[repayment.year.eq(year) & repayment.payer.isin(ap_names)].paid.sum()
            fresh = sum(unpaid.get((year,s),0.) for s in ap_names)
            is_gov = sector=="GOV"
            public_orders = paid_out[paid_out.item.str.startswith(
                ("capex_purchase","gov_supplies","ss_inkind_market","ss_inkind_nonmarket"))]
            rows.append(dict(year=year,sector=sector,primary_deficit=-f.pb.sum(),
                deficit_including_net_interest=-(f.pb+f.interest_received-f.interest_paid).sum(),
                current_cash_outflow=paid_out.paid.sum(), current_cash_inflow=paid_in.paid.sum(),
                current_cash_shortfall=paid_out.accrued.sum()-paid_out.paid.sum(),
                scope_uncovered_need=f.uncovered_need.sum(), net_recognized_issuance=issued,
                central_market_executed=m.at[year,"settled"] if is_gov else None,
                central_market_unplaced=m.at[year,"unraised"] if is_gov else None,
                central_above_frame=m.at[year,"above_frame"] if is_gov else None,
                new_unpaid=fresh, old_repaid=old, unpaid_open=a.at[year-1,"AP_"+sector],
                unpaid_close=a.at[year,"AP_"+sector], 
                purchase_invoices=public_orders.accrued.sum(), purchase_cash_paid=public_orders.paid.sum(),
                gov_to_ss_accrued=domestic.loc[domestic.item.eq("gov_to_ss_transfer"),"accrued"].sum(),
                gov_to_ss_paid=domestic.loc[domestic.item.eq("gov_to_ss_transfer"),"paid"].sum()))
    output = pd.DataFrame(rows)
    output["unpaid_roll_residual"] = output.unpaid_close-output.unpaid_open-output.new_unpaid+output.old_repaid
    gov = output.sector.eq("GOV")
    offer = output.loc[gov,"year"].map(m.offer)
    unplaced = output.loc[gov,"year"].map(m.unabsorbed)
    assert (offer - unplaced - output.loc[gov,"central_market_executed"]).abs().max() <= 1e-6
    assert (output.current_cash_shortfall-output.new_unpaid).abs().max() <= 1e-6
    output.to_csv(out/"Fiscal_Decomposition.csv",index=False)
    ss.to_csv(out/"Social_Security_Cash.csv",index=False)
    assert output.unpaid_roll_residual.abs().max() <= 1e-6
    return output


def bridge(root, base, out):
    a = annual(root)
    old = read(base,"Native_Annual_C_NEGATIVE_M05__BACKGROUND")
    old = old[old.policy.eq("SQ")].set_index("year")
    vals = []
    for year in (2026, 2027):
        row=a.loc[year]
        d=row.gdp_nominal/row.real_gdp
        vals.append(dict(year=year,gdp_nominal=row.gdp_nominal,gdp_real=row.real_gdp,
            nominal_per_real=d, household_nominal=row.HH_consumption, npish_nominal=row.C_npish,
            private_consumption_nominal=row.HH_consumption+row.C_npish,
            household_market_nominal=row.get("HH_market_consumption"),
            owner_service_nominal=row.get("owner_service"),
            household_real=row.HH_consumption/d,
            b12_12_household_real=old.at[year,"consumption_real_trn"],
            b12_12_household_nominal_at_agent_price=old.at[year,"consumption_real_trn"]*d,
            fixed_anchor=year==2026))
    pd.DataFrame(vals).to_csv(out/"Anchor_Bridge.csv",index=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("runs","base","out"):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    root=args.runs/"BASE"
    out=args.out
    out.mkdir(parents=True,exist_ok=True)
    a=annual(root)
    assert list(a.index)==list(range(2026,2056))
    assert (a.at[2026,"gdp_nominal"], a.at[2026,"real_gdp"])==(600.,580.)
    assert (a.loc[2027:,"real_gdp"]<=a.loc[2027:,"capacity"]+1e-8).all()
    print("maximum FCE cash identity residual",reconcile(root,out))
    fiscal(root,out)
    bridge(root,args.base,out)
    columns=["gdp_nominal","real_gdp","capacity","desired_real","HH_consumption",
             "I_firm","formation_real","depreciation_real","capital_open","capital_close","X"]
    cases={name:annual(args.runs/name) for name in ("EXPORTS","INVESTMENT")}
    records=[]
    for name,frame in {"BASE":a,**cases}.items():
        for year in (2027,2028):
            records.append(dict(case=name,year=year,**frame.loc[year,columns].to_dict()))
    pd.DataFrame(records).to_csv(out/"S1_Transmission.csv",index=False)
    assert cases["EXPORTS"].at[2027,"real_gdp"] < cases["EXPORTS"].at[2027,"capacity"]
    assert cases["INVESTMENT"].at[2027,"formation_real"] < a.at[2027,"formation_real"]
    assert cases["INVESTMENT"].at[2028,"capacity"] < a.at[2028,"capacity"]
    a.to_csv(out/"SQ_C1_Annual.csv")
    path=args.runs/"C2Sensitivity"
    if (path/"Kernel_ON_Annual.csv").exists():
        annual(path).to_csv(out/"SQ_C2_Annual.csv")
    for name in ("CashWedge","CashRetry"):
        cash=args.runs/name
        if (cash/"Kernel_ON_Annual.csv").exists():
            candidate=out/name
            candidate.mkdir(exist_ok=True)
            diagnostic=annual(cash)
            diagnostic.to_csv(candidate/"SQ_Diagnostic_Annual.csv")
            print(name,"committed years",len(diagnostic),"FCE residual",reconcile(cash,candidate))
            fiscal(cash,candidate)
    replay=args.runs/"REPEAT"
    if (replay/"Kernel_ON_Annual.csv").exists():
        originals=sorted(root.glob("*.csv"))
        identical=sum((replay/p.name).read_bytes()==p.read_bytes() for p in originals)
        print("representative rerun byte-identical CSV",identical,len(originals))
        assert identical==len(originals)


if __name__=="__main__":
    main()
