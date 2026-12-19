"""SQ annual agent solver dispatched from the scoped M21 native stage."""
import importlib.util
from copy import deepcopy
import csv
import json
import math
import os
from pathlib import Path
import runpy
import sys

from Settlement import settle
from MedicalLink import initialize as initialize_medical
from tempfile import TemporaryDirectory

import pandas as pd

TOL = 1e-8  # predeclared: absolute real/nominal trillion yen residual
CASH_TOL = 1e-8
PRICE_TOL = 1e-12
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
    src=exact_patch(src,"        # ---------- (3)-(5) settlement ----------",
                    """        # Native allocation preserves total domestic orders when shifting consumption to replacement.
        if par["firm_beh"]:
            from Growth import allocate
            firm_replacement = min(firm_fin, d["F_fin_repl"])
            transfer, _, _ = allocate(gdp, s, firm_fin, firm_replacement, dep_real*defl,
                                       max(0.,hh_c_ok),0.)
            firm_r += transfer
            hh_c_r -= transfer
            firm_borrow = min(room_n, max(0., firm_r*self.sh_bus-avail_n))
            hh_borrow = min(room_h, max(0., hh_c_r+i_hh_r-avail_h))
            d.update(F_delivered=firm_r,F_borrow_plan=firm_borrow,
                     F_undelivered=firm_fin-firm_r,HH_borrow_plan=hh_borrow,
                     RAT_unrealised_C_hh=hh_c_ok-hh_c_r,
                     RAT_unrealised_I_firm=firm_fin-firm_r,native_replacement_transfer=transfer)
        # ----------""")
    src=exact_patch(src,'L.settle_year(borrow_sectors=("NFC", "HH", "NPISH"), loan_limit=lim or None)',
                    'L.settle_year(borrow_sectors=(), loan_limit=lim)')
    src=exact_patch(src,'W_repl, W_exp = repl_w * defl, exp_w * defl',
                    """W_repl, W_exp = repl_w * defl, exp_w * defl
            if "native_authorized" in iv:
                ceiling = float(iv["native_authorized"]) * defl * bp.get("firm_cash_limit",1.)
                W_repl = min(W_repl, ceiling)
                W_exp = min(W_exp, max(0.,ceiling-W_repl))""")
    if os.getenv("SPE_FISCAL_CASH") == "ON":
        src=exact_patch(src, 'Yd = hh_disp * (1 + bp["income_shock"])',
                        'Yd = max(1e-8, hh_disp + iv["household_cash_gap"]) * (1 + bp["income_shock"])')
        src=exact_patch(src, 'cash_in = hh_disp + cfc["HH"] - repay',
                        'cash_in = hh_disp + iv["household_cash_gap"] + cfc["HH"] - repay')
        src=exact_patch(src, 'hh_c_ok = min(hh_c_des, fund_h)',
                        'hh_c_ok = min(hh_c_des, max(0., fund_h))')
        src=exact_patch(src, 'avail_n = max(0.0, IF)',
                        'avail_n = max(0.0, IF + iv["firm_cash_gap"])')
    # 2026 remains the unchanged anchor. No baseline future-year rows enter BehRun.
    ns=dict(vars(behavior_run))
    exec(compile(src,str(claude/"Code/behavior_run.py"),"exec"),ns)
    return ns["BehRun"](str(anchor),str(opening),p,
        {"hh_beh":True,"firm_beh":True,"gov_id":True}, label="M21_AGENT_ON")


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
    out=demo[["population","L_used","elderly","japanese","foreign","under15","working_age"]].copy()
    out["age75"]=cells.loc[cells.age_lower>=75].groupby("year").persons.sum()
    return out,cells


def isolated(state, year, n, iv, fiscal):
    trial=deepcopy(state)
    trial.N=pd.DataFrame([n],index=[year])
    trial.I=pd.DataFrame([iv],index=[year])
    trial.A=pd.DataFrame([{"gg_pb":fiscal["GENERAL_GOVERNMENT"]["pb"]}],index=[year])
    trial.F={s:pd.DataFrame([row],index=[year]) for s,row in fiscal.items()}
    trial.year(year)
    if os.getenv("SPE_FISCAL_CASH") == "ON":
        apply_cash(trial, getattr(state, "cash_state", None), year)
    else:
        settle_trial(trial,year)
    return trial


def settle_trial(trial,year):
    ledger = trial.led
    accrued = trial.rows[-1]
    # Project booked expenses into cash and bilateral outstanding claims.
    # Reopen only this year's snapshots. Preserve the same opening state.
    ledger.snapshots = [r for r in ledger.snapshots if r[0] != year]
    unpaid, funding = settle(ledger)
    trial.unpaid.extend(unpaid)
    trial.funding.extend(funding)
    for _, debtor, creditor, _, _, value in unpaid:
        ledger.L[debtor]["ARREARS"] += value
        ledger.A[creditor]["ARREARS"] += value
    ledger.end_year()
    for sector in ledger.A:
        accrued["DEP_"+sector] = ledger.A[sector]["DEP"]
        accrued["AP_"+sector] = ledger.L[sector]["ARREARS"]
        accrued["AR_"+sector] = ledger.A[sector]["ARREARS"]
        nw = trial._nw(sector)
        assert abs(nw-accrued["NW_"+sector]) <= TOL
        trial.nw_prev[sector] = nw
    return trial


def apply_cash(trial, opening, year):
    from CashBridge import FUN, cash_trial

    ledger = trial.led
    row = trial.rows[-1]
    trial.cash_state, trial.cash_result, trial.cash_gap = cash_trial(
        ledger, opening, row["gdp_nominal"])
    deposits = trial.cash_state["dep"]
    ledger.snapshots = [entry for entry in ledger.snapshots if entry[0] != year]
    for sector in ledger.A:
        if sector == "FIN":
            continue
        cash = sum(deposits[key] for key in FUN.values()) if sector == "SS" else deposits.get(sector, 0.)
        ledger._dep(sector, cash - ledger.A[sector]["DEP"], "cash_projection")
        row["DEP_" + sector] = cash
    def outstanding(sector, side):
        names = FUN.values() if sector == "SS" else (sector,)
        return sum(line["out"] for line in trial.cash_state["arrears"] if line[side] in names)

    ledger.end_year()
    for sector in ledger.A:
        row["AP_" + sector] = outstanding(sector, "payer")
        row["AR_" + sector] = outstanding(sector, "payee")
        trial.nw_prev[sector] = trial._nw(sector)
    row["HH_cash_resource"] = row["HH_disposable"] + trial.cash_gap["HH"]


def main(a):
    from time import monotonic
    start=monotonic()
    p=configure(a)
    demo,cells=plotless_demography(a.repo)
    growth_path=a.native_stage/"Growth.py"
    source=exact_patch(growth_path.read_text(),"        realized = uniform+transfer",
                       "        realized = state.get('agent_realized',uniform+transfer)")
    growth_path.write_text(source)
    sys.path.insert(0,str(growth_path.parent))
    spec=importlib.util.spec_from_file_location("Growth",growth_path)
    Growth=importlib.util.module_from_spec(spec)
    sys.modules["Growth"]=Growth
    spec.loader.exec_module(Growth)
    from Price import DomesticPricePath
    from Income import formation
    fs=fixed(a.cache,"f6861604ce1107a42247b6407b877f704798c744","handoff/*/Run.py")
    fq=runpy.run_path(str(fs))
    sim=runpy.run_path(str(fixed(a.cache,"656fe2b9e686e22bab3de449dbafb20c69a61ca7","handoff/*/Fiscal_Overlay.py")))["simulate"]
    fa=pd.read_csv(fs.parent/"Annual.csv")
    fa=fa.loc[(fa.year==2026)&(fa.condition=="C")&(fa.variant=="CENTRAL_ESTIMATE")].set_index("scope")
    assert set(SCOPES)<=set(fa.index)
    opts=a.native_options
    assert opts["b10_technology_growth"] == -.005
    assert len(opts["capital"]) == 30
    os.environ["SPE_RISK_OPTIONS"]=json.dumps(opts)
    price=DomesticPricePath(opts["b4_inputs"]["b7"])
    os.environ["SPE_B102_MODE"]="ON"
    medical=initialize_medical(a.fiscal_model.root,demo,cells,ANCHOR)
    med_anchor=medical.step(2026)["baseline_insurance_and_public_model_trn"]
    prod=Growth.production_model(float(demo.loc[2026,"L_used"]))
    annual=[]; fiscal_out=[]; history=[]
    cash_enabled = os.getenv("SPE_FISCAL_CASH") == "ON"
    cash_rows = []
    cash_tables = {k: [] for k in ("ledger", "repayments", "unpaid_lines", "memo_closure_residual",
                                   "noncash", "negative_funding", "reserve_drawn")}
    names=("Annual.csv","Investment.csv","Native_Annual_C_NEGATIVE_M05__BACKGROUND.csv",
           "Native_Fiscal_C_NEGATIVE_M05__BACKGROUND.csv")
    with TemporaryDirectory() as tmp:
        anchor=Path(tmp)
        for name in names:
            df=pd.read_csv(a.base/name)
            df.loc[df.year==2026].to_csv(anchor/name,index=False)
        state=build_agent(a.claude,a.claude/"Data/Opening_Balance_Sheet_BOJ2026Q1.csv",anchor,p)
        if a.firm_test:
            class Artificial:
                def extra_transfers(self, year, ctx):
                    return []

                def behavior_overrides(self, year, ctx):
                    return {"firm_cash_limit": .55} if year==2027 else {}

            state.adapter=Artificial()
        state.year(2026)
        state.unpaid=[]
        state.funding=[]
        if cash_enabled:
            apply_cash(state, None, 2026)
            cash_rows.append(state.cash_result["annual"])
            for key in cash_tables:
                cash_tables[key].extend(state.cash_result[key])
        else:
            settle_trial(state,2026)
        reference=state.N.loc[2026]
        assert (reference.real_gdp_trn,reference.nominal_gdp_trn)==(580.,600.)
        ps=price.begin(2026,ANCHOR)
        labor0=float(demo.loc[2026,"L_used"])
        comp0=p["gdp_comp"]/p["gdp_gdp"]*600
        wage_scale=comp0/360.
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
            cap=caprow["capacity"]; dep=Growth.DEPRECIATION*opening.capital
            pp=deepcopy(price)
            ps=pp.begin(year,ANCHOR); d=ps["adjusted_deflator"]
            opening.reprice(caprow,ps)
            medical.deflators[year-2026]=d
            # The native price is predetermined within the annual fixed point.
            # Keep this trial state separate until economic convergence.
            next_medical=deepcopy(medical)
            med=next_medical.step(year)
            med_index=med["baseline_insurance_and_public_model_trn"]/med_anchor
            previous=None
            guess=[min(cap,annual[-1]["real_gdp"]), cons0, income0]
            if cash_enabled:
                guess += [state.cash_gap["HH"], state.cash_gap["NFC"]]
            converged=False
            opening_receipt=(len(state.rows),len(state.led.flows),state.Kc)
            for i in range(1,401):
                real,c,inc=guess[:3]
                # Existing nominal wage contract factor; starting compensation is observed-share based.
                income_state=formation(dict(alpha=.5,wage_reset_factor=ps["wage_reset_factor"]),
                                       year,real,caprow["labor"],labor0,d,0.,0.)
                comp=wage_scale*income_state["wage_bill"]
                scale=demo.loc[year]/demo.loc[2026]
                idx=dict(n=real*d/600,household_resource=max(0.,inc)/income0,
                         consumption=max(0.,c)/cons0,prices=d/ANCHOR,
                         wage_bill=comp/comp0,wage=(comp/comp0)/(labor/labor0),
                         population=scale.population,age65=scale.elderly,age75=scale.age75,
                         medical=med_index)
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
                    frame=a.fiscal_model.frame(a.fiscal_mode,real*d,0.) if s=="CENTRAL" else 0.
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
                        capital_close=opening.capital,delivery_ratio=1.,native_authorized=caprow["ordinary_authorized"],nominal_realized_formation_at_output_price=0.)
                if cash_enabled:
                    iv.update(household_cash_gap=guess[3], firm_cash_gap=guess[4])
                trial=isolated(state,year,n,iv,fiscal)
                assert (len(state.rows),len(state.led.flows),state.Kc)==opening_receipt
                row=trial.rows[-1]
                latent=row["gdp_expenditure_side"]+(1-trial.m_ratio)*sum(row[k] for k in
                       ("RAT_unrealised_C_hh","RAT_unrealised_I_hh","RAT_unrealised_I_firm"))
                target=[min(cap,latent/d),row["HH_consumption"],row["HH_disposable"]]
                if cash_enabled:
                    target.extend([trial.cash_gap["HH"], trial.cash_gap["NFC"]])
                errors=[v-u for u,v in zip(guess,target)]
                finance = [r[key] for r in fiscal.values()
                           for key in ("pb","tax","debt_close","primary_expenditure")]
                finance += [row["DEP_"+k] for k in trial.led.A]
                finance += [row["AP_"+k] for k in trial.led.A]
                finance += [row["F_room"],row["HH_room"],row["LOAN_L_NFC"],row["LOAN_L_HH"]]
                if cash_enabled:
                    cash = trial.cash_result["annual"]
                    finance += [cash[k] for k in ("new_unpaid","repaid","payables_close",
                                                 "bop_ca_financed","ext_claims_close","memo_closure_residual")]
                cash_change = math.inf if previous is None else max(abs(u-v) for u,v in zip(previous,finance))
                previous=finance
                price_error=abs(d-deepcopy(price).begin(year,ANCHOR)["adjusted_deflator"])
                history.append(dict(year=year,iteration=i,cash_fiscal_delta=cash_change,price_identity_residual=price_error,gdp_residual=errors[0],consumption_residual=errors[1],
                     income_residual=errors[2],expenditure_residual=row["gdp_expenditure_side"]-real*d,
                     price_index=d,nominal_tax=gg["tax"],public_balance=gg["pb"],nfc_room=row["F_room"]))
                if cash_enabled:
                    history[-1].update(household_cash_residual=errors[3], firm_cash_residual=errors[4])
                if max(map(abs,errors))<=TOL and abs(history[-1]["expenditure_residual"])<=TOL and cash_change<=CASH_TOL and price_error<=PRICE_TOL:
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
            caprow["agent_realized"]=invest
            native_trace=dict(native_core_deflator=d,wage_bill=comp,
                              employer_contribution=n["b5_employer_contribution"])
            opening.close(caprow,(),max(real,latent/d),real,native_trace)
            row.update(native_trace)
            assert abs(opening.capital-trial.Kc)<=TOL, (year,opening.capital,trial.Kc,caprow)
            pp.close(ps,real,latent/d,cap,real,dict(wage_bill=comp-n["b5_employer_contribution"],
                     employer_contribution=n["b5_employer_contribution"],wage_bill_before_gap=comp,effective_labor=labor))
            annual.append(dict(**row,real_gdp=real,capital_open=prod.capital,capital_close=opening.capital,
                               capacity=cap,formation_real=invest,depreciation_real=dep,labor=labor,
                               desired_real=latent/d,nominal_tax=gg["tax"],contributions=contribution,
                               gg_pb=gg["pb"],gg_debt=gg["debt_close"],ss_uncovered=fiscal["SOCIAL_SECURITY"]["uncovered_need"],
                               interpretation="M21_NATIVE_STAGE_AGENT_ON"))
            fiscal_out.extend(dict(r,year=year,scope=s) for s,r in fiscal.items())
            if cash_enabled:
                assert cash_rows[-1]["year"] + 1 == year
                cash_rows.append(trial.cash_result["annual"])
                for key in cash_tables:
                    cash_tables[key].extend(trial.cash_result[key])
            state,prod,price,fin,medical=trial,opening,pp,fiscal,next_medical
        if cash_enabled:
            pd.DataFrame(cash_rows).to_csv(eq/"Cash_Annual.csv",index=False)
            schemas = {
                "ledger": "year payer payee item accrued paid",
                "repayments": "year payer payee item origin_year paid",
                "unpaid_lines": "year payer payee item accrued unpaid",
                "memo_closure_residual": "year account payer payee item amount kind",
                "noncash": "year payer payee item amount",
                "negative_funding": "year sector funding",
                "reserve_drawn": "year scheme amount",
            }
            for key, values in cash_tables.items():
                pd.DataFrame(values,columns=schemas[key].split()).to_csv(eq/(key+".csv"),index=False)
        pd.DataFrame(medical.rows).to_csv(eq/"Medical_Claims.csv",index=False)
        pd.DataFrame(annual).to_csv(eq/"Kernel_ON_Annual.csv",index=False)
        pd.DataFrame(fiscal_out).to_csv(eq/"Kernel_ON_Fiscal.csv",index=False)
        pd.DataFrame(history).to_csv(eq/"Iterations.csv",index=False)
        pd.DataFrame(state.led.flows,columns=["year","payer","payee","item","amount_nominal_trn"]).to_csv(eq/"Transactions.csv",index=False)
        pd.DataFrame(state.led.snapshots,columns=["year","sector","instrument","open_asset","open_liability",
                     "close_asset","close_liability","flow","revaluation"]).to_csv(eq/"Balance_Sheets.csv",index=False)
        pd.DataFrame(state.unpaid,columns=["year","debtor","creditor","item","accrued","unpaid"]).to_csv(eq/"Bilateral_Arrears.csv",index=False)
        pd.DataFrame(state.funding,columns=["year","sector","pre_operating_deficit"]).to_csv(eq/"Finance_Gaps.csv",index=False)
        if state.led.shortfalls:
            pd.DataFrame(state.led.shortfalls,columns=["year","sector","type","amount"]).to_csv(eq/"Unfunded.csv",index=False)
        print("Committed",len(annual),"years; trial rows",len(history),f"elapsed={monotonic()-start:.3f}s",flush=True)
        if len(annual)!=a.through-2025:
            raise SystemExit(2)
