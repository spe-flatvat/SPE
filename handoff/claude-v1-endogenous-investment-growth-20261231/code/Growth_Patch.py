"""Research only (2026-12-31 endogenous investment / credit / capacity study).

Apply to <stage> after, in this order:  Claude Structural_Patch.py (d47e0ed)  ->  Work InvestmentResponse.py copied into
<stage> and Work Investment_Patch.py (a776e506)  ->  this file.  Every switch is unset by default and unset leaves every
number unchanged.  No switch reads the policy name.

Candidate switch
SPE_IMPORT_ELAST=<sigma 0..2>
    Imports answer to the domestic/foreign relative price, the missing counterpart of the export response:
    import content m_t = min(0.6, m0 x r_t^sigma), r_t = domestic deflator / external reference price (the same r_t as the
    export equation).  The exchange rate is fixed, as elsewhere in the engine.

Diagnostic switches (never part of a candidate)
SPE_DIAG_GOV_SCALE=CAPACITY     central/local supplies and public capital move in proportion to production capacity
SPE_DIAG_EXPORT_SCALE=CAPACITY  export orders move in proportion to production capacity
SPE_DIAG_WEALTH=OFF             sets c_wealth=0.  Has no effect in this stage: the native household rule sets consumption
SPE_DIAG_LIQUIDITY=LOCKED       firms cannot spend accumulated deposits (current cash flow and credit only)
SPE_DIAG_CREDIT=OFF             no new corporate loan approval
SPE_DIAG_INVEST=DEMAND_ONLY     capital target follows expected orders without any profitability condition
"""
import sys
from pathlib import Path

stage = Path(sys.argv[1])
path = stage / "AgentYear.py"
source = path.read_text()
if "SPE_IMPORT_ELAST" in source:
    raise ValueError("already patched")
if "SPE_STRUCT_" not in source or "SPE_DEMAND_INVESTMENT_WEIGHT" not in source:
    raise ValueError("apply the structural and investment patches first")


def replace(old, new):
    global source
    if source.count(old) != 1:
        raise ValueError(("unexpected source", old, source.count(old)))
    source = source.replace(old, new)


# ---- switches and behaviour parameters
replace('        state=build_agent(a.claude,a.claude/"Data/Opening_Balance_Sheet_BOJ2026Q1.csv",anchor,p)\n',
        '''        state=build_agent(a.claude,a.claude/"Data/Opening_Balance_Sheet_BOJ2026Q1.csv",anchor,p)
        allowed={"SPE_DIAG_GOV_SCALE":("","CAPACITY"),"SPE_DIAG_EXPORT_SCALE":("","CAPACITY"),"SPE_DIAG_WEALTH":("","OFF"),
                 "SPE_DIAG_LIQUIDITY":("","LOCKED"),"SPE_DIAG_CREDIT":("","OFF"),"SPE_DIAG_INVEST":("","DEMAND_ONLY")}
        for key_,values_ in allowed.items():
            if os.getenv(key_,"") not in values_:
                raise ValueError((key_,os.getenv(key_)))
        if os.getenv("SPE_DIAG_WEALTH"):
            state.bp["c_wealth"]=0.0
        grow_sigma=float(os.getenv("SPE_IMPORT_ELAST","0") or 0)
        if not 0.0<=grow_sigma<=2.0:
            raise ValueError("SPE_IMPORT_ELAST outside [0,2]")
        grow_m0=state.m_ratio
''')

# ---- import content follows the relative price; set before the year's trials
replace('            ps=pp.begin(year,ANCHOR); d=ps["adjusted_deflator"]\n',
        '''            ps=pp.begin(year,ANCHOR); d=ps["adjusted_deflator"]
            grow_rel=1.0
            if grow_sigma:
                grow_ref=float(json.loads(os.environ["SPE_RISK_OPTIONS"])["b103_external_reference"])
                grow_rel=d/((600.0/580.0)*(1.0+grow_ref)**(year-2026))
                state.m_ratio=min(0.6,grow_m0*grow_rel**grow_sigma)
''')

# ---- diagnostic: government purchases follow capacity
replace('                struct_box=(struct_cut,struct_fill)\n',
        '''                struct_box=(struct_cut,struct_fill)
                if os.getenv("SPE_DIAG_GOV_SCALE"):
                    k_=caprow["capacity"]/580.0
                    for scope_,v in rules.items():
                        if scope_=="SOCIAL_SECURITY":
                            continue
                        if v["supplies"]>0:
                            v["supplies"]*=k_
                        gross_=v["depreciation"]+v["net_fixed_capital"]
                        if gross_>0:
                            v["net_fixed_capital"]=k_*gross_-v["depreciation"]
''')

# ---- diagnostic: export orders follow capacity
replace("STRUCT_EXPORT(t, defl)*defl", "STRUCT_EXPORT(t, defl)*((float(iv['capacity'])/580.0) if DIAG_EXPORT else 1.0)*defl")

# ---- diagnostics on the corporate funding route actually used (CorporateFunding plan + StagedNFC opening application)
replace('approval=max(0.,iv["credit_approve_nfc"]))', 'approval=max(0.,iv["credit_approve_nfc"])*DIAG_BANK)')
replace('funding_inputs = dict(opening=max(0.,old[("NFC","DEP")][0]), restricted=0.,',
        'funding_inputs = dict(opening=max(0.,old[("NFC","DEP")][0]), restricted=DIAG_RESTRICT(max(0.,old[("NFC","DEP")][0]),floor_open),')
staged = stage / "StagedNFC.py"
text = staged.read_text()
old_ = "return fund_chain(opening=opening, restricted=0., floor=floor,"
new_ = ("import os\n    restricted_ = max(0., opening - floor) if os.getenv(\"SPE_DIAG_LIQUIDITY\") else 0.\n"
        "    return fund_chain(opening=opening, restricted=restricted_, floor=floor,")
if text.count(old_) != 1:
    raise ValueError(("unexpected StagedNFC", text.count(old_)))
text = text.replace(old_, new_)
compile(text, str(staged), "exec")
staged.write_text(text)

# ---- diagnostic: investment from expected orders only
replace('        gross = max(0.0, (dep + bp["phi_e"] * (capital_target - K)) * share)',
        '''        if os.getenv("SPE_DIAG_INVEST") and signal is not None:
            realized_, orders_, prior_capacity_ = signal[0], signal[1], signal[2]
            capital_target = v * (yexp + min(max(0.0, orders_ - realized_), 0.3 * prior_capacity_)) / bp["u_star"]
            trace["research_target_capital"] = capital_target
        gross = max(0.0, (dep + bp["phi_e"] * (capital_target - K)) * share)''')
replace("    ns=dict(vars(behavior_run),STRUCT_ORDERS=",
        '''    DIAG_EXPORT=bool(os.getenv("SPE_DIAG_EXPORT_SCALE"))
    ns=dict(vars(behavior_run),DIAG_EXPORT=DIAG_EXPORT,DIAG_BANK=0.0 if os.getenv("SPE_DIAG_CREDIT")=="OFF" else 1.0,DIAG_RESTRICT=(lambda o,f: max(0.,o-f)) if os.getenv("SPE_DIAG_LIQUIDITY") else (lambda o,f: 0.),STRUCT_ORDERS=''')

# ---- record
replace('                row.update(research_realized_volume=real_volume, research_desired_volume=desired_volume)\n',
        '''                row.update(research_realized_volume=real_volume, research_desired_volume=desired_volume)
            if grow_sigma:
                row.update(GROW_relative_price=grow_rel, GROW_import_share=trial.m_ratio)
''')
compile(source, str(path), "exec")
path.write_text(source)
print("patched", path)
