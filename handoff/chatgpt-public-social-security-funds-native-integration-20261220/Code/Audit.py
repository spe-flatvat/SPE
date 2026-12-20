"""Compare the scheme trials to the pinned Business Work J2 outputs."""
import argparse
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
import pandas as pd

TOL=1e-8
SCHEMES={"PEN":"SS_PEN","MED":"SS_MED","LTC":"SS_LTC","OTH":"SS_OTH"}
YEARS=list(range(2026,2056))


def csv(folder,name):
    return pd.read_csv(folder/(name+".csv"))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("runs",type=Path)
    parser.add_argument("fixed",type=Path)
    parser.add_argument("output",type=Path)
    a=parser.parse_args()
    checks=[]
    panels=[]
    schemes=[]
    s0=[]
    repeats=[]
    def check(case,name,value,tol=TOL):
        z=pd.Series(value,dtype=float).abs().max()
        assert z<=tol,(case,name,z,tol)
        checks.append(dict(case=case,check=name,max_abs=z,tolerance=tol))
    fixed=csv(a.fixed,"Annual_Comparison")
    if (a.runs/"C2OFF").is_dir():
        for name in ("ledger.csv","Balance_Sheets.csv","Cash_Annual.csv","BOJ_Entries.csv"):
            assert (a.runs/"C2OFF"/name).read_bytes()==(a.fixed/"C2J2"/name).read_bytes(),name
            check("C2OFF",name+" fixed byte identity",[0.])
    for credit in ("C1","C2"):
        benchmark=credit+"J2"
        base=fixed[fixed.case.eq(benchmark)].set_index("year")
        fixed_cash=csv(a.fixed/benchmark,"Cash_Annual").set_index("year")
        fixed_ledger=csv(a.fixed/benchmark,"ledger")
        for s,sector in SCHEMES.items():
            for metric,direction in (("cash_in", "payee"),("cash_out","payer")):
                p=fixed_ledger[fixed_ledger[direction].eq(sector)]
                observed=p.groupby("year").paid.sum().reindex(YEARS,fill_value=0.)
                key=metric+"_"+sector
                old=fixed_cash.get(key,pd.Series(0.,index=YEARS)).fillna(0.)
                check(benchmark,"S0 "+key,observed-old)
                s0.extend(dict(case=benchmark,year=year,scheme=s,item=metric,paid=value)
                          for year,value in observed.items())
        for mode in ("S1","S2"):
            label=credit+mode
            run=a.runs/label
            out=a.output/label
            out.mkdir(exist_ok=True)
            table=csv(run,"Public_SS_Annual")
            detail=csv(run,"Public_SS_Bilateral")
            cash=csv(run,"Cash_Annual").set_index("year")
            raw=csv(run,"Kernel_ON_Annual").set_index("year")
            fiscal=csv(run,"Kernel_ON_Fiscal").query("scope=='GENERAL_GOVERNMENT'").set_index("year")
            gov=csv(run,"Government_Market").set_index("year")
            assert raw.index.tolist()==YEARS
            check(label,"anchor",raw.loc[2026,["real_gdp","gdp_nominal"]].to_numpy()-[580.,600.])
            check(label,"bilateral payable",detail.unpaid_open+detail.new_unpaid-detail.old_repaid-detail.unpaid_close)
            check(label,"settlement roll",table.cash_residual.fillna(0.))
            check(label,"no reserve draw",table.reserve_draw)
            check(label,"BOP no completion",cash.bop_ca_financed)
            check(label,"BOJ underwriting zero",gov.boj_underwriting+gov.reserves_added)
            for scheme,sector in SCHEMES.items():
                t=table[table.scheme.eq(scheme)].set_index("year")
                check(label,scheme+" carry deposit",t.deposit_open.loc[2027:]-t.deposit_close.shift().loc[2027:])
                for k in ("unpaid_open","unpaid_close","new_unpaid","old_repaid"):
                    if k not in t: t[k]=0.
                check(label,scheme+" carry unpaid",t.unpaid_open.fillna(0.).loc[2027:]-t.unpaid_close.fillna(0.).shift().loc[2027:])
                original=fixed_cash.get("unpaid_"+sector,pd.Series(0.,index=YEARS)).fillna(0.)
                check(label,scheme+" fixed new-flow",t.new_unpaid.fillna(0.)-original)
                check(label,scheme+" finite", (t.cash_paid-t.finite_payment_upper).clip(lower=0.))
            profit=csv(run,"enterprise_profit").query("sector=='NFC'").set_index("year")
            block=raw[["gdp_nominal","real_gdp","HH_disposable","HH_cash_resource","HH_consumption","I_firm",
                       "capacity","capital_close","gg_pb","AP_GOV"]].copy()
            block["fiscal_shortfall"]=fiscal.uncovered_need
            block["gg_pb"]=block.gg_pb.fillna(fiscal.pb)
            block["government_bonds_settled"]=gov.settled
            block["total_arrears"]=cash.payables_close
            block["nfc_profit"]=profit.entrepreneurial_profit
            ledger=csv(run,"ledger")
            assert not (ledger.item.str.startswith("ss_inkind_") & ledger.payee.eq("HH")).any()
            check(label,"J2 no diagnostic setoff",csv(run,"BOJ_Annual").interest_setoff)
            native_claims=detail.groupby("year").unpaid_close.sum().reindex(YEARS,fill_value=0.)
            by_scheme=table[table.scheme.isin(SCHEMES)].groupby("year").unpaid_close.sum()
            check(label,"scheme bilateral total",native_claims-by_scheme)
            # Source label remains unresolved; this is not identified household in-kind cash.
            unresolved=ledger[ledger.payer.isin(SCHEMES.values()) & ledger.payee.eq("UNID")]
            unresolved.to_csv(out/"Unidentified_Scheme_Transactions.csv",index=False)
            block["scheme_cash_benefits"]=ledger[ledger.item.eq("ss_cash_benefits") & ledger.payee.eq("HH")].groupby("year").paid.sum()
            block["government_transfer_cash"]=ledger[ledger.item.eq("gov_to_ss_transfer")].groupby("year").paid.sum()
            for col in ("real_gdp","gdp_nominal","HH_consumption","I_firm","gg_pb","AP_GOV","fiscal_shortfall","total_arrears"):
                check(label,col+" vs fixed",block[col]-base[col])
            it=csv(run,"Iterations").groupby("year").tail(1)
            for col in it.filter(regex="residual$|cash_fiscal_delta"):
                check(label,col,it[col].fillna(0.),1e-12 if col=="price_identity_residual" else TOL)
            panels.append(block.assign(case=label))
            schemes.append(table.assign(case=label))
            for name in ("Public_SS_Annual","Public_SS_Bilateral","repayments","accounting_journal","Government_Market"):
                copyfile(run/(name+".csv"),out/(name+".csv"))
            if mode=="S2":
                s1=a.runs/(credit+"S1")
                for f in sorted(run.glob("*.csv")):
                    assert (s1/f.name).read_bytes()==f.read_bytes(),(label,f.name)
                    check(label,"S1/S2 same "+f.name,[0.])
    leg=pd.concat(schemes,ignore_index=True)
    value=[c for c in leg if c.endswith(("_paid","_accrued")) or c in ("new_unpaid","old_repaid","reserve_draw","cash_received","cash_paid")]
    leg[leg.year>=2027].groupby(["case","scheme"])[value].sum(min_count=1).to_csv(a.output/"Scheme_Cumulative_Flows.csv")
    leg[leg.year==2055].to_csv(a.output/"Scheme_2055_Stocks_and_Flows.csv",index=False)
    pd.DataFrame(s0).to_csv(a.output/"S0_Fixed_Scheme_Cash.csv",index=False)
    annual=pd.concat(panels)
    annual.to_csv(a.output/"Annual_Comparison.csv")
    annual[annual.index>=2027].groupby("case")[["HH_consumption","I_firm","fiscal_shortfall","government_bonds_settled","scheme_cash_benefits","government_transfer_cash"]].sum(min_count=1).to_csv(a.output/"Macro_Cumulative.csv")
    for p in sorted((a.runs/"C2S2").glob("*.csv")):
        assert p.read_bytes()==(a.runs/"REPEAT"/p.name).read_bytes(),p.name
        repeats.append(dict(path=p.name,bytes=p.stat().st_size,sha256=sha256(p.read_bytes()).hexdigest()))
    pd.DataFrame(repeats).to_csv(a.output/"Repeat_Identity.csv",index=False)
    pd.DataFrame(checks).to_csv(a.output/"Checks.csv",index=False)
    print(len(checks),"audit checks;",len(repeats),"repeated CSV")


if __name__=="__main__":
    main()
