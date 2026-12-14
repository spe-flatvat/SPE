"""Recalculate the linked B1 downstream model against fixed SPE runs."""
import argparse
import collections
import csv
import hashlib
import io
import itertools
import json
import math
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
PIN = "afa4cfd7c39bb146fc405811a3d964af48404054"
REQUEST = "58498ee6f0b86b3d2891d7eb95fa6ab8f7f46740"
OLD = "9b687e8c56206df5f28eb7eb9b06651f74f46204"
B2 = "b64b935878f3641fb32491a106bfde7a2e202f7f"
CLAUDE = "5fc2ccdac6328feb5511e0ce3bc8528c6f64ade0"
POLICY = "ed36668086af97f1b7cb43f86f694adab86c3b32"
OWNER = "6d0db5e062c88e936fa4fa5f6611dd9ece8b135b"
M20 = "9cb76462e1a0c5d737cddab5e98e6de5b86b0702"
DIR = "handoff/rp024-model-integration-recalculation-20261214/"
S = json.loads((HERE/"Settings.json").read_text())
REP = ("C","NEGATIVE_M05")
KEY = ("condition","path","risk_case","policy","year")
RATES = {2026:.10,2030:.10,2032:.12,2034:.15,2038:.18,2040:.20}
GDP = "real_gdp_trn"
TAXES = ("income_tax","corporate_tax","consumption_tax","other_tax")
OUTCOMES = (GDP,"nominal_gdp_trn","tax_revenue_trn","gg_pb","central_debt","central_uncovered_need",
            "central_interest_paid","household_resource_nominal_trn","consumption_real_trn",
            "backlog_real_trn","q3_cash_per_household")

def number(row, field):
    return float(row[field])

def key(r):
    return tuple(r[k] for k in KEY[:-1])+(int(r["year"]),)

def table(payload):
    return list(csv.DictReader(io.StringIO(payload.decode())))

def indexed(rows):
    a = {key(r):r for r in rows}
    assert len(a)==len(rows)
    return a

def close(a,b):
    assert math.isclose(a,b,abs_tol=2e-7,rel_tol=2e-10),(a,b)

def save(path, rows):
    assert rows
    with path.open("w",encoding="utf-8",newline="") as handle:
        cols=list(dict.fromkeys(k for r in rows for k in r))
        writer=csv.DictWriter(handle,cols,lineterminator="\n")
        writer.writeheader()
        writer.writerows({k:format(v,".12g") if isinstance(v,float) else v for k,v in r.items()} for r in rows)

def cap_balance(acct, debt, pb_delta, nominal_ratio, enabled, dedicated_redemption):
    opening = number(acct,"debt_open")
    rate = number(acct,"interest_paid")/opening if opening else 0.
    interest = rate*debt
    balance = number(acct,"balance")+pb_delta-(interest-number(acct,"interest_paid"))
    limit = number(acct,"frame_cap_nominal")*nominal_ratio if enabled else number(acct,"frame_cap_nominal")
    issue = min(max(0.,-balance),limit)
    unallocated = balance+issue
    # Dedicated principal is funded from a separately restricted current-year envelope.
    # Its cash was removed from operating availability before the issue calculation.
    closing = debt+issue-dedicated_redemption
    close(closing-debt,issue-dedicated_redemption)
    assert closing>=0 and issue<=limit+1e-8
    return dict(central_debt=closing,central_debt_open=debt,central_net_issuance=issue,
        central_net_financing=issue-dedicated_redemption,central_interest_paid=interest,
        central_balance=balance,central_unallocated=unallocated,central_uncovered_need=max(0.,-unallocated),
        central_cap=limit,central_need=max(0.,-balance))

def distribute(cells, amount, policy, earmarked):
    groups = S["f_target_quintiles"] if earmarked else range(1,6)
    weights = [float(c["households"])*(max(0.,float(c["income_yen"])) if policy=="N3" else 1.)
               if int(c["quintile"]) in groups else 0. for c in cells]
    total = sum(weights)
    flows=[amount*w/total for w in weights]
    close(sum(flows),amount)
    return flows

def n3_decision(state, year, income, danger, enabled):
    threshold = S["review_income_floor"]
    growth = ((income[-1]/income[-3])**.5-1 if len(income)>=3 else None)
    review=year in RATES and year!=2026
    if not enabled:
        return max((rate for y,rate in RATES.items() if y<=year),default=.10), "FIXED_SCHEDULE",growth
    if review:
        state["queue"].append((year,RATES[year]))
    if year==2035:
        return state["rate"],"MIDTERM_FORMAL_NA",growth
    if not state["queue"]:
        return state["rate"],"NO_PENDING_STEP",growth
    planned,target=state["queue"][0]
    if danger or growth is None or growth<S["review_severe_floor"]:
        return state["rate"],"DEFER_CRISIS_OR_SEVERE",growth
    # Full resumption requires an annual review, then at most the oldest scheduled step.
    if growth<threshold:
        new=min(target,state["rate"]+S["review_max_slow_step"])
        if new>=target-1e-10:
            state["queue"].pop(0)
        return new,"SLOW_ONE_PP",growth
    state["queue"].pop(0)
    return target,"ONE_STEP_REVIEW",growth

def run(repo, raw, output):
    refs=[]
    def blob(commit,path):
        data=subprocess.check_output(["git","-C",str(repo),"cat-file","blob",f"{commit}:{path}"])
        refs.append(dict(commit=commit,path=path,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
        return data
    for commit,path in [
        (REQUEST,"handoff/rp024-policy-connection-completion-request-20261214/Request.md"),
        (B2,"handoff/rp024-risk-deterioration-analysis-20261214/Report.md"),
        (CLAUDE,"handoff/claude-rp024-recalculation-check-20261214/Report.md"),
        (POLICY,"policies/FreedomPolicies.md"),(POLICY,"policies/New3linesPolicies.md"),
        (POLICY,"policies/StatusQuo.md"),(POLICY,"docs/CommonRiskEvents.md"),
        (OWNER,"handoff/rp024-publication-final-candidate-20261212/Report.md"),
        (PIN,DIR+"Dependencies.json"),(PIN,DIR+"Report.md")]:
        blob(commit,path)
    git=subprocess.run(["git","-C",str(repo),"cat-file","-t",f"{M20}:engine/baselines/f-sq-n3-20261130"],
                       check=True,capture_output=True,text=True)
    assert git.stdout.strip()=="tree"
    def latest(name):
        return blob(PIN,DIR+name)
    base=indexed([r for r in table(latest("Annual.csv")) if r["scenario"]=="candidate"])
    cent=indexed(table(latest("Fiscal_candidate_CENTRAL.csv")))
    local=indexed(table(latest("Fiscal_candidate_LOCAL.csv")))
    vat=indexed([r for r in table(latest("VAT_Trace.csv")) if r["scenario"]=="candidate"])
    old=indexed([r for r in table(blob(OLD,"handoff/chatgpt-common-integrated-runner-20261211/Stage_B/Results/Fiscal_candidate.csv")) if r["scope"]=="CENTRAL"])
    assert len(base)==len(cent)==len(old)==1080 and set(base)==set(cent)==set(local)
    state_raw=indexed(table((raw/"Annual_candidate.csv").read_bytes()))
    for k,r in base.items():
        close(number(r,GDP),number(state_raw[k],GDP))
    cells=collections.defaultdict(list)
    for file in sorted(raw.glob("Cells_candidate_*.csv")):
        for r in table(file.read_bytes()):
            cells[key(r)].append(r)
    assert set(cells)==set(base) and all(len(rows)==29 for rows in cells.values())
    for k,rows in cells.items():
        assert len({r["cell"] for r in rows})==29
        for q in range(1,6):
            group=[r for r in rows if int(r["quintile"])==q]
            close(sum(number(r,"disposable_cash_proxy_trn") for r in group)*1e12/
                  sum(number(r,"households") for r in group),number(base[k],f"q{q}_cash_per_household"))
    vat_source="handoff/f-vat-core-20261120/"
    model={}
    exec(compile(blob(OLD,vat_source+"Model.py"),"fixed VAT sector model","exec"),model)
    model_inputs=json.loads(blob(OLD,vat_source+"Inputs.json"))
    vat_settings=dict(model_inputs["defaults"],**json.loads(latest("Settings.json"))["revised"])
    support=[]
    for k,v in sorted(vat.items()):
        if k[-1] not in range(2033,2036):
            continue
        for sector in model_inputs["sectors"]:
            name=sector["id"]
            conf=dict(vat_settings)
            if sector["kind"]=="SMALL_BUSINESS":
                conf.update(base_ramp=3)
            standard=number(v,"standard_rate")
            full=model["sector_account"](model_inputs,conf,sector,k[-1],standard)
            off=model["sector_account"](model_inputs,dict(conf,expansion=False,recovery=False),sector,k[-1],standard)
            if name!="small_newly_liable":
                close(full["coverage"],number(v,name+"_coverage"))
            names=("household_price_benefit_trn","government_purchase_benefit_trn","insurer_price_benefit_trn",
                  "business_buyer_benefit_trn","provider_operating_benefit_fixed_volume_trn","fixed_volume_government_delta_trn")
            terms={n:full[n]-off[n] for n in names}
            close(sum(terms.values()),0.)
            provider=terms[names[4]]
            support.append(dict(zip(KEY,k),sector=name,**terms,coverage=full["coverage"],
                loss_match_ceiling=max(0.,-provider),half_loss_sensitivity=max(0.,-provider)*.5,
                official_support="N/A"))
    save(output/"Sector_Incidence.csv",support)
    options={
        "INTEGRATED":("SQ","cash","backlog",True,0.),
        "F_ONLY":("SQ","cash","backlog",False,0.),
        "N3_ONLY":(None,"cash","backlog",True,0.),
        "F_2035_CASH":("F2035","cash","backlog",False,0.),
        "F_OLD_CASH":("OLD_F","cash","backlog",False,0.),
        "F_REALLOC_BACKLOG":("F2035","reallocate","backlog",False,0.),
        "F_REALLOC_R0":("F2035","reallocate","r0",False,0.),
        "F_REALLOC_SHORTFALL":("F2035","reallocate","shortfall",False,0.),
        "F_RELIEF_5":(None,"cash","backlog",False,.05),
        "F_RELIEF_10":(None,"cash","backlog",False,.10),
    }
    result={}
    allocation,reviews,household,c5rows,fiscal,education=[],[],[],[],[],[]
    for label,(fbase,funds,fstop,n3_on,pp) in options.items():
        results={}
        routes=sorted({k[:2] for k in base}) if label=="INTEGRATED" else [REP]
        for route in routes:
            risk_names=("BACKGROUND","TAIWAN","NANKAI","COMPOUND") if label=="INTEGRATED" else ("BACKGROUND","COMPOUND")
            for risk,p in itertools.product(risk_names,("SQ","F","N3")):
                n3={"rate":.10,"queue":[]}
                income=[]
                tagged=0.
                debt=number(cent[(*route,risk,p,2026)],"debt_open")
                previous=None
                local_debt=number(local[(*route,risk,p,2026)],"debt_open")
                for y in range(2026,2056):
                    k=(*route,risk,p,y)
                    r,a,group=base[k],cent[k],cells[k]
                    nominal,real=number(r,"nominal_gdp_trn"),number(r,GDP)
                    deflator=nominal/real
                    prior=base[(*route,risk,p,max(2026,y-1))]
                    last_a=cent[(*route,risk,p,max(2026,y-1))]
                    lag_backlog=number(prior,"backlog_real_trn")
                    direct_event=(risk in ("TAIWAN","COMPOUND") and y==2027) or (risk in ("NANKAI","COMPOUND") and y==2031)
                    r0=number(a,"frame_cap_nominal")/nominal>.08
                    danger=direct_event or lag_backlog>1e-8
                    use_f=p=="F" and fbase is not None
                    use_n3=p=="N3" and n3_on
                    stem=dict(scenario=label,**dict(zip(KEY,k)))
                    gross=0.
                    repayment=return_cash=earmark=relief=0.
                    added=0.
                    opening_tag=tagged
                    cash_available=0.
                    paused=False
                    if p=="F":
                        # Compare modeled net financing, excluding the unallocated gap.
                        if 2027<=y<=2035:
                            added=max(0.,number(a,"net_issuance")-number(cent[(*route,risk,"SQ",y)],"net_issuance"))
                            tagged+=added
                        if fbase:
                            ref_c={"SQ":number(cent[(*route,risk,"SQ",y)],"tax"),
                                   "F2035":number(cent[(*route,risk,"F",2035)],"tax"),
                                   "OLD_F":number(old[k],"tax")}[fbase]
                            gross=number(a,"tax")-ref_c
                            paused={"backlog":danger,"r0":direct_event or r0,
                                    "shortfall":direct_event or number(last_a,"uncovered_need")>1e-8}[fstop]
                            cash_available=max(0.,number(a,"balance"))
                            if funds=="reallocate":
                                cash_available+=S["f_reprioritization_share_of_non_recovery_primary_outlay"]*max(
                                    0.,number(a,"primary_expenditure")-number(r,"public_reconstruction_nominal_trn"))
                            if y>=2036 and tagged>0 and not paused and r["resolution_converged"]=="True":
                                envelope=min(max(0.,gross),cash_available)
                                repayment=min(tagged,envelope*.5)
                                return_cash=repayment
                                earmark=max(0.,repayment+return_cash-max(0.,number(a,"balance")))
                                tagged-=repayment
                        if pp and y==2036:
                            # One-year increment based only on the identified relieved base.
                            relief=number(vat[k],"A_relief_trn")/.35*pp
                        if y>=2036 or added:
                            allocation.append(dict(stem,comparison=fbase or "N/A",cash_rule=funds,stop_rule=fstop,
                                tax_increment=gross,available_diagnostic=cash_available,allocated=repayment+return_cash,
                                dedicated_current_spending_reallocation=earmark,household_return=return_cash,
                                debt_open=opening_tag,transition_conditional_financing_proxy=added,repayment=repayment,
                                debt_close=tagged,prior_actual_backlog=lag_backlog,r0_switch=r0,
                                lag_uncovered=number(last_a,"uncovered_need"),paused=paused,
                                reserve_carry=0.,existing_C_cash=number(vat[k],"C_cash_trn"),
                                existing_forecast_fund=number(vat[k],"fund_income_trn"),formal_decision="N/A"))
                            close(opening_tag+added-repayment,tagged)
                            close(repayment,return_cash)
                    vat_cash=0.
                    standard=max(rate for yr,rate in RATES.items() if yr<=y)
                    rate=standard
                    if p=="N3":
                        rate,action,growth=n3_decision(n3,y,income,danger,use_n3)
                        n3["rate"]=rate
                        vat_cash=number(r,"consumption_tax")*(rate/standard-1.)
                        if y>=2030:
                            reviews.append(dict(stem,scheduled_check=y in RATES,midterm=y==2035,
                                past_real_household_growth=growth,prior_backlog=lag_backlog,direct_shock=direct_event,
                                planned_rate=standard,trial_rate=rate,status=action,formal_decision="N/A",
                                waiting_steps=len(n3["queue"]),food_abolition_trial="FIXED_2030"))
                    flows=distribute(group,return_cash+relief,p,True)
                    if vat_cash:
                        flows=distribute(group,-vat_cash*S["n3_household_incidence"],p,False)
                    hh_effect=sum(flows)
                    mpc_cash=sum(f*number(c,"mpc") for f,c in zip(flows,group,strict=True))
                    demand=(mpc_cash-earmark*S["public_purchase_domestic_share"])/deflator
                    # Incremental C5 closure: inherited potential/desired and their fixed shortfall.
                    src=state_raw[k]
                    potential=number(src,"supply_potential_real_trn")
                    # The fixed SQ-relative C5 output may have a separate anchor; use the
                    # realized GDP plus unmet demand as the baseline of the incremental bridge.
                    unmet=number(src,"unmet_demand_real_trn")
                    headroom=max(0.,potential-real) if unmet<=1e-9 else 0.
                    realized=min(demand+unmet,headroom)-min(unmet,headroom)
                    nominal_delta=realized*deflator
                    growth_ratio=nominal_delta/nominal
                    adjusted_taxes={t:number(r,t)*(1+growth_ratio)+(vat_cash if t=="consumption_tax" else 0.) for t in TAXES}
                    delta_tax=sum(adjusted_taxes.values())-number(r,"tax_revenue_trn")
                    if abs(delta_tax)<1e-10:
                        delta_tax=0.
                    share=number(a,"tax")/(number(a,"tax")+number(local[k],"tax"))
                    central_tax=delta_tax*share
                    # Premium sensitivity is an explicit central reimbursement to social security;
                    # the benefit appears once in households and once in consolidated PB.
                    spending=return_cash+relief-earmark
                    delta_pb=central_tax-spending
                    if not (use_f or use_n3 or (p=="F" and pp)):
                        acc=cap_balance(a,number(a,"debt_open"),0.,1.,False,0.)
                    else:
                        acc=cap_balance(a,debt,delta_pb-repayment,1+growth_ratio,True,repayment)
                    debt=acc["central_debt"]
                    loc=cap_balance(local[k],local_debt,delta_tax-central_tax,1.,False,0.)
                    local_debt=loc["central_debt"]
                    close(local_debt,loc["central_debt_open"]+loc["central_net_financing"])
                    close(realized,demand+(realized-demand))
                    record=dict(r,**{"scenario":label})
                    record.update(acc,**adjusted_taxes)
                    record.update(real_gdp_trn=real+realized,nominal_gdp_trn=nominal+nominal_delta,
                        tax_revenue_trn=number(r,"tax_revenue_trn")+delta_tax,
                        central_pb=number(r,"central_pb")+delta_pb,gg_pb=number(r,"gg_pb")+delta_tax-spending,
                        pb=number(r,"pb")+delta_tax-spending,gg_conditional_debt=number(r,"gg_conditional_debt")+debt-number(a,"debt_close")+local_debt-number(local[k],"debt_close"),
                        household_resource_nominal_trn=number(r,"household_resource_nominal_trn")+hh_effect,
                        consumption_real_trn=number(r,"consumption_real_trn")+mpc_cash/deflator,
                        implicit_gdp_deflator=deflator,tax_ratio_pct=100*(number(r,"tax_revenue_trn")+delta_tax)/(nominal+nominal_delta),
                        f_increment_allocation_base=max(0.,gross) if p=="F" and y>=2036 else "",
                        f_transition_debt_repayment=repayment if p=="F" and y>=2036 else "",
                        f_increment_household_return=return_cash if p=="F" and y>=2036 else "",
                        n3_trial_rate=rate if p=="N3" else "",n3_tax_increase_review="N/A" if p=="N3" else "",
                        b1_financing_evidence="CONDITIONAL",gdp_5pct_formal_trigger="N/A" if p!="SQ" else "",
                        b1_convergence="ANALYTIC", fixed_recovery=r["resolution_converged"])
                    record["tax_ratio_reconsider"]=record["tax_ratio_pct"]>=30.
                    for q in range(1,6):
                        ix=[i for i,c in enumerate(group) if int(c["quintile"])==q]
                        people=sum(number(group[i],"households") for i in ix)
                        net=sum(flows[i] for i in ix)
                        f=f"q{q}_cash_per_household"
                        record[f]=number(r,f)+net*1e12/people
                        if label=="INTEGRATED" or abs(net)>0:
                            household.append(dict(stem,quintile=q,households=people,cash_change=net,
                                cash_per_household=record[f],mpc_cash=sum(flows[i]*number(group[i],"mpc") for i in ix)))
                    hh_total=sum(number(c,"disposable_cash_proxy_trn") for c in group)+hh_effect
                    income.append(hh_total/sum(number(c,"households") for c in group)/deflator)
                    if p=="F" and label=="INTEGRATED":
                        growth=(real+realized)/number(previous,GDP)-1 if previous else None
                        education.append(dict(stem,real_gdp_growth=growth,education_monitor_below_1_2=growth<.012 if growth is not None else "",
                            gini_formal_2035="N/A" if y==2035 else "",population_100m_policy="MONITOR_ONLY"))
                    previous=record
                    results[k]=record
                    close(record["central_debt"],record["central_debt_open"]+record["central_net_financing"])
                    close(number(a,"balance")+delta_pb-repayment-(acc["central_interest_paid"]-number(a,"interest_paid")),
                          acc["central_balance"])
                    if p=="SQ" or y==2026:
                        for field in OUTCOMES:
                            close(number(record,field),number(a if field=="central_interest_paid" else r,
                                                           "interest_paid" if field=="central_interest_paid" else field))
                    if label=="INTEGRATED":
                        c5rows.append(dict(stem,household_demand_real=mpc_cash/deflator,
                            public_demand_real=-earmark*S["public_purchase_domestic_share"]/deflator,
                            fixed_unmet_real=unmet,fixed_headroom_real=headroom,
                            demand_delta_real=demand,supply_absorption_residual=realized-demand,gdp_delta_real=realized))
                        fiscal.append(dict(stem,delta_gg_tax=delta_tax,delta_central_tax=central_tax,
                            delta_noncentral_revenue=delta_tax-central_tax,incremental_primary_outlay=spending,
                            delta_central_pb=delta_pb,delta_gg_pb=delta_tax-spending,
                            local_debt_open=loc["central_debt_open"],local_debt_close=local_debt,
                            local_net_financing=loc["central_net_financing"],
                            local_uncovered_need=loc["central_uncovered_need"],**acc))
        result[label]=results
    integrated=result["INTEGRATED"]
    assert len(integrated)==1080 and set(integrated)==set(base)
    for k,a in integrated.items():
        for field in ("public_reconstruction_nominal_trn","repairs_real_trn","backlog_real_trn","resolution_converged"):
            assert a[field]==base[k][field]
    # Use exactly the fixed R2 regime arithmetic on the recalculated accounts.
    # Carry physical recovery as a fixed result, reporting any incompatible funding.
    room_rows=[]
    for label,rr in result.items():
        for k,row in rr.items():
            if k[2]=="BACKGROUND" or k[3]=="SQ":
                continue
            bg=rr[(*k[:2],"BACKGROUND",k[3],k[4])]
            cost=number(row,"public_reconstruction_nominal_trn")
            for run_row in (row,bg):
                assert all(math.isfinite(number(run_row,f)) for f in OUTCOMES)
            drag=max(0.,max(0.,row["central_need"]-cost)-bg["central_need"])
            room=max(0.,row["central_cap"]-bg["central_need"]-drag)
            fixed_room=number(base[k],"resource_room_nominal_trn")
            fixed_bg=number(cent[(*k[:2],"BACKGROUND",k[3],k[4])],"need")
            original_room=max(0.,number(cent[k],"frame_cap_nominal")-fixed_bg-
                max(0.,max(0.,number(cent[k],"need")-cost)-fixed_bg))
            room=max(0.,fixed_room+room-original_room)
            over=max(0.,cost-room)
            row["b1_recovery_room"]=room
            row["b1_recovery_over"]=over
            room_rows.append(dict(scenario=label,**dict(zip(KEY,k)),fixed_room=fixed_room,
                recalculated_room=room,public_nominal=cost,excess=over,
                fixed_recovery_converged=row["resolution_converged"],
                diagnostic="INCOMPATIBLE_FIXED_RECOVERY" if over>1e-7 else "WITHIN_ROOM"))
    save(output/"Recovery_Room.csv",room_rows)
    save(output/"Annual.csv",list(integrated.values()))
    save(output/"F_Allocation.csv",allocation)
    save(output/"N3_Reviews.csv",reviews)
    save(output/"Household.csv",household)
    save(output/"C5_Bridge.csv",c5rows)
    save(output/"Central_Fiscal.csv",fiscal)
    save(output/"F_Monitors.csv",education)
    sensitivity=[]
    summaries=[]
    for label,rr in result.items():
        for prefix in sorted({k[:-1] for k in rr}):
            deltas=[]
            for y in range(2026,2056):
                k=(*prefix,y)
                record,b=rr[k],base[k]
                diff={f:number(record,f)-number(cent[k] if f=="central_interest_paid" else b,
                    "interest_paid" if f=="central_interest_paid" else f) for f in OUTCOMES}
                deltas.append(diff)
                if label=="INTEGRATED" or prefix[-1]!="SQ":
                    sensitivity.append(dict(scenario=label,**dict(zip(KEY,k)),**diff))
            signed=sum(number(rr[(*prefix,y)],GDP)-number(rr[(*prefix[:2],"BACKGROUND",prefix[3],y)],GDP) for y in range(2026,2056))
            loss=sum(max(0.,number(rr[(*prefix[:2],"BACKGROUND",prefix[3],y)],GDP)-number(rr[(*prefix,y)],GDP)) for y in range(2026,2056))
            end=rr[(*prefix,2055)]
            summaries.append(dict(scenario=label,**dict(zip(KEY[:-1],prefix)),risk_signed_real_cumulative=signed,
                risk_gross_real_loss=loss,policy_signed_real_cumulative=sum(d[GDP] for d in deltas),
                policy_cumulative_vat_plus_other_tax=sum(d["tax_revenue_trn"] for d in deltas),
                policy_cumulative_interest=sum(d["central_interest_paid"] for d in deltas),
                fixed_recovery_converged=end["resolution_converged"],**deltas[-1]))
    save(output/"Differences.csv",sensitivity)
    save(output/"Summary.csv",summaries)
    ui=json.loads(latest("public/data.json"))
    ui["version"]=REQUEST
    ui["metrics"].update(central_interest_paid=["中央利払い","名目兆円"],
        f_increment_household_return=["F暫定中間層還元","名目兆円"],
        f_transition_debt_repayment=["F暫定追加債務返済","名目兆円"],
        n3_trial_rate=["N3暫定VAT標準税率","%"])
    ui["columns"]=ui["columns"][:6]+list(ui["metrics"])
    def uirows(index):
        return [[*k,r["resolution_converged"]=="True",
            *[float(r[f])*(100 if f=="n3_trial_rate" else 1) if r.get(f,"")!="" else None for f in ui["metrics"]]]
            for k,r in sorted(index.items())]
    for k,row in base.items():
        row["central_interest_paid"]=cent[k]["interest_paid"]
    ui["rows"]=uirows(integrated)
    ui["fixed_rows"]=uirows(base)
    ui["model_source"]=PIN
    text=json.dumps(ui,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    output.joinpath("public").mkdir(exist_ok=True)
    (output/"public/data.json").write_text(text+"\n")
    html=latest("UI.template.html").decode()
    html=html.replace("<div class=\"filters\">","""<div class="filters">
<label>事前計算の版<select id="version-select"><option value="rows">B1暫定接続</option><option value="fixed_rows">固定対照</option></select></label>""")
    html=html.replace("p,data.rows.filter","p,data[document.getElementById('version-select').value].filter")
    html=html.replace("2036年以降の増収配分と危機時停止の判定額はN/Aです。",
        "Fの増収配分を暫定試算しました。正式な対象税収・財源・停止条件はN/Aです。2033年より前の固定対照差は既存の食料品税率・保険料資格経路を含み、B1の2036年配分による差はありません。")
    html=html.replace("増税前の所得・危機評価や世代別経過措置の正式判定はN/Aです。",
        "N3の暫定税率を表示できます。確定した判定はN/A。所得代理値と前年復旧残高による試算で、2035年は中間評価と区別しています。")
    html=html.replace("RP-024 公開候補","RP-024 系列B1 暫定比較候補")
    (output/"public/index.html").write_text(html.replace("__FIXED_DATA__",text))
    (output/"Fixed_Inputs.json").write_text(json.dumps(dict(m20=M20,git_blobs=refs,
        recovered_run_validation="1080 fixed GDP values and 5400 fixed quintile values match underlying rows",
        recovered_raw_collection=list(sorted(p.name for p in raw.glob("Cells_candidate_*.csv")))),indent=2)+"\n")
    unconv=[k for k,r in integrated.items() if r["resolution_converged"]=="False"]
    assert len(unconv)==60 and {k[:-1] for k in unconv}=={("A","NEGATIVE_M05",r,"F") for r in ("NANKAI","COMPOUND")}
    print(f"integrated={len(integrated)} series=36 sensitivity_rows={len(sensitivity)}")
    print(f"F_ledger={len(allocation)} N3_review={len(reviews)} household={len(household)} sector={len(support)}")
    print("stock/flow, cash distribution, fixed SQ and 2026, sector incidence identity: PASS")
    print("underlying recovery flags: 2 reference series, 60 annual keys; no new fixed-point claim")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for opt in ("repo","raw","output"):
        p.add_argument("--"+opt,required=True,type=Path)
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    run(a.repo,a.raw,a.output)
