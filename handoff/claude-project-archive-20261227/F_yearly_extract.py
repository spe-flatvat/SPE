# SPE F施策 年次値の取り出し(作業用・DRAFT・非正式)。SPE_5case_recompute.py と同じ規約で F を走らせ、年ごとの値を表示する。
# 依存: spe-flatvat/spe engine (commit a40f070e)。SPE_5case_recompute.py と同じディレクトリに置く。リポジトリへの書込みはしない。
import sys
sys.path.insert(0,'/home/claude'); sys.path.insert(0,sys.argv[1] if len(sys.argv)>1 else '/home/claude/spe-flatvat/spe/engine')
import importlib.util
spec=importlib.util.spec_from_file_location('rc','/home/claude/SPE_5case_recompute.py'); rc=importlib.util.module_from_spec(spec); spec.loader.exec_module(rc)
from prototype import SimulationState, transition_year, transition_year_demographics
from m14_wage_anchor import wage_growth_rate
PHI,ALPHA=rc.PHI,rc.ALPHA
st=SimulationState(year=2025,real_gdp=580.0,nominal_gdp=600.0,tax_revenue=80.0,expenditure=108.0,population=121_500_000,deaths=1_590_000,births=640_000)
anchors={2026:400.0,2055:860.0}
rows={}
for t in range(2026,2056):
    wg=0.0 if t==2026 else wage_growth_rate(anchors,t)
    m=rc.migration('F',t)
    dem=transition_year_demographics(previous_state=st,death_rate_coefficient=1.015,birth_decline_coefficient=0.975,phi=PHI,real_wage_growth_rate=wg,net_migration=m)
    pg=dem.population/st.population-1
    cons=(0.3 if t<=2027 else 0.5 if t<=2031 else 0.7)/100
    inv=(0.3 if t<=2029 else 0.5)/100
    edu=(0.3 if t>=2028 else 0.0)/100
    el=1.5 if t<=2032 else 1.7 if t<=2040 else 2.0
    eg=0.025 if t<=2034 else 0.015 if t<=2044 else 0.010
    r=transition_year(st,death_rate_coefficient=1.015,birth_decline_coefficient=0.975,phi=PHI,real_wage_growth_rate=wg,net_migration=m,total_population_growth_rate=pg,aging_drag=rc.drag_pp(t)/100,base_growth_rate=0.01,consumption_stimulus_effect=cons,investment_promotion_effect=inv,education_effect=edu,risk_shock=rc.risk_pct(t)/100,alpha=ALPHA,base_inflation_rate=0.02,risk_event_inflation_impact=rc.infl_extra(t),consumption_tax_transitional_factor=0.0,tax_elasticity=el)
    real=st.real_gdp*(1+r.real_gdp_growth_rate); nom=st.nominal_gdp*(1+r.nominal_gdp_growth_rate)
    tax=r.tax_revenue_before_cap*(0.9 if t==2031 else 1.0); capped=min(tax,nom*0.30)
    exp=st.expenditure*(1+eg)
    st=SimulationState(year=t,real_gdp=real,nominal_gdp=nom,tax_revenue=capped,expenditure=exp,population=dem.population,deaths=dem.deaths,births=dem.births)
    rows[t]=(real,nom,capped,exp,max(exp-capped,0),dem.population/1e4,dem.births/1e4,rc.wage('F',t) if False else 400*(860/400)**((t-2026)/29),capped/nom*100,r.real_gdp_growth_rate*100, capped>=nom*0.30-1e-9)
print('year real nom tax exp bond pop births wage tax/gdp realg capped')
for t in (2026,2027,2030,2035,2040,2045,2050,2055):
    print(t,*[f'{v:.2f}' if not isinstance(v,bool) else v for v in rows[t]])
print('max tax/gdp',max(v[8] for v in rows.values()), 'any capped',any(v[10] for v in rows.values()), 'any bond>0',[t for t,v in rows.items() if v[4]>0][:5])
print('min realg',min((v[9],t) for t,v in rows.items()))
print('first/last bonds', rows[2026][4], rows[2055][4])
