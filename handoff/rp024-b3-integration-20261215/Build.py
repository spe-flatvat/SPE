"""Assemble and verify the independent B3 outputs, then refresh the fixed UI."""
import argparse
import collections
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
from Run import B1,B23,B24,PIN,DIR,pinned

REQUEST="622fa8b553b13329c247583f02ccba40bfc44290"
B2="b64b935878f3641fb32491a106bfde7a2e202f7f"
B22="4594ba177cf0b8335c0fee905181fadd7b008a9a"
HOME="handoff/rp024-policy-connection-completion-20261214/"
KEY=("condition","path","risk_case","policy","year")
METRICS={
 "real_gdp_trn":("実質GDP","実質兆円"),"nominal_gdp_trn":("名目GDP","兆円"),
 "desired_real_trn":("希望需要","実質兆円"),"supply_potential_real_trn":("供給上限","実質兆円"),
 "unmet_demand_real_trn":("未充足需要","実質兆円"),"headroom":("供給上限−希望需要","実質兆円"),
 "c5_other_desired":("C5 その他希望需要差（対SQ）","実質兆円"),
 "c5_unmet_effect":("C5 上限制約差（対SQ）","実質兆円"),
 "capital_policy_stock_real_trn":("政策資本ストック代理値","実質兆円"),
 "capital_service_real_trn":("共通物的資本サービス","実質兆円"),
 "market_investment":("需給フィードバックの設備注文振替","実質兆円"),
 "market_stock":("需給フィードバック差分資本","実質兆円"),
 "facility_net_service":("施設資本サービスの置換差","実質兆円"),
 "investment_real_trn":("既存投資表示","実質兆円"),
 "investment_with_market":("既存投資表示＋設備注文振替","実質兆円"),
 "effective_labor":("有効労働（比較可能な系列）","人相当"),
 "implicit_gdp_deflator":("GDPデフレータ","指数"),
 "consumption_real_trn":("実質消費","実質兆円"),
 "tax_revenue_trn":("税収","兆円"),"gg_pb":("一般政府PB","兆円"),
 "central_debt":("中央条件付き債務","兆円"),"central_uncovered_need":("中央未充当必要額","兆円"),
 "central_interest_paid":("中央利払い","兆円"),"central_assets":("中央条件付き資産","兆円"),
 "household_resource_nominal_trn":("家計名目資源代理値","兆円"),
 **{f"q{i}_cash_per_household":(f"家計第{i}五分位 可処分現金代理値","円／世帯") for i in range(1,6)},
 "backlog_real_trn":("復旧残高","実質兆円"),"reconstruction_net_demand_real_trn":("純復旧需要","実質兆円"),
 "public_reconstruction_nominal_trn":("復興公費","兆円"),"recovery_year":("復旧終了年","年"),
 "resource_room_nominal_trn":("復旧の名目資金室","兆円"),
 "n3_rate_pct":("N3 暫定VAT標準税率","%"),"tax_ratio_pct":("税収／名目GDP","%"),
 "social_contributions":("社会保険料（一般政府）","兆円"),
 "risk_signed":("GDP年差（同一モデル・政策の平時比）","実質兆円"),
 "risk_signed_cumulative":("GDP符号付き累積差（平時比）","実質兆円"),
 "risk_loss_cumulative":("GDP損失のみ累計（平時比）","実質兆円"),
 "risk_loss_pct":("GDP年次損失率（絶対損失のみ）","%"),
 "risk_loss_cumulative_pct":("GDP累積損失率（絶対損失のみ）","%"),
 "risk_signed_cumulative_pct":("GDP符号付き累積差率（平時比）","%"),
 "size_effect":("規模効果（SQ比追加危機差）","実質兆円"),
 "sensitivity_effect":("感応度効果（SQ比追加危機差）","実質兆円"),
 "gdp_delta_base":("GDP水準差（BASE比）","実質兆円"),
 "gdp_delta_base_background":("平時GDP水準差（BASE比）","実質兆円"),
 "gdp_paired_effect":("危機効果の差の差（BASE比）","実質兆円"),
}
GDP="real_gdp_trn"
YEARS=range(2026,2056)
MODES=("BASE","FACILITY","FEEDBACK")
TOL=2e-7

def read(payload):
    return list(csv.DictReader(io.StringIO(payload.decode())))

def key(row):
    return tuple(row[k] if k!="year" else int(row[k]) for k in KEY)

def index(data):
    values={key(r):r for r in data}
    assert len(values)==len(data)
    return values

def val(r,k):
    a=r.get(k)
    return None if a in ("",None) else float(a)

def ck(a,b,tol=TOL):
    assert a is not None and b is not None and math.isclose(a,b,abs_tol=tol,rel_tol=2e-10),(a,b)

def save(path,rows):
    with path.open("w",newline="",encoding="utf-8") as h:
        w=csv.DictWriter(h,list(dict.fromkeys(k for r in rows for k in r)),lineterminator="\n")
        w.writeheader()
        w.writerows({k:format(v,".13g") if isinstance(v,float) else v for k,v in r.items()} for r in rows)

def check_fiscal(rows):
    keys={(key(r),r["scope"]) for r in rows}
    assert len(keys)==len(rows)
    for r in rows:
        ck(val(r,"debt_close"),val(r,"debt_open")+val(r,"net_financing"))
        ck(val(r,"assets_close"),val(r,"assets_open")+val(r,"asset_acquisition")-val(r,"asset_drawdown"))

def household(root,label):
    cells=[r for f in sorted(root.glob(f"Cells_{label}_*.csv")) for r in read(f.read_bytes())]
    assert len({(key(r),r["cell"]) for r in cells})==len(cells)
    group=collections.defaultdict(lambda:[0.,0.])
    for r in cells:
        ix=(key(r),int(r["quintile"]))
        group[ix][0]+=val(r,"disposable_cash_proxy_trn")
        group[ix][1]+=val(r,"households")
    out={}
    for k,q in group:
        amount,people=group[k,q]
        assert people>0
        out.setdefault(k,{})[f"q{q}_cash_per_household"]=amount*1e12/people
    assert all(len(r)==5 for r in out.values())
    return out

def load_native(root,label):
    a=index(read((root/f"Annual_{label}.csv").read_bytes()))
    c=index(read((root/f"C5_{label}.csv").read_bytes()))
    f=read((root/f"Fiscal_{label}.csv").read_bytes())
    check_fiscal(f)
    assert len(f)==4*len(a) and set(a)==set(c)
    s=index([r for r in read((root/"Social_Contributions.csv").read_bytes()) if r["scenario"]==label]) if (root/"Social_Contributions.csv").exists() else {}
    h=household(root,label)
    if label=="NATIVE_N3" and set(h)!={*a}:
        # The B1 handoff recovered native cells for N3 only. Other quintiles
        # are retained from the exact B1 Integrated_Annual baseline.
        assert set(h)=={k for k in a if k[3]=="N3"}
    else:
        assert set(h)==set(a)
    t=index(read((root/"Intervention_Trace.csv").read_bytes())) if (root/"Intervention_Trace.csv").exists() else {}
    return a,c,f,s,h,t

def check_stock(r,physical,y):
    dep=physical["depreciation"] if y>2026 else 0.
    close=val(r,"capital_open_real_trn")*(1-dep)+physical["productive_pool"]*dep-val(r,"displaced_real_trn")
    close+=val(r,"repairs_real_trn")-val(r,"damage_tw_real_trn")-val(r,"damage_na_real_trn")
    ck(val(r,"capital_close_real_trn"),close)
    assert val(r,"work_units")<=min(physical["material_annual"],physical["workforce_annual"])+1e-9

def ui(repo,output,models):
    web=output/"public"
    web.mkdir(exist_ok=True)
    template=pinned(repo,B1,HOME+"public/index.html").decode()
    lines={}
    for name,items in models.items():
        selected={k:r for k,r in items.items() if name!="FACILITY" or k[3]=="F"}
        lines[name]=[[*k,r["converged"],*[r.get(m) for m in METRICS]] for k,r in sorted(selected.items())]
        (web/f"{name}.js").write_text(f'window.SPE_ROWS["{name}"]='+json.dumps(lines[name],
            ensure_ascii=False,separators=(",",":"),allow_nan=False)+";\n",encoding="utf-8")
    scripts='<script>window.SPE_ROWS={};</script>'+''.join(f'<script src="{m}.js"></script>' for m in MODES)
    template,n=re.subn(r'<script type="application/json" id="fixed-data">[^\n]*</script>',scripts,template)
    assert n==1
    template,n=re.subn(r'<select id="version-select">.*?</select>',
        '<select id="version-select"><option value="BASE">BASE（B1基準）</option><option value="FACILITY">FACILITY（試験）</option><option value="FEEDBACK">FEEDBACK（試験）</option></select>',template)
    assert n==1
    template=template.replace("RP-024 系列B1 暫定比較候補","RP-024 系列B3 暫定比較候補")
    original='const data = JSON.parse(document.getElementById("fixed-data").textContent);'
    meta=dict(metrics=METRICS,version=REQUEST,policy_source="ed36668086af97f1b7cb43f86f694adab86c3b32",model_source=B1)
    assert template.count(original)==1
    template=template.replace(original,"const data="+json.dumps(meta,ensure_ascii=False)+";")
    source="data[document.getElementById('version-select').value].filter"
    assert template.count(source)==1
    template=template.replace(source,"(SPE_ROWS[model==='FACILITY'&&p!=='F'?'BASE':model]||[]).filter")
    template=template.replace('  const [condition,path]=','  const model=document.getElementById("version-select").value;\n  const [condition,path]=')
    template=template.replace('  status.hidden=!status.textContent;', '''  status.hidden=!status.textContent;
  document.getElementById("model-note").textContent={
    BASE:"BASE。B1固定基準。N3の暫定税率列を固定。",
    FACILITY:"FACILITY。F教育施設資本台帳の試験。SQ・N3はBASEを参照。",
    FEEDBACK:"FEEDBACK。共通の前年需給差5%、前年GDP1%上限の試験。係数は未較正、正式採用前。"
  }[model];''')
    template=template.replace('<h2 id="chart-title">','<p id="model-note" class="note" aria-live="polite"></p>\n<h2 id="chart-title">')
    template=template.replace('<p><a href="data.json">機械可読データ（JSON）</a></p>',
        '<p>年次CSV <a href="../Annual_BASE.csv">BASE</a> ／ <a href="../Annual_FACILITY.csv">FACILITY（F）</a> ／ <a href="../Annual_FEEDBACK.csv">FEEDBACK</a></p>')
    template=template.replace("計算原本は data.json に収録されています。","計算原本は各モデルの年次CSVに収録されています。")
    template=template.replace("N3の暫定税率を表示できます。","N3の暫定税率はB1の固定列です。")
    template=template.replace("</ul>\n<p class=\"note\">政策本文",
        "<li>復旧の終了と供給上限への到達は別の指標です。供給余力や危機損失差は順位付けに使いません。</li>\n</ul>\n<p class=\"note\">政策本文")
    (web/"index.html").write_text(template,encoding="utf-8")
    # Read emitted static data back and compare to the independent CSV rows.
    for name in MODES:
        reloaded=json.loads((web/f"{name}.js").read_text().split("=",1)[1].strip().removesuffix(";"))
        checked=index(read((output/f"Annual_{name}.csv").read_bytes()))
        assert set(checked)=={tuple(v[:5]) for v in reloaded}
        for prefix in reloaded:
            original=checked[tuple(prefix[:5])]
            assert (original["converged"]=="True")==prefix[5]
            for f,value in zip(METRICS,prefix[6:],strict=True):
                expected=val(original,f)
                if expected is None:
                    assert value is None
                else:
                    ck(value,expected)

def run(repo,roots,out):
    references=[]
    def source(pin,path):
        payload=pinned(repo,pin,path)
        references.append(dict(commit=pin,path=path,bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest()))
        return payload
    b1=index(read(source(B1,HOME+"Integrated_Annual.csv")))
    assert len(b1)==1080
    for pin,path in (
        (REQUEST,"handoff/rp024-b3-integration-request-20261215/Request.md"),
        (B1,HOME+"N3_Reviews.csv"),(B1,HOME+"public/index.html"),
        (B2,"handoff/rp024-risk-deterioration-analysis-20261214/Report.md"),
        (B22,"handoff/rp024-f-crisis-gdp-cause-analysis-20261215/Report.md"),
        (B23,"handoff/rp024-supply-capacity-transmission-20261215/Facility.py"),
        (B24,"handoff/rp024-common-supply-feedback-20261215/Market.py"),
        (PIN,DIR+"/Dependencies.json"),
        ("5fc2ccdac6328feb5511e0ce3bc8528c6f64ade0","handoff/claude-rp024-recalculation-check-20261214/Report.md")):
        source(pin,path)
    physical=json.loads(source("5fa8272deacc7adc14b9229e66a8e55cc3ec73d5","handoff/chatgpt-capital-recovery-addon-20261207/Parameters.json"))
    education_a={int(r["year"]):val(r,"common_deflator") for r in read(source(
        "6ffd83bb2ce4944ea59690b63e93aca1f6826c40","handoff/f-integrated-20261121/Annual.csv"))
        if r["case"]=="FULL_ADDITIONAL"}
    assert len(education_a)==30
    base=load_native(roots["base_raw"],"NATIVE_N3")
    baseline=load_native(roots["base"],"BASE")
    fac=load_native(roots["facility"],"FACILITY")
    feedback=load_native(roots["feedback"],"FEEDBACK")
    assert len(baseline[0])==180 and set(base[0])==set(b1)==set(fac[0])==set(feedback[0])
    for k,r in baseline[0].items():
        for m in (GDP,"nominal_gdp_trn","tax_revenue_trn","gg_pb","central_debt","central_uncovered_need","backlog_real_trn","unmet_demand_real_trn"):
            ck(val(r,m),val(b1[k],m))
        for q,v in baseline[4][k].items():
            ck(v,val(b1[k],q),1e-5)
        assert r["resolution_converged"]==b1[k]["resolution_converged"]
    for k,r in fac[0].items():
        if k[3]!="F":
            for m in (GDP,"nominal_gdp_trn","tax_revenue_trn","gg_pb","central_debt","backlog_real_trn"):
                ck(val(r,m),val(b1[k],m))
            assert r["resolution_converged"]==b1[k]["resolution_converged"]
    models={}
    convergence=[]
    for label,(annual,c5,accounts,social,hh,trace) in zip(MODES,(base,fac,feedback),strict=True):
        integrated={}
        independent=[]
        diag_fiscal=[]
        for r in accounts:
            if label!="FACILITY" or r["policy"]=="F":
                diag_fiscal.append(r)
        if label!="BASE":
            for scope in sorted({r["scope"] for r in diag_fiscal}):
                save(out/f"Fiscal_{label}_{scope}.csv",[r for r in diag_fiscal if r["scope"]==scope])
        for k,n in sorted(annual.items()):
            if label=="FACILITY" and k[3]!="F":
                integrated[k]=dict(models["BASE"][k],model="FACILITY",source="BASE_REFERENCE")
                continue
            ref=b1[k]
            cb=c5[k]
            sq=annual[(*k[:3],"SQ",k[-1])]
            check_stock(n,physical,k[-1])
            d=val(n,"desired_real_trn")
            cap=val(n,"supply_potential_real_trn")
            ck(val(n,GDP),min(d,cap))
            ck(val(cb,GDP),val(n,GDP))
            ck(val(n,"unmet_demand_real_trn"),max(0.,d-cap))
            ck(sum(val(cb,m) for m in ("supply_side_core","supply_absorbed","demand_C","demand_I","demand_other")),
               val(n,GDP)-val(sq,GDP))
            conv=n["resolution_converged"]=="True"
            over=val(n,"funding_over_nominal_trn")
            if conv:
                assert over<=1e-9
            if k[-1]==2026 or label=="BASE":
                for m in (GDP,"nominal_gdp_trn","tax_revenue_trn","gg_pb","central_debt","backlog_real_trn"):
                    ck(val(n,m),val(ref,m))
                assert n["resolution_converged"]==ref["resolution_converged"]
            if label=="BASE":
                for m,v in hh.get(k,{}).items():
                    ck(v,val(ref,m),1e-5)
            g=dict(zip(KEY,k),model=label,source="B1_FIXED" if label=="BASE" else "NATIVE",converged=conv)
            g.update({m:val(n,m) for m in METRICS if m in n})
            if label=="BASE":
                g.update({m:val(ref,m) for m in METRICS if ref.get(m) not in (None,"")})
            g.update((k2,val(ref,k2)) for k2 in ref if k2.startswith("q") and "_cash_per_household" in k2)
            if label!="BASE":
                g.update(hh[k])
            age=val(ref,"n3_trial_rate")
            g.update(n3_rate_pct=age*100 if age is not None else None,
                tax_ratio_pct=100*val(n,"tax_revenue_trn")/val(n,"nominal_gdp_trn"),
                social_contributions=val(social[k],"social_contributions") if k in social else val(ref,"social_contributions"),
                headroom=cap-d,
                c5_other_desired=val(cb,"demand_other")+val(n,"unmet_demand_real_trn")-val(sq,"unmet_demand_real_trn"),
                c5_unmet_effect=-val(n,"unmet_demand_real_trn")+val(sq,"unmet_demand_real_trn"),
                effective_labor=None,actual_debt=None,gdp_5pct_formal_trigger=("N/A" if k[3]!="SQ" else ""),
                f_increment_household_return=val(ref,"f_increment_household_return"),
                f_transition_debt_repayment=val(ref,"f_transition_debt_repayment"),
                n3_tax_increase_review="N/A" if k[3]=="N3" else "",
                recovery_iterations=int(n["resolution_iterations"]),funding_over=over)
            if k in trace:
                t=trace[k]
                y=k[-1]
                prev=trace.get((*k[:-1],y-1))
                if label=="FACILITY":
                    g["facility_net_service"]=val(t,"facility_service_net")
                    g["effective_labor"]=val(t,"labor")
                    ck(val(t,"facility_service_net"),val(t,"facility_service_new")-val(t,"facility_service_old"))
                    ck(val(t,"facility_tag_close"),(1-val(t,"capital_depreciation"))*val(t,"facility_tag_open")+val(t,"facility_filtered_real"))
                    asset_deflator=education_a[y] if k[0]=="A" else val(t,"coreD")
                    ck(val(t,"facility_physical_close"),
                       (1-val(t,"facility_depreciation"))*val(t,"facility_physical_open")+val(t,"facility_domestic_nom")/asset_deflator)
                    if prev:
                        ck(val(t,"facility_physical_open"),val(prev,"facility_physical_close"))
                        ck(val(t,"facility_tag_open"),val(prev,"facility_tag_close"))
                else:
                    f=val(t,"investment_real")
                    g.update(market_investment=f,market_stock=val(t,"stock_close"),investment_with_market=val(n,"investment_real_trn")+f)
                    ck(f+val(t,"counterpart_consumption_real"),0.)
                    ck(f,max(-val(t,"budget_limit"),min(val(t,"budget_limit"),.05*val(t,"lagged_signed_gap"))))
                    ck(val(t,"stock_close"),(1-val(t,"depreciation"))*val(t,"stock_open")+f)
                    ck(val(t,"service_real"),val(t,"capital_yield")*(1-val(t,"depreciation"))*val(t,"stock_open"))
                    if prev:
                        ck(val(t,"lagged_signed_gap"),val(prev,"signed_gap"))
                        ck(val(t,"stock_open"),val(prev,"stock_close"))
                        ck(val(t,"budget_limit"),.01*val(annual[(*k[:-1],y-1)],GDP))
                        assert -f<=3*val(prev,"core_real")*val(t,"depreciation")+1e-9
                    assert val(n,"consumption_real_trn")-f>=0.
            elif label!="BASE":
                raise ValueError(("missing actual run trace",label,k))
            integrated[k]=g
            independent.append(g)
            if not conv:
                calc=None
                if n["need_work"] and n["physical_limit"]:
                    cost=.6*val(n,"implicit_gdp_deflator")
                    calc=min(val(n,"need_work"),val(n,"physical_limit"),val(n,"resource_room_nominal_trn")/cost)-val(n,"work_units")
                convergence.append(dict(model=label,**dict(zip(KEY,k)),iterations=g["recovery_iterations"],
                    work_residual=calc,funding_over=over,source=g["source"]))
        models[label]=integrated
        # Include model-specific traces only for independent series.
        if trace:
            save(out/f"Trace_{label}.csv",list(trace.values()))
        # Annual tables are emitted after derived metrics are added.
    for label,pin,subdir,name in (
        ("FACILITY",B23,"rp024-supply-capacity-transmission-20261215","Experiment_Annual.csv"),
        ("FEEDBACK",B24,"rp024-common-supply-feedback-20261215","Experiment_Annual.csv"),
    ):
        old=index(read(source(pin,"handoff/"+subdir+"/"+name)))
        for k,row in old.items():
            if k[3]=="N3":
                continue  # B1 freezes a different native N3 VAT schedule.
            if label=="FACILITY" and k[3]!="F":
                continue
            for m in (GDP,"nominal_gdp_trn","desired_real_trn","supply_potential_real_trn","backlog_real_trn"):
                ck(models[label][k][m],val(row,m))
    summaries=[]
    for label,a in models.items():
        for prefix in sorted({k[:-1] for k in a}):
            c,p,risk,policy=prefix
            scope=[a[(*prefix,y)] for y in YEARS]
            start={"TAIWAN":2027,"COMPOUND":2031,"NANKAI":2031}.get(risk)
            recovery=next((q["year"] for q in scope if start and q["year"]>=start
                          and all(z["backlog_real_trn"]<1e-8 for z in scope if z["year"]>=q["year"])),None)
            signed=loss=denom=0.
            for n in scope:
                y=n["year"]
                bg=a[c,p,"BACKGROUND",policy,y]
                cmp=a[c,p,risk,"SQ",y]
                sn=a[c,p,"BACKGROUND","SQ",y]
                fixed=models["BASE"][c,p,risk,policy,y]
                fixed_bg=models["BASE"][c,p,"BACKGROUND",policy,y]
                s=n[GDP]-bg[GDP]
                signed+=s
                lost=max(0.,-s)
                loss+=lost
                denom+=bg[GDP]
                scale=(bg[GDP]-sn[GDP])*(cmp[GDP]/sn[GDP]-1)
                reactivity=bg[GDP]*(n[GDP]/bg[GDP]-cmp[GDP]/sn[GDP])
                ck(scale+reactivity,s-(cmp[GDP]-sn[GDP]))
                n.update(recovery_year=recovery,risk_signed=s,risk_signed_cumulative=signed,risk_loss_cumulative=loss,
                    risk_loss_pct=100*lost/bg[GDP],risk_loss_cumulative_pct=100*loss/denom,
                    risk_signed_cumulative_pct=100*signed/denom,size_effect=scale,sensitivity_effect=reactivity,
                    gdp_delta_base=n[GDP]-fixed[GDP],gdp_delta_base_background=bg[GDP]-fixed_bg[GDP],
                    gdp_paired_effect=(n[GDP]-fixed[GDP])-(bg[GDP]-fixed_bg[GDP]))
            last=scope[-1]
            summaries.append(dict(model=label,condition=c,path=p,risk_case=risk,policy=policy,
                source=last["source"],converged=all(q["converged"] for q in scope),recovery_year=recovery,
                gdp_2055=last[GDP],risk_signed_cumulative=signed,risk_loss_cumulative=loss,
                risk_loss_cumulative_pct=100*loss/denom,paired_cumulative=sum(q["gdp_paired_effect"] for q in scope),
                annual_model_change_2055=last["gdp_delta_base"],central_debt_2055=last["central_debt"],
                uncovered_2055=last["central_uncovered_need"]))
        save(out/f"Annual_{label}.csv",[r for r in a.values() if r["source"]!="BASE_REFERENCE"])
    counts={m:sum(r["source"]!="BASE_REFERENCE" for r in a.values()) for m,a in models.items()}
    assert counts=={"BASE":1080,"FACILITY":360,"FEEDBACK":1080}
    save(out/"Series_Summary.csv",summaries)
    save(out/"Nonconvergence.csv",convergence)
    ui(repo,out,models)
    (out/"Fixed_Inputs.json").write_text(json.dumps(references,indent=2)+"\n",encoding="utf-8")
    (out/"Validation.json").write_text(json.dumps(dict(independent_rows=counts,native_main_rows=1440,
        base_replay_rows=len(baseline[0]),facility_reference_rows=720,
        nonconverged={m:len({key(r)[:-1] for r in convergence if r["model"]==m}) for m in MODES},
        checks="keys, B1 controls, household cells, native stock flows, C5, cap, recovery room, FEEDBACK budget and lag"),indent=2)+"\n")
    print("PASS",counts,"native main 1440; BASE replay",len(baseline[0]),"reference flags",len(convergence))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ("repo","base-raw","base","facility","feedback","out"):
        p.add_argument("--"+flag,type=Path,required=True)
    a=p.parse_args()
    run(a.repo,vars(a),a.out)
