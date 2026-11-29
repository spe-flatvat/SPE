"""Reproduce the F fiscal accounts using fixed SPE Git objects."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from Policy import UNASSIGNED, apply

H = "handoff/chatgpt-"
REQUEST = "14e1ff956e30469936487917e106b574cb296447"
SQ = "f6861604ce1107a42247b6407b877f704798c744"
DYN = "586cceb2a86c66265237a3616b92dc78f506c786"
FIX = "7dd893eeed781af2bb323c424b456fdd907a667f"
SQ_DIR = H+"sq-fiscal-completion-20261126/"
DYN_DIR = H+"common-risk-dynamic-20261125/"
A_DIR = H+"sq-baseline-contract-three-scenario-recalculation-20261123/F/"
KEY = (2026, 2030, 2035, 2040, 2043, 2045, 2055)
METRICS = ("income_tax", "corporate_tax", "consumption_tax", "other_tax", "social_contributions",
           "other_revenue", "cash_benefits", "medical", "education", "other_consumption",
           "capital_formation", "other_primary_expense", "transfer_in", "transfer_out",
           "primary_revenue", "primary_expenditure", "pb", "balance", "net_interest",
           "conditional_net_issuance", "conditional_debt", "conditional_assets",
           "conditional_uncovered_accrual_need", "pb_pct_gdp", "balance_pct_gdp")
COMPARISON = ("pb", "balance", "net_interest", "conditional_debt", "conditional_net_issuance",
              "conditional_uncovered_accrual_need")


def raw(root, pin, path):
    return subprocess.check_output(["git", "-C", str(root), "show", pin+":"+path])


def lines(path):
    with path.open(newline="") as stream:
        yield from csv.DictReader(stream)


def number(value):
    return float(value) if value not in ("", "N/A", None) else None


def key(row):
    return row["condition"], int(row["year"]), row["scope"]


def close(left, right, tol=2e-8):
    if abs(left-right)>tol:
        raise ValueError((left, right, tol))


def source_hook(source, old, new):
    if source.count(old)!=1:
        raise ValueError("Fixed SQ source hook mismatch: "+old)
    return source.replace(old, new)


def run(root, out, work):
    work.mkdir()
    out.mkdir(parents=True, exist_ok=True)
    receipts = {}
    counts = Counter()

    def load(pin, path):
        data = raw(root, pin, path)
        receipts[pin,path] = dict(commit=pin, path=path, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
        return data

    def read(pin, path):
        return list(csv.DictReader(load(pin,path).decode("utf-8-sig").splitlines()))

    for pin, directory in ((SQ,SQ_DIR),(DYN,DYN_DIR)):
        for item in json.loads(load(pin,directory+"Custody.json"))["files"]:
            path = item["path"]
            load(pin,path)
            if any(receipts[pin,path][name]!=item[name] for name in ("bytes","sha256")):
                raise ValueError(path)
            counts["fixed_custody_byte_identity"] += 1
    for path in ("policies/FreedomPolicies.md","policies/FreedomPolicies_Annex.md",
                 "specifications/SimulationSpecification_v6_Annex.md",
                 H+"f-common-fiscal-request-20261129/SPE_Work_F_Common_Fiscal_Integration_Request_20261129.md"):
        load(REQUEST,path)

    macro = {(r["case"],r["condition"],int(r["year"])):r for r in read(DYN,DYN_DIR+"Annual.csv")
             if r["case"] in ("F","F_HH")}
    incidence = {(r["condition"],int(r["year"])):r for r in read(DYN,DYN_DIR+"F_Household_Sensitivity.csv")}
    recovery = read("ff2e8c3d78d1c64c1d79f8d39dee3a9de786a6d8", H+"risk-specific-recovery-20261124/Annual.csv")
    workers = root/(DYN_DIR+"Run.py")
    for path in (DYN_DIR+"Run.py",DYN_DIR+"Runtime.py"):
        if (root/path).read_bytes()!=load(DYN,path):
            raise ValueError(path)
    a = json.loads(load(FIX,A_DIR+"F_Actual_Annual.json"))
    trace = json.loads(load(FIX,A_DIR+"F_Runtime_Trace.json"))["years"]
    full = {"F":{("A",r["year"]):(r,t) for r,t in zip(a,trace,strict=True)}, "F_HH":{}}
    for mode in ("C","D"):
        folder = work/mode
        folder.mkdir()
        factors = [float(r["risk_multiplier"]) for r in recovery if r["scenario"]=="SQ" and r["mode"]==mode]
        prices = [600/580]
        for year in range(2027,2056):
            prices.append(prices[-1]*(1.07 if year==2027 else 1.02))
        config = folder/"config.json"
        config.write_text(json.dumps(dict(factors=factors,prices=prices)))
        for case, worker in (("F","f"),("F_HH","f_sensitivity")):
            subprocess.run([sys.executable,"-B",str(workers),"--root",str(root),"--outdir",str(folder),
                            "--input",str(config),"--worker",worker],check=True)
            values, traces, hh = json.loads((folder/(worker+".json")).read_bytes())
            for r,t in zip(values,traces["years"],strict=True):
                year = r["year"]
                full[case][mode,year] = r,t
                if case=="F_HH":
                    for field,value in hh[str(year)].items():
                        close(value,float(incidence[mode,year][field]))
                        counts["fixed_household_incidence"] += 1
    original = []
    for case, rows in full.items():
        for (mode,y), (r,t) in rows.items():
            frozen = macro[case,mode,y]
            for field in ("real_gdp_trn","nominal_gdp_trn","population"):
                close(r[field],float(frozen[field]))
                counts["fixed_f_macro"] += 1
            if mode!="A":
                close(t["labor"],float(frozen["effective_labor"]))
            rates = (.10,.08) if y==2026 else (.10,0) if y<2030 else (.08,.08) if y<2035 else (.05,.05)
            if (r["standard_rate"],r["food_rate"])!=rates:
                raise ValueError(("VAT schedule",case,mode,y))
            counts["vat_schedule"] += 1
            hh = incidence.get((mode,y),{}) if case=="F_HH" else {}
            original.append(dict(case=case,condition=mode,year=y,F_tax_diagnostic=r["tax_diagnostic_trn"],
                                 F_vat_model=r["modeled_VAT_trn"],F_vat_budget_reference=r["budget_scaled_reference_VAT_trn"],
                                 F_vat_current_sq_same_scale=r["SQ_modeled_VAT_trn"],F_standard_rate=rates[0],F_food_rate=rates[1],
                                 F_education_gap=r["education_unassigned_cash_finance_trn"],
                                 F_medical_gap=r["medical_unassigned_after_sources_trn"],
                                 F_ABC_government_gap=r["government_unassigned_funding_trn"]+float(hh.get("government_gap_delta",0)),
                                 F_ABC_insurer_gap=r["insurer_unassigned_funding_trn"]+float(hh.get("insurer_gap_delta",0)),
                                 F_education_medical_debt=r["bond_end_trn"]+r["medical_policy_debt_stock_trn"],
                                 original_national_pb=None,original_national_debt=None))
    reference = next(r for r in original if (r["case"],r["condition"],r["year"])==("F","C",2055))
    for name,value in zip(("F_tax_diagnostic","F_education_medical_debt","F_education_gap","F_medical_gap",
                           "F_ABC_government_gap","F_ABC_insurer_gap"),(200.121,33.104,2.768,-.120,7.124,.053)):
        close(reference[name],value,.00051)
        counts["F_fixed_2055_C_diagnostics"] += 1

    sq_fixed = {key(r):r for r in read(SQ,SQ_DIR+"Annual.csv")}
    sq_sens = {(r["variant"],*key(r)):r for r in read(SQ,SQ_DIR+"Sensitivity.csv")}
    close(float(sq_fixed["C",2055,"GENERAL_GOVERNMENT"]["pb"]),-21.832,.00051)

    source = load(SQ,SQ_DIR+"Run.py").decode()
    source = source_hook(source,"def book(rt, values, sector, y):",
                         "def book(rt, values, sector, y, variant, mode, src):")
    start = source.index("    entries = rt.build_ledger(")
    end = source.index("    completeness =",start)
    source = source[:start]+"    entries, assembled = fiscal_entries(rt,src,assembled,sector,y,variant,mode)\n"+source[end:]
    source = source_hook(source,'return row["primary_revenue"], row["primary_expense"], gross_capital, audit',
                         'return row["primary_revenue"], row["primary_expense"], gross_capital, audit, assembled')
    source = source_hook(source,"income,expense,gross_cap,audit=book(rt,v,s,y)",
                         "income,expense,gross_cap,audit,booked=book(rt,v,s,y,variant,mode,src)\n"
                         "                    v.update(booked)")
    source = source_hook(source,"len(sensitivity)==1440","len(sensitivity)==(len(VARIANTS)-1)*360")
    source = source_hook(source,'education=None,conditional_asset_acquisition=0',
                         'education=None if v_education_unknown(mode,y,r) else r["education"],conditional_asset_acquisition=0')
    # Leave the fixed SQ N/A breakout intact when reading the SQ comparison.
    table, policy_map, checks = {}, [], {}
    context = {}
    scope_case = ("CONTROL","F","SQ_POLICY","F_HH")

    def fiscal_entries(rt,src,amounts,scope,y,variant,mode):
        case = context["case"]
        selected = full["F_HH" if case=="F_HH" else "F"].get((mode,y))
        p = selected[0] if selected and case!="CONTROL" else None
        h = {k:float(v) for k,v in incidence[mode,y].items() if k!="condition"} if case=="F_HH" and selected else None
        ratio = 1
        if p is not None:
            claims = p["baseline_insurance_and_public_model_trn"]
            delta = p["public_clinical_payment_delta_trn"]+p["insurer_clinical_payment_delta_trn"]
            close(delta+p["patient_payment_delta_trn"],p["clinical_cost_delta_trn"])
            counts["medical_patient_excluded"] += 1
            close(p["government_to_insurer_transfer_trn"],p["insurer_transfer_receipt_trn"])
            close(p["government_insurer_transfer_delta_trn"],p["insurer_transfer_receipt_delta_trn"])
            counts["F_partial_counterparty_matching"] += 2
            ratio = (claims+delta)/claims
        record = []
        entries = apply(rt,amounts,scope,y,p,h,ratio,record)
        if case in ("F","F_HH") and variant=="CENTRAL_ESTIMATE" and selected:
            policy_map.extend(dict(case=case,condition=mode,year=y,**r) for r in record)
        return entries, {e.category:e.amount for e in entries}

    ns = dict(__name__="fixed_sq_rules", fiscal_entries=fiscal_entries,
              v_education_unknown=lambda mode,y,r:context["case"] in ("CONTROL","SQ_POLICY") or
              context["case"]=="F_HH" and mode=="A")
    exec(compile(source,SQ_DIR+"Run.py","exec"),ns)
    base_macro_reader = ns["read_macros"]
    cash_key = "macro_cash_DI_proxy_trn"

    def read_macros(inputs):
        baseline, diag = base_macro_reader(inputs)
        case = context["case"]
        if case=="SQ_POLICY":
            return baseline,diag
        for (mode,y), (r,t) in full["F_HH" if case=="F_HH" else "F"].items():
            current = baseline[mode,y]
            fixed = macro[case if case=="F_HH" else "F",mode,y]
            price = float(fixed["deflator_index"])/100
            pop = r["population"]
            labor = t["labor"]
            baseline[mode,y] = dict(current,n=r["nominal_gdp_trn"],real=r["real_gdp_trn"],
                                    population=pop,prices=price,labor=labor,
                                    **{group:current[group]*pop/current["population"] for group in ("age65","age75","agechild")},
                                    wage=r["nominal_gdp_trn"]/labor,
                                    household_resource=r[cash_key],
                                    consumption=r["household_consumption_real_proxy_trn"]*price,
                                    medical=r["baseline_insurance_and_public_model_trn"],
                                    medical_unallocated=r["medical_unassigned_direct_cash_requirement_trn"])
        return baseline,diag

    ns["read_macros"] = read_macros
    variants = ns["VARIANTS"]
    projected = {}
    for case in scope_case:
        context["case"] = case
        ns["VARIANTS"] = variants if case=="F" else variants[:1]
        target = work/case
        target.mkdir()
        ns["run"](root,target)
        checks[case] = json.loads((target/"Validation.json").read_text())["checks"]
        for name in ("Annual","Consolidation","Stock_Flow_Bridge","Fiscal_Residual","Sensitivity"):
            path = target/(name+".csv")
            projected[case,name] = list(lines(path)) if path.stat().st_size else []
        table[case] = {key(r):r for r in projected[case,"Annual"]}
        dep = json.loads((target/"Dependencies.json").read_text())
        receipts.update({(r["commit"],r["path"]):r for r in dep["inputs"]})

    bridge, annual, sensitivity = [], [], []
    for k,r in table["F"].items():
        sq,control,sq_policy = (sq_fixed[k],table["CONTROL"][k],table["SQ_POLICY"][k])
        mode,y,scope = k
        item = dict(r, economic_path="FIXED_F", policy_state="NON_ADOPTED", condition=mode)
        o = next(v for v in original if (v["case"],v["condition"],v["year"])==("F",mode,y))
        item["F_original_tax_diagnostic"] = o["F_tax_diagnostic"]
        item["F_original_partial_debt"] = o["F_education_medical_debt"]
        for metric in METRICS:
            # Education breakout is unknown in SQ; included in other common spending.
            q,c,p,f = (number(row.get(metric)) for row in (sq,control,sq_policy,r))
            known = all(v is not None for v in (q,c,p,f))
            economic,direct,interaction,total,policy_at_F = (None,)*5
            if known:
                economic,direct = c-q,p-q
                interaction = (f-c)-direct
                total,policy_at_F = f-q,f-c
                close(total,economic+direct+interaction)
                counts["fiscal_bridge_identity"] += 1
            bridge.append(dict(condition=mode,year=y,scope=scope,metric=metric,SQ=q,F_path_only=c,
                               SQ_path_with_fixed_F_flows=p,F=f,economic_path=economic,
                               direct_at_SQ_path=direct,interaction=interaction,
                               direct_at_F_path=policy_at_F,total_delta=total))
            if metric in COMPARISON:
                item[metric+"_SQ"] = q
                item[metric+"_delta_vs_SQ"] = total
        annual.append(item)
        if y==2026:
            for metric in COMPARISON:
                close(float(r[metric]),float(sq[metric]))
                counts["common_2026_fiscal_initial"] += 1
    for r in projected["F","Sensitivity"]:
        ref = sq_sens[r["variant"],*key(r)]
        item = dict(r,case="F",state="NON_ADOPTED")
        for m in COMPARISON:
            item[m+"_SQ"] = ref[m]
            item[m+"_delta_vs_SQ"] = float(r[m])-float(ref[m])
        sensitivity.append(item)
    for k,r in table["F_HH"].items():
        if k[0]=="A":
            continue
        h = incidence[k[:2]]
        item = dict(r,variant="F_HH_FIXED",case="F_HH",state="NON_ADOPTED",
                    booked_employee_pension_delta=h["pension_delta"],
                    unassigned_A_backfill_delta=h["A_delta"],
                    F_HH_median_real_2026_yen=h["median_real_2026_yen"])
        for m in COMPARISON:
            item[m+"_delta_vs_central_estimate"] = float(r[m])-float(table["F"][k][m])
            item[m+"_SQ"] = sq_fixed[k][m]
            item[m+"_delta_vs_SQ"] = float(r[m])-float(sq_fixed[k][m])
        sensitivity.append(item)
    for case,rows in full.items():
        for (mode,y),(r,t) in rows.items():
            for field,reason in UNASSIGNED.items():
                policy_map.append(dict(case=case,condition=mode,year=y,flow=field,source=field,
                                       scope="UNASSIGNED",counterparty="UNASSIGNED",supplied=r.get(field),
                                       operation="NO_BOOKING",rationale=reason,state="PARTIAL_REFERENCE"))
            if case=="F_HH":
                for field in ("A_delta","pension_delta","C_delta","B_delta","B_cost_delta","B_admin_delta"):
                    policy_map.append(dict(case=case,condition=mode,year=y,flow=field,source="fixed F_HH incidence",
                                           scope="PARTIAL_REFERENCE",supplied=incidence[mode,y][field],
                                           operation="REFERENCE",rationale="B public costs booked via government gap; A perimeter open; statutory employee pension delta booked; C reallocates fixed pool",
                                           state="NON_ADOPTED"))
    fiscal_residual = []
    for r in projected["F","Fiscal_Residual"]:
        o = next(x for x in original if (x["case"],x["condition"],x["year"])==("F",r["condition"],int(r["year"])))
        fiscal_residual.append(dict(r,**{k:o[k] for k in ("F_education_gap","F_medical_gap","F_ABC_government_gap","F_ABC_insurer_gap")}
                                      if r["scope"]=="GENERAL_GOVERNMENT" else {}))
    connection = [
        dict(item="ABC government allocation, education and employment",state="CONDITIONAL_CENTRAL",
             constraint="Model attribution to central; subnational program share is unspecified"),
        dict(item="Medical payer claims",state="REPLACEMENT",
             constraint="F insurance/public ratio applied to SQ GFS medical component; original public/insurer perimeter retained in mapping"),
        dict(item="VAT",state="MATCHED_DELTA",
             constraint="F modeled same-scale current-SQ delta only; all-transaction coverage unknown"),
        dict(item="A and social insurance",state="PARTIAL_OUTSIDE_COMMON_LEDGER",
             constraint="GFS insurer perimeter unresolved; matched partial-account legs retained separately"),
        dict(item="Debt, financing and assets",state="CONDITIONAL",
             constraint="Same SQ diagnostic; education and medical partial debt or assets excluded from common stocks"),
        dict(item="Cash and bilateral financial consolidation",state="UNDEFINED",
             constraint="Actual issuance, cash bridge, internal gross interest and holdings unavailable"),
    ]
    datasets = dict(Annual=annual,Key_Years=[r for r in annual if int(r["year"]) in KEY],
                    Fiscal_Bridge=bridge,Policy_Flow_Mapping=policy_map,Original_Reference=original,
                    Control=projected["CONTROL","Annual"],Sensitivity=sensitivity,
                    Consolidation=projected["F","Consolidation"],Stock_Flow_Bridge=projected["F","Stock_Flow_Bridge"],
                    Fiscal_Residual=fiscal_residual,Connection_Status=connection)
    if (len(annual),len(sensitivity),len(original),len(table["CONTROL"]))!=(360,1680,150,360):
        raise ValueError("Unexpected output coverage")
    for name,rows in datasets.items():
        ns["write_csv"](out/(name+".csv"),rows)
    ns["write_json"](out/"Dependencies.json",dict(inputs=list(receipts.values()), fiscal_to_gdp_feedback=False))
    ns["write_json"](out/"Validation.json",dict(status="PASS_DEFINED_CHANNELS",checks=dict(counts),
                  SQ_runtime_checks=checks,fixed_F_case_years=90,fixed_SQ_case_years=90,
                  F_fiscal_case_years=90,control_case_years=90,interaction_reference_case_years=90,
                  common_sensitivity_case_years=360,F_HH_sensitivity_case_years=60,
                  unresolved=["actual financing","insurance program GFS perimeter","partial financial stock overlap",
                              "complete tax and spending sources","cash versus accrual conversion"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path,required=True)
    parser.add_argument("--outdir", type=Path,required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as name:
        temp = Path(name)
        run(args.root.resolve(),args.outdir.resolve(),temp/"first")
        other = temp/"check"
        run(args.root.resolve(),other,temp/"second")
        files = sorted(p.name for p in other.iterdir())
        for filename in files:
            if (other/filename).read_bytes()!=(args.outdir/filename).read_bytes():
                raise ValueError("Reproduction mismatch: "+filename)
        receipt = args.outdir/"Validation.json"
        info = json.loads(receipt.read_text())
        receipt.write_text(json.dumps(dict(info,byte_identical_rerun=files),ensure_ascii=False,indent=2)+"\n")


if __name__=="__main__":
    main()
