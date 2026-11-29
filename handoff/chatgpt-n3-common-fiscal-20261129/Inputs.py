"""Recover policy components from the verified N3 runtime and fixed representative branch."""
import importlib.util
import json
import subprocess
import sys

H = "handoff/chatgpt-"
DYN = "586cceb2a86c66265237a3616b92dc78f506c786"
RED = "08d9bddce5bf310e7caf107f70ddf363c341dfa7"
FIX = "7dd893eeed781af2bb323c424b456fdd907a667f"
DYN_DIR = H+"common-risk-dynamic-20261125/"
RED_DIR = H+"n3-redemption-allocation-20261125/"
FIX_DIR = H+"sq-baseline-contract-three-scenario-recalculation-20261123/N3/"
ATTR = H+"n3-gdp-gap-causal-attribution-20261123/Attribution_Runtime.py"
DRAFT_PIN = "3c77eafc2073fdaba4c129164817d2f57c9421b9"
DRAFT = "handoff/claude-n3-model-draft-20261121/SPE_N3_Medical_On_CommonSQ_Draft_DRAFT_20261121.py"


def module(name,path):
    spec = importlib.util.spec_from_file_location(name,path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def recover(root, work, load, read, ck, near):
    for pin,path in ((DYN,DYN_DIR+"Run.py"),(DYN,DYN_DIR+"Runtime.py"),(RED,RED_DIR+"Allocation.py")):
        ck("worker_fixed_bytes",(root/path).read_bytes()==load(pin,path))
    if subprocess.run(["git","-C",str(root),"cat-file","-e",DRAFT_PIN],capture_output=True).returncode:
        subprocess.run(["git","-C",str(root),"fetch","origin",DRAFT_PIN],check=True)
    draft = work/"draft"/DRAFT
    draft.parent.mkdir(parents=True)
    draft.write_bytes(load(DRAFT_PIN,DRAFT))
    fixed = {(r["condition"],int(r["year"])):r for r in read(DYN,DYN_DIR+"Annual.csv") if r["case"]=="N3"}
    fiscal = {(r["condition"],int(r["year"])):r for r in read(DYN,DYN_DIR+"Fiscal_Residual.csv") if r["case"]=="N3"}
    d = work/"fixed_A"
    d.mkdir()
    runner,settings = module("n3_attribution",root/ATTR).build(root,d,{"case":"BASE_REPLAY"})
    a,f,_ = runner.simulate(settings)
    ck("A_inherited_checks",not runner.checks)
    fixed_a = json.loads(load(FIX,FIX_DIR+"N3_Actual_Annual.json"))
    fixed_f = json.loads(load(FIX,FIX_DIR+"N3_Actual_Fiscal.json"))
    for actual,expected in ((a,fixed_a),(f,fixed_f)):
        for row,ref in zip(actual,expected,strict=True):
            for name,value in ref.items():
                if isinstance(value,(int,float)) and not isinstance(value,bool):
                    near("A_fixed_source_reproduction",row[name],value)
    main = {}
    sensitivity = {}
    inherited = runner.counter
    for v,b,m,l in zip(a,f,runner.midpoints,runner.local_connection,strict=True):
        y = v["year"]
        main["A",y] = (v,b,m,l,runner.base[y],runner.sq[y],None)

    alloc = module("n3_redemption",root/RED_DIR/"Allocation.py")
    red = {(r["condition"],int(r["year"])):r for r in read(RED,RED_DIR+"Annual.csv") if r["scenario"]=="R100_I"}
    allocation = {(r["condition"],int(r["year"])):r for r in read(RED,RED_DIR+"Allocation_Bridge.csv")
                  if r["scenario"]=="R100_I"}
    for mode in ("C","D"):
        folder = work/mode
        folder.mkdir()
        prices = [float(fixed[mode,y]["price_coefficient"]) for y in range(2026,2056)]
        config = folder/"Inputs.json"
        config.write_text(json.dumps(dict(prices=prices,factors=[float(fixed[mode,y]["risk_factor"])
                                                               for y in range(2026,2056)])))
        subprocess.run([sys.executable,"-B",str(root/DYN_DIR/"Run.py"),"--worker","common_n3","--root",str(root),
                        "--outdir",str(folder),"--input",str(config),"--draft",str(work/"draft")],check=True)
        sq,native,a,f,mid,local,n = json.loads((folder/"common_n3.json").read_bytes())
        inherited += n
        for v,b,m,l,t,s in zip(a,f,mid,local,native,sq,strict=True):
            y = v["year"]
            main[mode,y] = (v,b,m,l,t,s,None)
            for field,original in (("PB_trn","CL_PB_trn"),("interest_trn","CL_interest_trn"),
                                   ("debt_end_trn","CL_debt_trn"),("assets_end_trn","CL_cash_assets_trn")):
                near("fixed_CD_partial_fiscal",b[field],float(fiscal[mode,y][original]))
        a,f,mid,local,n,ledger = alloc.run(root,work/(mode+"_I"),root/DYN_DIR/"Runtime.py",
                                           dict(records=sq+native),sq[0]["case"],native[0]["case"],
                                           prices,{y:r for (c,y),r in fiscal.items() if c==mode},1.,"I")
        inherited += n
        for v,b,m,l,t,s in zip(a,f,mid,local,native,sq,strict=True):
            y = v["year"]
            r,al = red[mode,y],allocation[mode,y]
            for field,expected in (("real_GDP_trn","real_gdp_trn"),("nominal_GDP_trn","nominal_gdp_trn"),
                                   ("total_tax_diagnostic_proxy_trn","tax_diagnostic_trn")):
                near("fixed_I_annual",v[field],float(r[expected]))
            for field,expected in (("PB_trn","PB_candidate_trn"),("interest_trn","interest_candidate_trn"),
                                   ("debt_end_trn","debt_end_candidate_trn"),("assets_end_trn","cash_assets_candidate_trn")):
                near("fixed_I_fiscal",b[field],float(r[expected]))
            for name,value in ledger[y].items():
                near("fixed_I_allocation",value,float(al[name]))
            sensitivity[mode,y] = (v,b,m,l,t,s,al)
    return main,sensitivity,fixed,inherited
