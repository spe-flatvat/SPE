"""SQ experimental annual solver using pinned native kernels and Claude BehRun."""
import argparse
from copy import deepcopy
import csv
import json
import math
import os
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

import pandas as pd

TOL = 1e-8  # predeclared: absolute real/nominal trillion yen residual
DELTA = 0.07790225103535901
ANCHOR = 600/580
SCOPES = ("CENTRAL", "LOCAL", "SOCIAL_SECURITY")
YEARS = tuple(range(2026,2056))
DEM = "9dcf953e949593e773bab906eb72577f0efec73e"
DX = "handoff/chatgpt-common-macro-demography-labor-productivity-diagnostic-20261123"


def pinned(repo, pin, path):
    import subprocess
    return subprocess.check_output(["git","-C",str(repo),"cat-file","blob",pin+":"+path])


def fixed(cache, pin, pattern):
    paths = list((cache/pin).glob(pattern))
    if len(paths)!=1:
        raise ValueError((pin,pattern,paths))
    return paths[0]


def exact_patch(src, old, new):
    if src.count(old)!=1:
        raise ValueError(f"Unexpected fixed anchor: {old}")
    return src.replace(old,new)


def build_agent(claude, opening, anchor, p):
    sys.path.insert(0,str(claude/"Code"))
    import behavior_run
    src=(claude/"Code/behavior_run.py").read_text()
    # Approved orders enter the supply allocator before delivery. Finance is drawn for deliveries only.
    src=exact_patch(src,"firm_ok = firm_fin * dr; firm_borrow = max(0.0, (fin_repl + fin_exp) * dr - avail_n)",
                    "firm_ok = firm_fin; firm_borrow = 0.0")
    src=exact_patch(src,"        # ---------- (3)-(5) settlement ----------",
                    """        if par["hh_beh"]:
            hh_borrow = min(room_h, max(0., hh_c_r+i_hh_r-avail_h))
        if par["firm_beh"]:
            firm_borrow = min(room_n, max(0., firm_r*self.sh_bus-avail_n))
            d.update(F_delivery_ratio=s, F_delivered=firm_r, F_borrow_plan=firm_borrow,
                     F_undelivered=firm_fin-firm_r)
        d["HH_borrow_plan"] = hh_borrow
        # ---------- (3)-(5) settlement ----------""")
    # 2026 remains the unchanged anchor. No baseline future-year rows enter BehRun.
    ns=dict(vars(behavior_run))
    exec(compile(src,str(claude/"Code/behavior_run.py"),"exec"),ns)
    return ns["BehRun"](str(anchor),str(opening),p,
        {"hh_beh":True,"firm_beh":True,"gov_id":True}, label="KERNEL_COUPLED")


def configure(a):
    sys.path.insert(0,str(a.work/"Code"))
    from Connect import load_baseline
    d=load_baseline(a.income/"Data/Baseline_Intake_2026.json")
    contract=json.loads((a.claude/"Data/Demand_Formation_Contract.json").read_text())
    assert contract["schema"]=="spe-demand-formation-v1" and contract["model_year_range"]==[2026,2055]
    sys.path.insert(0,str(a.claude/"Code"))
    from income_model import build_params
    from observed_loader import Obs
    p=build_params(Obs(str(a.statistics)))
    obs={r["item"]:r["value"] for r in d["observed_accounts"] if r["status"]=="OBSERVED"}
    common=set(p)&set(obs)
    assert {"gdp_gdp","HH_comp","HH_disp","HH_cons"} <= common
    assert all(math.isclose(p[k],obs[k],rel_tol=0,abs_tol=TOL) for k in common)
    print("Baseline and demand contracts linked",len(common),flush=True)
    return p


def plotless_demography(repo):
    import io
    demo=pd.read_csv(io.BytesIO(pinned(repo,DEM,DX+"/SQ_Annual_Population_Labor_A_Core_GDP_2026_2055.csv"))).set_index("year")
    cells=pd.read_csv(io.BytesIO(pinned(repo,DEM,DX+"/SQ_Age_Sex_Employment_Cells_2026_2055.csv")))
    out=demo[["population","L_used","elderly"]].copy()
    out["age75"]=cells.loc[cells.age_lower>=75].groupby("year").persons.sum()
    return out


def isolated(state, year, n, iv, fiscal):
    trial=deepcopy(state)
    trial.N=pd.DataFrame([n],index=[year])
    trial.I=pd.DataFrame([iv],index=[year])
    trial.A=pd.DataFrame([{"gg_pb":fiscal["GENERAL_GOVERNMENT"]["pb"]}],index=[year])
    trial.F={s:pd.DataFrame([row],index=[year]) for s,row in fiscal.items()}
    trial.year(year)
    return trial


def main(a):
    from time import monotonic
    start=monotonic()
    p=configure(a)
    demo=plotless_demography(a.repo)
    growth_path=fixed(a.cache,"2d4a70abcfcff916b1980c7176d4e1358d06f061","handoff/*/Growth.py")
    sys.path.insert(0,str(growth_path.parent))
    import Growth
    from Price import DomesticPricePath
    Growth.INITIAL_CAPITAL=2.8387741187228124*580
    Growth.DEPRECIATION=DELTA
    Growth.NORMAL_FINANCE_SHARE=.2576219467189541
    fs=fixed(a.cache,"f6861604ce1107a42247b6407b877f704798c744","handoff/*/Run.py")
    fq=runpy.run_path(str(fs))
    sim=runpy.run_path(str(fixed(a.cache,"656fe2b9e686e22bab3de449dbafb20c69a61ca7","handoff/*/Fiscal_Overlay.py")))["simulate"]
    fa=pd.read_csv(fs.parent/"Annual.csv")
    fa=fa.loc[(fa.year==2026)&(fa.condition=="C")&(fa.variant=="CENTRAL_ESTIMATE")].set_index("scope")
    assert set(SCOPES)<=set(fa.index)
    opts=dict(capital=[dict(damage_tw_real_trn=0,damage_na_real_trn=0,repairs_real_trn=0)]*30,
              multipliers=[1]*30,b10_technology_growth=-.005,
              b103_external_reference=.02,b103_real_feedback=True,inflation=[0]*30)
    os.environ["SPE_RISK_OPTIONS"]=json.dumps(opts)
    price=DomesticPricePath(json.loads((growth_path.parent/"Settings.json").read_text())["b7"])
    prod=Growth.Production(float(demo.loc[2026,"L_used"]))
    annual=[]; fiscal_out=[]; history=[]
    names=("Annual.csv","Investment.csv","Native_Annual_C_NEGATIVE_M05__BACKGROUND.csv",
           "Native_Fiscal_C_NEGATIVE_M05__BACKGROUND.csv")
    with TemporaryDirectory() as tmp:
        anchor=Path(tmp)
        for name in names:
            df=pd.read_csv(a.base/name)
            df.loc[df.year==2026].to_csv(anchor/name,index=False)
        state=build_agent(a.claude,a.claude/"Data/Opening_Balance_Sheet_BOJ2026Q1.csv",anchor,p)
        if a.income_shock:
            class Artificial:
                def extra_transfers(self, year, ctx):
                    return []

                def behavior_overrides(self, year, ctx):
                    return {"income_shock": a.income_shock} if year==2027 else {}

            state.adapter=Artificial()
        state.year(2026)
        reference=state.N.loc[2026]
        assert (reference.real_gdp_trn,reference.nominal_gdp_trn)==(580.,600.)
        ps=price.begin(2026,ANCHOR)
        labor0=float(demo.loc[2026,"L_used"])
        comp0=p["gdp_comp"]/p["gdp_gdp"]*600
        wage_proxy0=comp0*p["HH_prim_net"]/p["HH_comp"]
        emp_ratio=reference.b5_employer_contribution/reference.social_contributions
        hh_ratio=reference.b5_household_contribution/reference.social_contributions
        price.close(ps,580,580,580,580,dict(wage_bill=comp0-reference.b5_employer_contribution,
                    employer_contribution=reference.b5_employer_contribution,wage_bill_before_gap=comp0,effective_labor=labor0))
        income0=state.rows[-1]["HH_disposable"]
        cons0=state.rows[-1]["HH_consumption"]
        annual.append(dict(**state.rows[-1],real_gdp=580,capital_open=prod.capital,
                           capital_close=prod.capital,capacity=580,formation_real=0,depreciation_real=0,
                           labor=labor0,interpretation="2026_FIXED_ANCHOR"))
        fin={s:state.F[s].loc[2026].to_dict() for s in (*SCOPES,"GENERAL_GOVERNMENT")}
        fiscal_out.extend(dict(row,year=2026,scope=s) for s,row in fin.items())
        eq=a.out
        eq.mkdir(parents=True,exist_ok=True)
        for year in range(2027,a.through+1):
            opening=deepcopy(prod)
            labor=float(demo.loc[year,"L_used"])
            caprow=opening.open(year,labor,math.nan)
            cap=caprow["capacity"]; dep=DELTA*opening.capital
            pp=deepcopy(price)
            ps=pp.begin(year,ANCHOR); d=ps["adjusted_deflator"]
            guess=[min(cap,annual[-1]["real_gdp"]), cons0, income0]
            converged=False
            opening_receipt=(len(state.rows),len(state.led.flows),state.Kc)
            for i in range(1,401):
                real,c,inc=guess
                # Existing nominal wage contract factor; starting compensation is observed-share based.
                comp=comp0*(real/580)**.5*(labor/labor0)**.5*(d/ANCHOR)*ps["wage_reset_factor"]
                scale=demo.loc[year]/demo.loc[2026]
                idx=dict(n=real*d/600,household_resource=max(0.,inc)/income0,
                         consumption=max(0.,c)/cons0,prices=d/ANCHOR,
                         wage_bill=comp/comp0,wage=(comp/comp0)/(labor/labor0),
                         population=scale.population,age65=scale.elderly,age75=scale.age75,
                         medical=scale.population*d/ANCHOR)
                rules={s:fq["components"](fa.loc[s],idx,"CENTRAL_ESTIMATE") for s in SCOPES}
                ratio=sum(v["transfer_out"] for v in rules.values())/sum(v["transfer_in"] for v in rules.values())
                fiscal={}
                taxes=("income_tax","consumption_tax","corporate_tax","other_tax")
                for s,v in rules.items():
                    tax=sum(v[k] for k in taxes)
                    rec=tax+v["social_contributions"]+v["other_revenue"]+v["transfer_in"]*ratio+max(-v["other_nonfinancial"],0.)
                    exp=sum(v[k] for k in ("pension","medical","care","other_benefits","payroll","supplies","depreciation","net_fixed_capital","other_expense","transfer_out"))+max(v["other_nonfinancial"],0.)
                    debt=fin[s]["debt_close"]; assets=fin[s]["assets_close"]
                    r=float(fa.loc[s,"borrowing_rate"]); y=float(fa.loc[s,"asset_yield"])
                    frame=39.419958/600*real*d if s=="CENTRAL" else 0.
                    ip,ir=r*debt,y*assets
                    step=sim([year],[rec-exp-ip+ir],[debt],[assets],[debt],debt,assets,r,y,frame,
                             dict(s=None,excess=True,dyn=True,shift=0.,order="ASSETS_FIRST"),
                             a_floor=float(fa.loc[s,"conditional_opening_assets"]))[0]
                    fiscal[s]=dict(step,primary_revenue=rec,primary_expenditure=exp,pb=rec-exp,
                                   tax=tax,interest_paid=ip,interest_received=ir,
                                   uncovered_need=max(0.,-step["unallocated_cash"]))
                gg={key:sum(fiscal[s][key] for s in SCOPES) for key in
                    ("primary_revenue","primary_expenditure","pb","tax","interest_paid","interest_received","debt_close","uncovered_need")}
                internal=sum(v["transfer_out"] for v in rules.values())
                gg["primary_revenue"]-=internal; gg["primary_expenditure"]-=internal
                fiscal["GENERAL_GOVERNMENT"]=gg
                contribution=sum(v["social_contributions"] for v in rules.values())
                n=dict(nominal_gdp_trn=real*d,real_gdp_trn=real,implicit_gdp_deflator=d,
                       b5_wage_bill=comp*p["HH_prim_net"]/p["HH_comp"],b5_employer_contribution=contribution*emp_ratio,
                       b5_household_contribution=contribution*hh_ratio,social_contributions=contribution,
                       consumption_real_trn=0.)
                n.update({key:sum(v[key] for v in rules.values()) for key in taxes})
                iv=dict(capacity=cap,depreciation=dep,capital_open=opening.capital,
                        capital_close=opening.capital,delivery_ratio=1.,nominal_realized_formation_at_output_price=0.)
                trial=isolated(state,year,n,iv,fiscal)
                assert (len(state.rows),len(state.led.flows),state.Kc)==opening_receipt
                row=trial.rows[-1]
                latent=row["gdp_expenditure_side"]+(1-trial.m_ratio)*sum(row[k] for k in
                       ("RAT_unrealised_C_hh","RAT_unrealised_I_hh","RAT_unrealised_I_firm"))
                target=[min(cap,latent/d),row["HH_consumption"],row["HH_disposable"]]
                errors=[v-u for u,v in zip(guess,target)]
                history.append(dict(year=year,iteration=i,gdp_residual=errors[0],consumption_residual=errors[1],
                     income_residual=errors[2],expenditure_residual=row["gdp_expenditure_side"]-real*d,
                     price_index=d,nominal_tax=gg["tax"],public_balance=gg["pb"],nfc_room=row["F_room"]))
                if max(map(abs,errors))<=TOL and abs(history[-1]["expenditure_residual"])<=TOL:
                    converged=True
                    break
                if not all(math.isfinite(v) for v in target) or target[0]<=0.:
                    break
                guess=[u+0.35*e for u,e in zip(guess,errors)]
            if not converged:
                pd.DataFrame(history).to_csv(eq/"Iterations.csv",index=False)
                print(f"STOP nonconvergence {year}: {history[-1]}",flush=True)
                break
            from spe_agents.ledger import SECTORS
            assert all(ok for _,ok,_ in trial.led.check())
            assert max(abs(row["NL_"+s]-row["dNW_"+s]) for s in SECTORS)<=TOL
            assert abs(sum(row["NL_"+s] for s in SECTORS))<=TOL
            invest=sum(row[k] for k in ("HH_housing_inv","I_firm","I_gg","I_npish"))/d
            assert abs(trial.Kc-(opening.capital-dep+invest))<=TOL
            # Allocation is already completed. Close native stock once at the realized order amount.
            caprow["ordinary_finance"]=invest
            opening.close(caprow,(),real,real,{})
            assert abs(opening.capital-trial.Kc)<=TOL
            pp.close(ps,real,latent/d,cap,real,dict(wage_bill=comp-n["b5_employer_contribution"],
                     employer_contribution=n["b5_employer_contribution"],wage_bill_before_gap=comp,effective_labor=labor))
            annual.append(dict(**row,real_gdp=real,capital_open=prod.capital,capital_close=opening.capital,
                               capacity=cap,formation_real=invest,depreciation_real=dep,labor=labor,
                               desired_real=latent/d,nominal_tax=gg["tax"],contributions=contribution,
                               gg_pb=gg["pb"],gg_debt=gg["debt_close"],ss_uncovered=fiscal["SOCIAL_SECURITY"]["uncovered_need"],
                               interpretation="NATIVE_KERNEL_DIAGNOSTIC"))
            fiscal_out.extend(dict(r,year=year,scope=s) for s,r in fiscal.items())
            state,prod,price,fin=trial,opening,pp,fiscal
        pd.DataFrame(annual).to_csv(eq/"Kernel_ON_Annual.csv",index=False)
        pd.DataFrame(fiscal_out).to_csv(eq/"Kernel_ON_Fiscal.csv",index=False)
        pd.DataFrame(history).to_csv(eq/"Iterations.csv",index=False)
        pd.DataFrame(state.led.flows,columns=["year","payer","payee","item","amount_nominal_trn"]).to_csv(eq/"Transactions.csv",index=False)
        pd.DataFrame(state.led.snapshots,columns=["year","sector","instrument","open_asset","open_liability",
                     "close_asset","close_liability","flow","revaluation"]).to_csv(eq/"Balance_Sheets.csv",index=False)
        if state.led.shortfalls:
            pd.DataFrame(state.led.shortfalls,columns=["year","sector","type","amount"]).to_csv(eq/"Unfunded.csv",index=False)
        print("Committed",len(annual),"years; trial rows",len(history),f"elapsed={monotonic()-start:.3f}s",flush=True)
        if len(annual)!=a.through-2025:
            raise SystemExit(2)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ("repo","cache","base","claude","income","work","statistics","out"):
        ap.add_argument("--"+key,required=True,type=lambda s:Path(s).resolve())
    ap.add_argument("--through",type=int,choices=range(2027,2056),default=2055)
    ap.add_argument("--income-shock",type=float,default=0.,help="Artificial 2027 household expected-income test")
    main(ap.parse_args())
