"""Validate fixed-key comparisons and render the offline publication candidate."""
import argparse
import csv
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
BASE = "handoff/chatgpt-common-integrated-runner-20261211/Stage_B/Results"
KEY = ("scenario", "condition", "path", "risk_case", "policy", "year")
COMMON = KEY[1:]
TAX = ("income_tax", "corporate_tax", "consumption_tax", "other_tax")
FIELDS = (
    "real_gdp_trn", "nominal_gdp_trn", "tax_revenue_trn", *TAX, "pb", "central_pb",
    "gg_pb", "central_net_issuance", "central_debt", "central_assets", "central_uncovered_need",
    "gg_conditional_debt", "household_resource_nominal_trn", "consumption_real_trn",
    "investment_real_trn", "backlog_real_trn", "repairs_real_trn", "public_reconstruction_nominal_trn",
    "funding_over_nominal_trn", "resource_room_nominal_trn", "implicit_gdp_deflator",
    "vat_added_target_nominal_trn", "unmet_demand_real_trn",
    "resolution_converged", "resolution_iterations",
)
VIEW = {
    "real_gdp_trn": ["実質GDP", "実質兆円"],
    "nominal_gdp_trn": ["名目GDP", "名目兆円"],
    "tax_revenue_trn": ["税収", "名目兆円"],
    "tax_ratio_pct": ["税収／名目GDP", "%"],
    "social_contributions": ["社会保険料（一般政府）", "名目兆円"],
    "gg_pb": ["一般政府の基礎的財政収支", "名目兆円"],
    "central_debt": ["中央の条件付き債務残高", "名目兆円"],
    "central_uncovered_need": ["中央の未充当必要額", "名目兆円"],
    "consumption_real_trn": ["実質消費", "実質兆円"],
    "investment_real_trn": ["実質投資", "実質兆円"],
    "backlog_real_trn": ["復旧残高", "実質兆円"],
    "public_reconstruction_nominal_trn": ["復興公費", "名目兆円"],
    **{f"q{i}_cash_per_household": [f"第{i}五分位の可処分現金代理値", "円／世帯"] for i in range(1,6)},
}


def rows(file):
    with file.open(newline="") as stream:
        return list(csv.DictReader(stream))


def write(file, records):
    if not records:
        raise ValueError(f"Empty output {file}")
    with file.open("w", newline="") as stream:
        w = csv.DictWriter(stream, list(records[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(records)


def numeric(v):
    return None if v in (None,"") else float(v)


def key(row, fields=KEY):
    return tuple(row[k] for k in fields)


def incoming(repo, pin, name):
    blob = subprocess.check_output(["git","-C",str(repo),"cat-file","blob",f"{pin}:{BASE}/{name}"])
    return list(csv.DictReader(blob.decode().splitlines()))


def delta(a,b):
    return a-b if a is not None and b is not None else None


def build(repo, raw, result):
    cfg = json.loads((HERE/"Settings.json").read_text())
    result.mkdir(exist_ok=True)
    main = rows(raw/"Annual_candidate.csv")
    premiums = {key(r):float(r["social_contributions"]) for r in rows(raw/"Social_Contributions.csv")}
    candidates = {"candidate":main, **{m:rows(raw/f"Annual_{m}.csv") for m in cfg["sensitivities"]}}
    old = {key(r):r for mode in candidates for r in incoming(repo,cfg["integrated_commit"],f"Annual_{mode}.csv")}
    assert len(main)==1080 and len({key(r) for r in main})==1080
    annual, differences = [], []
    base_equal = defaultdict(float)
    max_tax_gap = 0.
    totals = defaultdict(list)
    for filename in sorted(raw.glob("Cells_candidate*.csv")):
        for row in rows(filename):
            totals[*key(row, COMMON), row["quintile"]].append((float(row["households"]),float(row["disposable_cash_proxy_trn"])))
    assert sum(map(len,totals.values()))==1080*29
    fixed_totals = defaultdict(list)
    for filename in sorted(raw.glob("Cells_candidate*.csv")):
        for row in incoming(repo,cfg["integrated_commit"],filename.name):
            fixed_totals[*key(row,COMMON),row["quintile"]].append(
                (float(row["households"]),float(row["disposable_cash_proxy_trn"])))
    assert set(fixed_totals)==set(totals)
    def mean_cash(group):
        return math.fsum(cash for _,cash in group)*1e12/math.fsum(n for n,_ in group)
    household_rows = []
    for k, cells in sorted(totals.items()):
        c,p,risk,policy,y,q=k
        estimate=mean_cash(cells)
        previous=mean_cash(fixed_totals[k])
        household_rows.append(dict(zip((*COMMON,"quintile"),k)) | dict(
            cash_yen_per_household=estimate,old_cash_yen_per_household=previous,
            minus_old=estimate-previous,
            minus_SQ=estimate-mean_cash(totals[c,p,risk,"SQ",y,q]),
            minus_N3=estimate-mean_cash(totals[c,p,risk,"N3",y,q])))
    assert len(household_rows)==1080*5
    write(result/"Household_Comparison.csv",household_rows)
    levels = defaultdict(list)
    for mode, records in candidates.items():
        for r in records:
            keys = key(r)
            previous = old[keys]
            values = {field:numeric(r[field]) for field in FIELDS[:-2]}
            stable = ("real_gdp_trn","nominal_gdp_trn","tax_revenue_trn","pb","consumption_real_trn",
                      "investment_real_trn","central_debt","backlog_real_trn")
            if r["policy"] in ("SQ","N3") or r["year"]=="2026":
                for field in stable:
                    err=abs(values[field]-float(previous[field]))
                    base_equal[r["policy"]]=max(err,base_equal[r["policy"]])
                    assert err<1e-8,(keys,field,err)
            tax_sum=math.fsum(values[k] for k in TAX)
            ratio=100*tax_sum/values["nominal_gdp_trn"]
            max_tax_gap=max(max_tax_gap,abs(tax_sum-values["tax_revenue_trn"]))
            qstats={}
            for q in range(1,6):
                t=totals.get((*key(r, COMMON),str(q)),[]) if mode=="candidate" else []
                n=math.fsum(v[0] for v in t)
                qstats[f"q{q}_cash_per_household"]=math.fsum(v[1] for v in t)*1e12/n if n else None
            output = dict(zip(KEY,keys)) | values | dict(
                tax_ratio_pct=ratio, tax_ratio_reconsider=ratio>=100*cfg["reconsider_tax_ratio"],
                social_contributions=premiums[keys], gdp_5pct_formal_trigger=None,
                f_increment_allocation_base=None, f_transition_debt_repayment=None, f_increment_household_return=None,
                n3_tax_increase_review=None,
                resolution_converged=r["resolution_converged"]=="True",
                resolution_iterations=int(r["resolution_iterations"])) | qstats
            annual.append(output)
            levels[mode,*keys[1:4],r["year"]].append(output)
            comparison = dict(zip(KEY,keys))
            comparison |= {field+"_minus_old":delta(output[field], numeric(previous[field])) for field in FIELDS[:-2]}
            comparison["resolution_converged_old"]=previous["resolution_converged"]
            comparison["resolution_converged_new"]=r["resolution_converged"]
            differences.append(comparison)
    vat = rows(raw/"VAT_Trace.csv")
    for r in vat:
        y=int(r["year"])
        expected=(.10,.08) if y==2026 else (.10,.01) if y<2030 else (.08,.08) if y<2033 else (.05,.05)
        assert (float(r["standard_rate"]),float(r["food_rate"]))==expected
        coverage=min(1., max(0.,(y-2032)/3))
        for k in ("medical","education","residential_rent","land_asset"):
            for name in ("coverage","recovery_coverage"):
                assert math.isclose(float(r[f"{k}_{name}"]),coverage,abs_tol=1e-10),(y,k,name)
        assert math.isclose(float(r["small_newly_liable_coverage"]),min(1.,max(0.,(y-2027)/3)),abs_tol=1e-10)
        assert float(r["fund_income_trn"])==0.
    for diff in differences:
        comparator = {r["policy"]:r for r in levels[diff["scenario"],diff["condition"],diff["path"],diff["risk_case"],diff["year"]]}
        for p in ("SQ","N3"):
            for field in ("real_gdp_trn","nominal_gdp_trn","tax_revenue_trn","gg_pb","central_debt","backlog_real_trn",
                          "household_resource_nominal_trn","central_uncovered_need"):
                diff[field+"_minus_"+p]=delta(comparator[diff["policy"]][field],comparator[p][field])
    # Compact, reversible row projection. Missing values remain JSON null.
    view = {"metrics":VIEW,"version":cfg["request_commit"],"policy_source":cfg["policy_commit"],
            "model_source":cfg["integrated_commit"],"rows":[
            [r["condition"],r["path"],r["risk_case"],r["policy"],int(r["year"]),r["resolution_converged"],
             *[r[m] for m in VIEW]] for r in annual if r["scenario"]=="candidate"],
            "columns":[*COMMON[:-1],"year","resolution_converged",*VIEW]}
    data = json.dumps(view,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    template = (HERE/"UI.template.html").read_text()
    assert template.count("__FIXED_DATA__")==1
    public = result/"public"
    public.mkdir(exist_ok=True)
    (public/"index.html").write_text(template.replace("__FIXED_DATA__",data.replace("<","\\u003c")))
    (public/"data.json").write_text(data+"\n")
    write(result/"Annual.csv",annual)
    write(result/"Differences.csv",differences)
    for name in ("VAT_Trace.csv","Dependencies.json"):
        shutil.copyfile(raw/name,result/name)
    validator=json.loads((raw/"Validation.json").read_text())
    validator["candidate_rows"]=len(main)
    (result/"Validation.json").write_text(json.dumps(validator,indent=2)+"\n")
    for mode in candidates:
        shutil.copyfile(raw/f"Summary_{mode}.csv",result/f"Summary_{mode}.csv")
        fiscal = rows(raw/f"Fiscal_{mode}.csv")
        assert len(fiscal)==4*len(candidates[mode])
        for scope in ("CENTRAL","LOCAL","SOCIAL_SECURITY","GENERAL_GOVERNMENT"):
            scope_rows = [r for r in fiscal if r["scope"]==scope]
            assert len(scope_rows)==len(candidates[mode])
            write(result/f"Fiscal_{mode}_{scope}.csv",scope_rows)
    checks = {
        "main_rows":len(main),"total_rows":len(annual),"distribution_cells":sum(map(len,totals.values())),
        "control_max_absolute_error":base_equal,"tax_sum_max_abs_gap":max_tax_gap,
        "tax_ratio_at_or_above_30_years":sum(x["tax_ratio_reconsider"] for x in annual if x["scenario"]=="candidate"),
        "vat_trace_rows":len(vat),"compared_metrics": list(FIELDS[:-2]),"rounding":"none in CSV",
    }
    monitors = []
    for r in annual:
        if r["scenario"]!="candidate" or r["policy"]!="N3":
            continue
        y=int(r["year"])
        if y in (2030,2032,2034,2035,2038,2040):
            monitors.append({k:r[k] for k in KEY} | {
                "policy_review": "MIDTERM" if y==2035 else "BEFORE_SCHEDULED_VAT_CHANGE",
                "planned_rate": {2030:.10,2032:.12,2034:.15,2038:.18,2040:.20}.get(y),
                "formal_decision": None,
                "status": "RULE_THRESHOLDS_AND_ASSESSMENT_WINDOW_UNDEFINED",
            })
    assert len(monitors)==72
    write(result/"N3_Review_Monitor.csv",monitors)
    (result/"Policy_Checks.json").write_text(json.dumps(checks,indent=2)+"\n")
    print(json.dumps(checks,ensure_ascii=False))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("repo","raw","result"):
        p.add_argument("--"+name,required=True,type=Path)
    a=p.parse_args()
    build(a.repo,a.raw,a.result)
