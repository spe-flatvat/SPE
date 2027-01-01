"""Read fixed and locally generated raw originals, without importing Claude's checks."""
import csv
import hashlib
import re
from pathlib import Path

import pandas as pd


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path, name):
    return pd.read_csv(path / f"{name}.csv").set_index("year").loc[2027:2055]


def main():
    old = Path("../m25f")
    inp, out = Path("fixed"), Path("delivery")
    manifests = {
        "CAL": pd.read_csv(inp/"Manifest.csv").set_index("path"),
        "M25e": pd.read_csv(old/"fixed/Manifest.csv").set_index("path"),
        "Work": pd.read_csv(old/"delivery/Manifest.csv").set_index("path"),
    }
    prior_annual = old/"delivery/Independent_Annual.csv"
    ref = manifests["Work"].loc[prior_annual.name]
    assert (prior_annual.stat().st_size, sha(prior_annual)) == (ref["bytes"], ref["sha256"])
    official_records=[]
    e=old/"stage-audit/stages/bank_cb"
    changes=[p.name for p in e.iterdir() if p.is_file() and sha(p)!=sha(Path("run/stages/bank_cb",p.name))]
    assert changes==["M25E.py"],changes
    new=Path("run/stages/bank_cb/M25E.py")
    assert new.read_bytes()==Path("fixed/code/M25E.py").read_bytes()
    from difflib import unified_diff
    observed=''.join(unified_diff((e/"M25E.py").read_text().splitlines(True),new.read_text().splitlines(True))).splitlines()[2:]
    expected=Path("fixed/code/M25E_vs_M25e.diff").read_text().splitlines()[2:]
    assert observed==expected
    stk=Path("delivery/settings/Executed.txt")
    def jobs(path):
        return {p[0]:(p[1],dict(x.split("=",1) for x in p[2:])) for line in path.read_text().splitlines() if (p:=line.split())}
    prev=jobs(old/"delivery/settings/jobs_A.txt")
    hbs=jobs(old/"delivery/settings/jobs_H.txt")
    for tag,(policy,params) in jobs(stk).items():
        assert not ({"SPE_M25B_MAXIT","SPE_M25F_RENT","SPE_RESEARCH_FX_RECYCLE"} & params.keys())
        assert (params.get("SPE_F_REPAY_FUNDABLE")=="LEDGER")==(policy=="F")
        v,c=tag.split("_",1)
        key=({"CAL":"V6","CALC":"V6C","CH047":"V6","CH066":"V6"}.get(v,v))+"_"+c
        oldpolicy,before=(hbs if v=="HBS" else prev)[key]
        diff={k for k in before.keys()|params.keys() if before.get(k)!=params.get(k)}
        assert policy==oldpolicy and diff==({"SPE_M25E_SPLIT","SPE_M25E_DELTA"} if v in {"CAL","CALC","CH047","CH066"} else set()),(tag,diff)
        for flag in ("SPE_M25C_NORMAL","SPE_M25C_DAMAGE"):
            assert params.get(flag)==before.get(flag)
        official_records.append(dict(tag=tag,reference=key,changed=";".join(sorted(diff)),risk=params.get("SPE_RISK_CASE"),growth=params.get("SPE_AC_GROWTH"),divsolve=params.get("SPE_M25E_DIVSOLVE")))
    pd.DataFrame(official_records).to_csv(out/"Configuration_Check.csv",index=False)
    raw_validation=[]
    raw_summaries=[]
    for p in sorted(Path("source-raw").glob("*/*.csv")):
        tag=p.parent.name
        family="M25e" if re.match(r"V[12]_",tag) else "CAL"
        r=manifests[family].loc[f"raw/{tag}/{p.name}"]
        assert (p.stat().st_size,sha(p))==(r["bytes"],r["sha256"]),p
        raw_validation.append(dict(source=family,path=f"raw/{tag}/{p.name}",bytes=p.stat().st_size,sha256=sha(p)))
    for path in sorted(Path("source-raw").iterdir()):
        if not all((path/x).is_file() for x in ("Kernel_ON_Annual.csv","Volume_Measure_Annual.csv")):
            continue
        k=read(path,"Kernel_ON_Annual")
        v=read(path,"Volume_Measure_Annual")
        assert v.index.equals(k.index) and len(k)==29
        r=dict(tag=path.name,real_gdp=v.real_gdp_constant_price.sum(),
               domestic_market=(v.market_volume_constant_price*(1-v.import_share)).sum(),
               imputed_rent=(k.owner_service/v.deflator).sum(),depreciation=k.depreciation_real.sum(),
               firm_investment=(k.capital_firm_real*k.capital_price/v.deflator).sum(),
               demand_bound_years=int((k.capacity-k.real_volume>1e-6).sum()))
        raw_summaries.append(r)
    pd.DataFrame(raw_validation).to_csv(out/"Fixed_Raw_Verification.csv",index=False)
    pd.DataFrame(raw_summaries).to_csv(out/"i033_Raw_Observations.csv",index=False)
    decomposed=[]
    for label,root,prefixes in [("CAND",old/"stage-audit/runs",("V6","V6C")),("CAL",Path("run/runs"),("CAL","CALC"))]:
        for c in ("ZERO_SQ","ZERO_F","ZERO_N3","M05_SQ","M05_F","M05_N3"):
            stats=[]
            for prefix in prefixes:
                raw=root/f"X_{prefix}_{c}"
                if not (raw/"Kernel_ON_Annual.csv").is_file():
                    break
                k=read(raw,"Kernel_ON_Annual")
                r=read(raw,"Risk_Events") if (raw/"Risk_Events.csv").exists() else pd.DataFrame(index=k.index)
                if len(k)!=29:
                    break
                recon=r.reindex(k.index).get("private_recon_delivered_real",pd.Series(0.,index=k.index)).fillna(0.)
                total=k.capital_firm_real
                stats.append(dict(firm=total.sum(),restoration=recon.sum(),ordinary=(total-recon).sum(),
                                  expansion_wanted=(k.F_exp_wanted/k.capital_price).sum()))
            if len(stats)==2:
                decomposed.append(dict(model=label,case=c,**{k:stats[0][k]-stats[1][k] for k in stats[0]}))
    pd.DataFrame(decomposed).to_csv(out/"i034_Raw_Decomposition.csv",index=False)
    recovery=[]
    for c in ("ZERO_SQ","ZERO_F","ZERO_N3","M05_SQ","M05_F","M05_N3","HBS_M05_N3"):
        h=c.startswith("HBS_")
        local=Path("run/runs")/f"X_{c if h else 'O_'+c}"
        before=old/("stage-audit/runs" if h else "runtime-adapter/runs")/f"X_{c if h else 'O_'+c}"
        if not (local/"Kernel_ON_Annual.csv").is_file():
            continue
        x={p.name:(p.stat().st_size,sha(p)) for p in local.glob("*.csv")}
        y={p.name:(p.stat().st_size,sha(p)) for p in before.glob("*.csv")}
        recovery.append(dict(tag=local.name[2:],count=len(x),missing=len(y.keys()-x.keys()),extra=len(x.keys()-y.keys()),
                             different=sum(x[k]!=y[k] for k in x.keys()&y.keys())))
    pd.DataFrame(recovery).to_csv(out/"Regression.csv",index=False)
    print("fixed raw verified",len(raw_validation),"fixed comparisons",len(official_records),"regressions observed",len(recovery))


if __name__=="__main__":
    main()
