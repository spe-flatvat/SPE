"""Run fixed-input accounting overlays for C4.2, C4.3 and capital recovery."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
from html import escape
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from Fiscal_Overlay import VARIANTS, load_unit_rows, simulate

C43 = "ceb73d8ae8e2fc5bf5adb77492e9c1d0df74c714"
C42 = "cd7590c2c0de40004ffb61b87a5cb225a7f29020"
AUDIT = "baff8cfa1d2863fd3c87a90c5c242acf0e929a19"
CAPITAL = "5fa8272deacc7adc14b9229e66a8e55cc3ec73d5"
H43 = "handoff/chatgpt-c4-3-household-correction-20261209/"
H42 = "handoff/chatgpt-c4-2-household-distribution-20261208/"
HA = "handoff/claude-fiscal-stock-flow-audit-20261209/"
HC = "handoff/chatgpt-capital-recovery-addon-20261207/"
REP = {("C","NEGATIVE_M05"),("C","BASE_1PCT"),("A","NEGATIVE_M05")}
MAIN = ("A_DEFICIT_ONLY","B_REDEEM_ALL","C_ASSETS_ALL","D_SPLIT_50")
FIXED = ("A_FIXED_INTEREST","B_FIXED_INTEREST","C_FIXED_INTEREST","D_FIXED_INTEREST")
KEY_YEARS = {2026,2035,2045,2055}
YEARS = list(range(2026,2056))
EPS = 2e-7
STOCKS = ("debt_close","assets_close","net_debt")
FLOWS = ("net_issuance","net_redemption","asset_acquisition","asset_drawdown",
         "uncovered_deficit","undisposed_surplus","net_financing","interest_overlay_delta")


def csv_bytes(data):
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))


def dump(path, rows):
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fields,lineterminator="\n")
        writer.writeheader()
        writer.writerows({k:round(v,9) if isinstance(v,float) else v for k,v in r.items()} for r in rows)


def save(path, data):
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Inputs:
    def __init__(self, repo):
        self.repo=repo
        self.receipts={}
        self.audit_manifest={}
        self.c43_receipt={}
        self.capital_hashes={}

    def blob(self,pin,path):
        data=subprocess.check_output(["git","-C",str(self.repo),"show",pin+":"+path])
        self.receipts[(pin,path)]=dict(commit=pin,path=path,bytes=len(data),sha256=digest(data))
        expect=self.audit_manifest.get(path) if pin==AUDIT else self.c43_receipt.get(path) if pin==C43 else None
        if expect:
            assert len(data)==int(expect["bytes"]) and digest(data)==expect["sha256"],path
        if pin==CAPITAL and path in self.capital_hashes:
            assert digest(data)==self.capital_hashes[path],path
        return data


def reference_replay(src,out):
    src.audit_manifest={HA+r["path"]:r for r in csv_bytes(src.blob(AUDIT,HA+"Manifest.csv"))}
    for name in ("Report.md","Work_Implementation_Handoff.md"):
        src.blob(AUDIT,HA+name)
    src.capital_hashes={HC+name:sha for sha,name in
                        (row.split() for row in src.blob(CAPITAL,HC+"SHA256SUMS.txt").decode().splitlines() if row.strip())}
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        for name in ("Fiscal_Overlay.py","Run_Overlay.py","Verify_Fiscal.py"):
            content=src.blob(AUDIT,HA+"Code/"+name)
            if name=="Fiscal_Overlay.py":
                assert content==Path(__file__).with_name(name).read_bytes()
            (work/name).write_bytes(content)
        for name in ("Fiscal_Inputs_GFS.csv","Fiscal_Scope_Bridge.csv","Stock_Flow_Bridge.csv",
                     "N3_Internal_vs_Common_Account.csv"):
            (work/name).write_bytes(src.blob(AUDIT,HA+"Results/"+name))
        for risk in ("BACKGROUND","COMPOUND"):
            for c in "AC":
                name=f"Capital_Annual_{risk}_{c}.csv"
                assert HC+name in src.capital_hashes
                (work/name).write_bytes(src.blob(CAPITAL,HC+name))
        path=work/"Annual_Fiscal_Sensitivity.csv"
        for script,args in (("Run_Overlay.py",[work,work]),
                            ("Verify_Fiscal.py",[work,work,out/"Claude_Replay_Verification.json"])):
            subprocess.run([sys.executable,"-B",str(work/script),*map(str,args)],check=True)
        computed=path.read_bytes()
        expected=src.blob(AUDIT,HA+"Results/Annual_Fiscal_Sensitivity.csv")
        assert computed==expected,"Claude replay changed"
        validation=json.loads((out/"Claude_Replay_Verification.json").read_bytes())
        assert validation["all_ok"],"Claude replay verification"
        annual=csv_bytes(computed)
        seen=defaultdict(set)
        for row in annual:
            if row["series"]=="MAIN" and row["scope"]=="CENTRAL" and row["variant"] in MAIN[:1]+FIXED[:1]:
                seen[row["variant"]].add(tuple(row[k] for k in ("mode","condition","path","policy","year")))
        assert set(map(len,seen.values()))=={810} and len(seen)==2
        return dict(byte_equal=True,sha256=digest(computed),bytes=len(computed),rows=len(annual),
                    control_rows_by_variant={k:len(v) for k,v in seen.items()})


def read_gfs(src):
    custody=json.loads(src.blob(C43,H43+"Custody.json"))
    assert custody["status"]=="CUSTODY PASS"
    src.c43_receipt={r["path"]:r for r in custody["files"]}
    groups=defaultdict(lambda:defaultdict(list))
    for label,suffix in (("C42_FIXED","_FIXED"),("C43_COMBINED","")):
        for condition in "AC":
            for r in csv_bytes(src.blob(C43,H43+f"GFS{suffix}_{condition}.csv")):
                assert r["condition"]==condition
                groups[label,condition,r["path"],r["policy"]][r["scope"]].append(r)
    for label in ("C42_FIXED","C43_COMBINED"):
        assert sum(len(v["CENTRAL"]) for k,v in groups.items() if k[0]==label)==720
    return groups


def analyze(unit):
    series,condition,path,policy,scopes=unit
    counters=Counter()
    c=scopes["CENTRAL"] if "CENTRAL" in scopes else scopes["CENTRAL_REFERENCE"]
    rates=load_unit_rows({"CENTRAL":c})["CENTRAL"]
    r,y,cap=(rates[k] for k in ("r","y","cap"))
    assert abs(cap-29.584)<EPS
    variants=VARIANTS|{"D_FIXED_INTEREST":dict(VARIANTS["D_SPLIT_50"],dyn=False)}
    variants|={f"{name}_P{p}":dict(VARIANTS[name],shift=p/100) for p in (1,2) for name in MAIN}
    rows=[]
    for scope, inputs in scopes.items():
        if scope=="CENTRAL_REFERENCE":
            continue
        data=load_unit_rows({scope:inputs})[scope]
        assert data["years"]==YEARS
        inp=sorted(inputs,key=lambda row:int(row["year"]))
        if scope=="CENTRAL":
            names=MAIN+FIXED+tuple(f"{name}_P{p}" for p in (1,2) for name in MAIN)
        else:
            names=MAIN
        d0,a0=data["dopen"][0],data["aopen"][0]
        for name in names:
            v=variants[name]
            sim=simulate(YEARS,data["b"],data["dopen"],data["aopen"],data["dclose"],d0,a0,r,y,cap,v)
            cum=Counter()
            for i,(res,f) in enumerate(zip(sim,inp,strict=True)):
                def near(a,b,label):
                    if abs(a-b)>EPS:
                        raise ValueError((series,condition,path,policy,scope,name,res["year"],label,a,b))
                    counters[label]+=1

                b=res["balance"]
                d,a=res["debt_open"],res["assets_open"]
                ip=(r+v["shift"])*d-r*data["dopen"][i] if v["dyn"] else 0.
                ir=y*a-y*data["aopen"][i] if v["dyn"] else 0.
                near(b,data["b"][i]-ip+ir,"start_stock_interest_bridge")
                near(res["debt_close"],d+res["net_issuance"]-res["net_redemption"],"debt_identity")
                near(res["assets_close"],a+res["asset_acquisition"]-res["asset_drawdown"],"assets_identity")
                near(res["net_debt"],res["debt_close"]-res["assets_close"],"net_debt_identity")
                near(res["unallocated_cash"],b+res["net_financing"]+res["asset_drawdown"]-
                     res["asset_acquisition"],"cash_flow_identity")
                near(d,d0 if i==0 else sim[i-1]["debt_close"],"debt_carry")
                near(a,a0 if i==0 else sim[i-1]["assets_close"],"asset_carry")
                assert res["debt_close"]>=-EPS and res["assets_close"]>=a0-EPS
                assert res["net_issuance"]<=cap+EPS and res["asset_drawdown"]<=max(0,a-a0)+EPS
                assert min(res["net_redemption"],res["net_issuance"])<=EPS
                assert min(res["asset_acquisition"],res["asset_drawdown"])<=EPS
                assert (b>=0 and res["net_issuance"]<=EPS and res["asset_drawdown"]<=EPS or
                        b<0 and res["asset_acquisition"]<=EPS and res["net_redemption"]<=EPS)
                if not v["dyn"]:
                    near(b,data["b"][i],"fixed_interest_balance")
                if scope=="CENTRAL" and name in ("A_DEFICIT_ONLY","A_FIXED_INTEREST"):
                    near(res["debt_close"],float(f["conditional_debt"]),"central_OFF_fixed_debt")
                    near(res["assets_close"],float(f["conditional_assets"]),"central_OFF_fixed_assets")
                    near(res["net_issuance"],float(f["conditional_net_issuance"]),"central_OFF_fixed_issuance")
                if b>0 and v["s"] is not None:
                    near(res["net_redemption"],min(v["s"]*b,d),"surplus_split")
                    near(res["asset_acquisition"]+res["net_redemption"],b,"surplus_full_disposition")
                if b<0 and v["order"]=="ASSETS_FIRST":
                    near(res["asset_drawdown"],min(-b,max(0,a-a0)),"assets_first_draw")
                counters["caps_floors_direction"]+=1
                res["uncovered_deficit"]=max(0,-res["unallocated_cash"])
                res["undisposed_surplus"]=max(0,res["unallocated_cash"])
                cum.update({key:res[key] for key in FLOWS})
                gdp=float(f["nominal_gdp"])
                pb=float(f["pb"])
                if scope=="CENTRAL":
                    fixed_ip=float(f["conditional_interest_paid"])
                    fixed_ir=float(f["conditional_interest_received"])
                    near(data["b"][i],pb-fixed_ip+fixed_ir,"central_fixed_balance_link")
                    near(b,pb-(fixed_ip+ip)+(fixed_ir+ir),"central_overlay_balance_link")
                else:
                    fixed_ip=fixed_ir=None
                rows.append(dict(series=series,condition=condition,path=path,policy=policy,scope=scope,
                                 variant=name,interest_basis="OPENING_STOCK_DELTA" if v["dyn"] else "FIXED",
                                 shift_pp=100*v["shift"],rate_base=r,asset_yield=y,issuance_cap=cap,
                                 nominal_gdp=gdp,pb=pb,fixed_balance=data["b"][i],**res,
                                 interest_paid=None if fixed_ip is None else fixed_ip+ip,
                                 interest_received=None if fixed_ir is None else fixed_ir+ir,
                                 borrowing_interest_delta=ip,asset_interest_delta=ir,net_interest=pb-b,
                                 debt_pct_gdp=100*res["debt_close"]/gdp,
                                 net_debt_pct_gdp=100*res["net_debt"]/gdp,
                                 cumulative_uncovered_deficit=cum["uncovered_deficit"]))
    return rows,counters


def capital_units(src,gfs):
    for risk in ("BACKGROUND","COMPOUND"):
        for condition in "AC":
            groups=defaultdict(list)
            for r in csv_bytes(src.blob(CAPITAL,HC+f"Capital_Annual_{risk}_{condition}.csv")):
                if (condition,r["path"]) in REP:
                    groups[r["path"],r["policy"]].append(r)
            for (path,policy),capital in sorted(groups.items()):
                original=gfs["C42_FIXED",condition,path,policy]
                gg=sorted(original["GENERAL_GOVERNMENT"],key=lambda x:int(x["year"]))
                old=float(gg[0]["conditional_opening_debt"])
                assets=gg[0]["conditional_opening_assets"]
                adapter=[]
                for s in sorted(capital,key=lambda x:int(x["year"])):
                    adapter.append(dict(year=s["year"],nominal_gdp=s["nominal_gdp_trn"],pb=s["pb"],
                                        conditional_opening_debt=old,conditional_opening_assets=assets,
                                        conditional_debt=s["conditional_debt"],conditional_net_issuance="",
                                        conditional_balance=s["conditional_balance"],
                                        conditional_new_issuance_cap=original["CENTRAL"][0]["conditional_new_issuance_cap"]))
                    old=float(s["conditional_debt"])
                yield ("CAPITAL_"+risk,condition,path,policy,
                       {"GENERAL_GOVERNMENT":adapter,"CENTRAL_REFERENCE":original["CENTRAL"]})


def run(repo,out,parallel):
    start=time.monotonic()
    src=Inputs(repo)
    out.mkdir(parents=True,exist_ok=False)
    log=out/"Execution.log"
    def event(stage,**extra):
        row=dict(stage=stage,elapsed_sec=round(time.monotonic()-start,3),**extra)
        with log.open("a",encoding="utf-8") as f:
            f.write(json.dumps(row)+"\n")
        print(row,flush=True)
    event("start",parallel=parallel)
    replay=reference_replay(src,out)
    event("Claude_reference_replay",rows=replay["rows"])
    gfs=read_gfs(src)
    for condition in "AC":
        fixed={(r["path"],r["policy"],r["year"]):r for r in
               csv_bytes(src.blob(C42,H42+f"Annual_COMMON_CELL_{condition}.csv"))}
        corrected={(r["path"],r["policy"],r["year"]):r for r in
                   csv_bytes(src.blob(C43,H43+f"Annual_AC01_AC07_{condition}.csv"))}
        for series,index in (("C42_FIXED",fixed),("C43_COMBINED",corrected)):
            for (label,c,p,policy), scopes in gfs.items():
                if (label,c)!=(series,condition):
                    continue
                for row in scopes["GENERAL_GOVERNMENT"]:
                    published=index[p,policy,row["year"]]
                    for field in ("pb","conditional_balance","conditional_debt"):
                        assert abs(float(row[field])-float(published[field]))<EPS
                    assert abs(float(row["nominal_gdp"])-float(published["nominal_gdp_trn"]))<EPS
    units=[(*k,v) for k,v in gfs.items()]+list(capital_units(src,gfs))
    counts=Counter()
    annual=[]
    with ThreadPoolExecutor(max_workers=parallel) as pool:
        for i,(rows,stats) in enumerate(pool.map(analyze,units),1):
            annual.extend(rows)
            counts.update(stats)
            if i%16==0 or i==len(units):
                event("overlay_progress",completed=i,total=len(units))
    groups=defaultdict(list)
    for r in annual:
        groups[tuple(r[k] for k in ("series","condition","path","policy","scope","variant"))].append(r)
    assert len(annual)==len(groups)*30
    buckets=defaultdict(list)
    key_years=[]
    cumulative=[]
    for k,rows in sorted(groups.items()):
        series,cond,path,policy,scope,variant=k
        assert [r["year"] for r in rows]==YEARS
        bucket=(series,cond,path)
        buckets[bucket].extend(rows)
        if variant in MAIN:
            key_years.extend(r for r in rows if r["year"] in KEY_YEARS)
        cumulative.append(dict(zip(("series","condition","path","policy","scope","variant"),k),
                               **{f"cumulative_{f}":sum(r[f] for r in rows) for f in FLOWS},
                               **{f"ending_{f}":rows[-1][f] for f in STOCKS}))
    for (series,cond,path),rows in buckets.items():
        for i in range(0,len(rows),900):
            dump(out/f"Annual_{series}_{cond}_{path}_{i//900+1}.csv",rows[i:i+900])
    dump(out/"Cumulative.csv",cumulative)
    fields=("series","condition","path","policy","scope","variant","year","nominal_gdp","pb",
            "fixed_balance","balance","debt_close","assets_close","net_debt","debt_pct_gdp",
            "net_debt_pct_gdp","interest_paid","interest_received","net_interest","uncovered_deficit",
            "undisposed_surplus","cumulative_uncovered_deficit")
    dump(out/"Key_Years.csv",[{k:r[k] for k in fields} for r in key_years])
    comparison=[]
    for k,rows in sorted(groups.items()):
        series,*rest=k
        if series!="C43_COMBINED" or rest[-1] not in MAIN:
            continue
        baseline=groups[("C42_FIXED",*rest)]
        for a,b in zip(rows,baseline,strict=True):
            if a["year"] not in KEY_YEARS:
                continue
            comparison.append(dict(zip(("condition","path","policy","scope","variant"),rest),
                                   year=a["year"],**{f"delta_{f}":a[f]-b[f] for f in
                                   ("nominal_gdp","pb","balance",*STOCKS,"cumulative_uncovered_deficit")}))
    dump(out/"C43_minus_C42_Key_Years.csv",comparison)
    internal=[]
    pb_by_key={(k[0],k[1],k[2],r["year"]):float(r["pb"]) for k,g in gfs.items()
               if k[3]=="N3" for r in g["GENERAL_GOVERNMENT"]}
    for row in csv_bytes(src.blob(C43,H43+"N3_Internal_Reference.csv")):
        series="C43_COMBINED" if row["mode"]=="AC01_AC07" else "C42_FIXED"
        gfs_pb=pb_by_key[series,row["condition"],row["path"],row["year"]]
        d,b,s,draw,repaid=(float(row[k]) for k in ("debt_end_trn","debt_begin_trn","SFA_trn",
                                               "new_cash_borrowing_trn","cash_debt_redemption_trn"))
        assert abs(d-(b+s+draw-repaid))<EPS
        a,a0,aadd,adraw=(float(row[k]) for k in ("assets_end_trn","assets_begin_trn","asset_addition_trn","asset_draw_trn"))
        assert abs(a-(a0+aadd-adraw))<EPS
        internal.append(dict(**row,gfs_pb=gfs_pb,pb_gap_internal_minus_gfs=float(row["PB_trn"])-gfs_pb,
                             additive_status="REFERENCE_ONLY_NEVER_FINANCES_OVERLAY"))
        counts["N3_internal_stock_identities"]+=2
    dump(out/"N3_Internal_Separate.csv",internal)
    gap=sum(r["pb_gap_internal_minus_gfs"] for r in internal if
            (r["mode"],r["condition"],r["path"])==("REPORT_ONLY","C","NEGATIVE_M05"))
    html=["<!doctype html><meta charset=utf-8><title>SPE fiscal overlay</title>",
          "<h1>2055 fiscal overlay comparison</h1>",
          "<p>Conditional central-government trajectories · nominal trillion yen</p>",
          "<table><tr><th>Input<th>Condition<th>Path<th>Policy<th>Variant<th>Debt<th>Assets<th>Net debt<th>Cumulative uncovered"]
    for r in key_years:
        if r["scope"]=="CENTRAL" and r["year"]==2055:
            html.append("<tr>"+"".join("<td>"+escape(str(r[k])) for k in
                       ("series","condition","path","policy","variant"))+
                       "".join(f"<td>{r[k]:.3f}" for k in (*STOCKS,"cumulative_uncovered_deficit")))
    (out/"Comparison.html").write_text("\n".join(html+["</table>"]),encoding="utf-8")
    save(out/"Settings.json",dict(default="OFF",stage1=C43,central=list(MAIN+FIXED),rate_shifts_pp=[1,2],
                                   asset_floor="opening FY2026 assets",GG="EXPERIMENTAL_POOL",
                                   capital="fixed separate BACKGROUND/COMPOUND",issuance_cap_trn=29.584))
    save(out/"Dependencies.json",dict(inputs=list(src.receipts.values())))
    save(out/"Validation.json",dict(status="PASS_CONDITIONAL_ACCOUNTING",annual_overlay_rows=len(annual),
                                   unique_units=len(groups),counts=dict(sorted(counts.items())),
                                   C42_GFS_case_years=720,C43_GFS_case_years=720,capital_case_years=540,
                                   Claude_replay=replay,N3_fixed_c_negative_pb_gap=gap,
                                   unconnected=["gross issuance and maturity ladder","observed SFA",
                                                "actual funding","general government gross interest"]))
    event("finished",exit_code=0,rows=len(annual),N3_fixed_c_negative_pb_gap=gap)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--repo",required=True,type=Path)
    cli.add_argument("--output",required=True,type=Path)
    cli.add_argument("--parallel",type=int,choices=(1,2),default=2)
    args=cli.parse_args()
    run(args.repo.resolve(),args.output.resolve(),args.parallel)
