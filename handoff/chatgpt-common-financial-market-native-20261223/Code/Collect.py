"""Verify fixed OFF bytes, matched trial replay and the native issuance ledger."""
import hashlib
from pathlib import Path
import shutil
import sys
import pandas as pd

TOL=1e-8
FILES=("Kernel_ON_Annual","Government_Market","Government_Bond_Entries","Capacity_Choice",
       "Credit_Choice","Credit_Annual","HH_Asset_Annual","Cash_Annual")
CORE=("real_gdp","gdp_nominal","I_firm","gg_pb","gg_debt")


def hashes(root):
    return {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in root.glob("*.csv")}


def read(root, file):
    return pd.read_csv(root/(file+".csv"), float_precision="round_trip", low_memory=False)


def main(runs, fixed, out):
    old=read(fixed,"Byte_Identity").query("check == 'ON_REPEAT'")
    targets=dict(zip(old.file,old.reference))
    off,on,repeat=(hashes(runs/c) for c in ("CM_OFF","CM_ON","CM_REPEAT"))
    checks=[]
    for label, expected, actual in (("OFF_FIXED",targets,off),("ON_REPEAT",on,repeat)):
        if not expected or not actual:
            raise ValueError((label,"missing raw CSV"))
        for name in sorted(expected.keys()|actual.keys()):
            a,b=expected.get(name),actual.get(name)
            checks.append((label,name,a,b,a==b))
    evidence=pd.DataFrame(checks,columns=["check","file","expected","actual","match"])
    evidence.to_csv(out/"Byte_Identity.csv",index=False)
    if not evidence.query("check == 'ON_REPEAT'").match.all():
        raise ValueError("ON repeat mismatch")

    compatibility=[]
    for name in sorted(off):
        if off[name]==on.get(name):
            compatibility.append((name,"IDENTICAL_BYTES",""))
            continue
        left=read(runs/"CM_OFF",Path(name).stem)
        right=read(runs/"CM_ON",Path(name).stem)
        extra=sorted(set(right)-set(left))
        assert name in ("Government_Market.csv","Underwriting_Accepted.csv"),name
        pd.testing.assert_frame_equal(left,right[left.columns],check_exact=True)
        compatibility.append((name,"IDENTICAL_EXISTING_COLUMNS",",".join(extra)))
    pd.DataFrame(compatibility,columns=["file","status","added_columns"]).to_csv(out/"ON_OFF_Identity.csv",index=False)
    summaries={}
    for case in ("CM_OFF","CM_ON"):
        root=runs/case
        macro=read(root,"Kernel_ON_Annual").set_index("year")
        assert macro.index.tolist()==list(range(2026,2056))
        market=read(root,"Government_Market").set_index("year")
        market=market[~market.index.duplicated()]
        assert (market.settled <= market.offer+TOL).all()
        assert (market.settled-market[["fin_actual","hh_actual","nfc_actual","ins_actual"]].sum(axis=1)).abs().le(TOL).all()
        assert (market.unraised-(market.net_need-market.settled).clip(lower=0.)).abs().le(TOL).all()
        assert market.boj_underwriting.eq(0.).all()
        entries=read(root,"Government_Bond_Entries")
        grouped=entries.groupby(["year","side"]).delta.sum().unstack(fill_value=0.)
        assert (grouped.A-grouped.L).abs().le(TOL).all()
        issue=entries.query("sector == 'GOV' and instrument == 'BOND' and side == 'L'").groupby("year").delta.sum()
        assert (market.settled-issue.reindex(market.index,fill_value=0.)).abs().dropna().le(TOL).all()
        cash=read(root,"Cash_Annual").set_index("year")
        assert cash.bop_ca_financed.eq(0.).all()
        assert (market.government_cash_open-cash.dep_GOV.shift()).dropna().abs().le(TOL).all()
        assert (market.government_cash_close-cash.dep_GOV).dropna().abs().le(TOL).all()
        hh=read(root,"HH_Asset_Annual").set_index("year")
        assert hh.equity_executed.eq(0.).all() and hh.foreign_executed.eq(0.).all()
        assert (hh.deposit_open-hh.deposit_close.shift()).dropna().abs().le(TOL).all()
        audit=read(root,"Underwriting_Accepted")
        assert audit.year.is_unique and audit.audit_commits.eq(1).all()
        assert audit.automatic_funding.eq(0.).all()
        capacity=read(root,"Capacity_Choice").set_index("year")
        used=read(root,"Credit_Choice").groupby("year")[["liq_used","cap_used"]].sum()
        for resource, cost in (("liquidity","liq_used"),("capital","cap_used")):
            difference=capacity[resource+"_before"]-capacity[resource+"_after"]-used[cost]
            assert difference.dropna().abs().le(TOL).all()
        credit=read(root,"Credit_Annual").set_index("year")
        cols=["executed_hh","executed_nfc","approved_hh","approved_nfc","cap_liquidity","cap_capital"]
        for sector in ("hh","nfc"):
            assert (credit["executed_"+sector]-credit["approved_"+sector]).dropna().le(TOL).all()
        assert (market.fin_actual-market.fin_approved).dropna().le(TOL).all()
        assert (market.hh_actual-market.confirmed_hh_cash).dropna().le(TOL).all()
        selection=["offer","fin_actual","hh_actual","nfc_actual","ins_actual","fin_order","hh_order","nfc_order",
                   "fin_approved","hh_approved","nfc_approved","confirmed_hh_cash","settled","unraised",
                   "hh_secondary","bank_deposit_creation"]
        combined=macro[list(CORE)].join(market[selection]).join(credit[cols])
        bank=read(root,"Credit_Choice")
        bank=bank.query("id == 'GOV'").drop_duplicates("year",keep="last").set_index("year")
        combined=combined.join(bank[["requested","approved","reason"]].add_prefix("bank_gov_"))
        combined.to_csv(out/(case+"_Annual.csv"))
        summaries[case]=combined
        for name in FILES:
            path=root/(name+".csv")
            if path.exists():
                shutil.copyfile(path,out/(case+"_"+path.name))
    a,b=summaries.values()
    numeric=a.select_dtypes("number").columns
    (b[numeric]-a[numeric]).to_csv(out/"ON_minus_OFF.csv")
    capacity=read(runs/"CM_ON","Capacity_Choice").set_index("year")
    measures=["liquidity_before","liquidity_after","capital_before","capital_after","gov_allocated"]
    b.join(capacity[measures]).to_csv(out/"Bank_Underwriting_Diagnosis.csv")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
