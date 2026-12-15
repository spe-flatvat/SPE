"""Validate native replays and assemble paired annual, fiscal and UI artifacts."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import re

from Run import B3_DIR, CONFIG, blob, rows
from Transmission import terms

KEY = ("condition", "path", "risk_case", "policy", "year")
FIELDS = (
    "real_gdp_trn", "nominal_gdp_trn", "implicit_gdp_deflator",
    "consumption_real_trn", "investment_real_trn", "household_resource_nominal_trn",
    "nominal_wage_proxy_man", "desired_real_trn", "supply_potential_real_trn",
    "unmet_demand_real_trn", "tax_revenue_trn", "social_contributions", "gg_pb",
    "central_debt", "central_uncovered_need", "backlog_real_trn",
    "public_reconstruction_nominal_trn", "reconstruction_net_demand_real_trn",
)
GDP = "real_gdp_trn"
YEARS = tuple(map(str, range(2026, 2056)))
POLICIES = ("SQ", "F", "N3")
REQUEST = "a647d1b06fbdbed5b6b119ed6a096f0f6c5db4d1"


def key(row):
    return tuple(row[k] for k in KEY)


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def write(path, records):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def number(row, field):
    value = row.get(field, "")
    return float(value) if value not in ("", "N/A", None) else None


def check(a, b, label, tolerance=1e-7):
    if not math.isclose(a, b, rel_tol=0, abs_tol=tolerance):
        raise ValueError((label, a, b))


def grouped_native(directory):
    data = read(directory/"Annual_BASE.csv")
    expected = {("C", path, risk, policy, year)
                for path, risk in (("NEGATIVE_M05","BACKGROUND"), ("NEGATIVE_M05","COMPOUND"),
                                   ("BASE_1PCT","BACKGROUND"))
                for policy in POLICIES for year in YEARS}
    if len(data) != len(expected) or {key(r) for r in data} != expected:
        raise ValueError("B4 must have nine distinct native series")
    return {key(r):r for r in data}


def get_baseline(repo, selected):
    return {key(r):r for r in rows(repo, CONFIG["b3_commit"], f"{B3_DIR}/Annual_BASE.csv")
            if key(r) in selected}


def cells(directory):
    groups = defaultdict(lambda: [0.,0.])
    source = sorted(directory.glob("Cells_BASE_*.csv"))
    for path in source:
        for r in read(path):
            group = groups[key(r), int(r["quintile"])]
            group[0] += float(r["households"])
            group[1] += float(r["disposable_cash_proxy_trn"])
    if len(groups) != 270*5:
        raise ValueError("B4 household cell series are incomplete")
    return {k: net*1e12/count for k,(count,net) in groups.items()}


def compare(repo, off, on, out):
    control, native = grouped_native(off), grouped_native(on)
    ref = get_baseline(repo, control)
    off_cells, on_cells = cells(off), cells(on)
    schedule = json.loads((on/"B4_Schedule.json").read_text())
    summary, comparison, ledger, unconverged = [], [], [], []
    replay_max = defaultdict(float)
    for k in sorted(native):
        year = k[-1]
        row, prior, fixed = native[k], control[k], ref[k]
        entry = dict(zip(KEY,k))
        converged = row["resolution_converged"] == "True"
        if not converged:
            unconverged.append(dict(entry, iterations=int(row["resolution_iterations"]),
                                    funding_over_nominal_trn=number(row,"funding_over_nominal_trn")))
        assert (prior["resolution_converged"] == "True") == (fixed["converged"] == "True")
        for field in FIELDS:
            a, b = number(prior, field), number(fixed, field)
            if a is not None and b is not None:
                check(a,b,("B3 replay",k,field))
                replay_max[field] = max(replay_max[field],abs(a-b))
            val = number(row,field)
            if year=="2026" and a is not None and val is not None:
                check(val,a,("2026 B4 anchor",k,field))
        for q in range(1,6):
            check(off_cells[k,q],float(fixed[f"q{q}_cash_per_household"]),("B3 quintile",k,q),1e-4)
        desired, cap = (float(row[f]) for f in ("desired_real_trn","supply_potential_real_trn"))
        check(float(row[GDP]), min(desired,cap), ("GDP capacity",k))
        check(float(row["unmet_demand_real_trn"]),max(0.,desired-cap),("unmet",k))
        for field in (GDP,"nominal_gdp_trn","consumption_real_trn","investment_real_trn",
                      "tax_revenue_trn","social_contributions","central_uncovered_need","backlog_real_trn"):
            if float(row[field]) < -1e-8:
                raise ValueError(("negative aggregate",k,field,row[field]))
        detail = schedule["annual"][year]
        cash, orders, services = terms(schedule,year,1.)
        check(sum(detail[x] for x in ("household_real","employer_real","other_imputed_real")),
              detail["contributions_real"],("contribution counterpart",k))
        check(cash,detail["pension_real"]-detail["household_real"],("household cash",k))
        ledger.append(dict(entry, **detail, household_cash_path_real=cash,
                           employer_order_target_real=orders,
                           employer_remaining_cash_change_real=-detail["employer_real"]-orders,
                           care_domestic_service_demand_real=services,
                           care_other_or_displaced_real=detail["care_real"]-services))
        result = dict(entry, b3_converged=fixed["converged"], b4_converged=converged,
                      b4_iterations=int(row["resolution_iterations"]))
        for field in FIELDS:
            a, b = number(prior,field), number(row,field)
            result.update({f"b3_{field}":a, f"b4_{field}":b,
                           f"delta_{field}":b-a if a is not None and b is not None else None})
        for q in range(1,6):
            result.update({f"b3_q{q}_cash_proxy":off_cells[k,q], f"b4_q{q}_cash_proxy":on_cells[k,q],
                           f"b4_q{q}_direct_consumption":None})
        bg = (*k[:2],"BACKGROUND",*k[3:])
        result.update(b3_crisis_delta=float(prior[GDP])-float(control[bg][GDP]),
                      b4_crisis_delta=float(row[GDP])-float(native[bg][GDP]),
                      b4_funding_room=number(row,"resource_room_nominal_trn"),
                      b4_funding_over=number(row,"funding_over_nominal_trn"),
                      employment_direct_effect=None, health_direct_effect=None)
        comparison.append(result)
    for k in sorted({key(r)[:-1] for r in comparison}):
        all_years = [r for r in comparison if key(r)[:-1] == k]
        last = next(r for r in all_years if r["year"]=="2055")
        summary.append(dict(zip(KEY[:-1],k), b3_real_2055=last["b3_"+GDP], b4_real_2055=last["b4_"+GDP],
            delta_real_2055=last["delta_"+GDP], b3_nominal_2055=last["b3_nominal_gdp_trn"],
            b4_nominal_2055=last["b4_nominal_gdp_trn"], b3_crisis_cumulative=sum(r["b3_crisis_delta"] for r in all_years),
            b4_crisis_cumulative=sum(r["b4_crisis_delta"] for r in all_years), converged=last["b4_converged"],
            b4_recovery_year=next((r["year"] for r in all_years if k[2]=="COMPOUND" and r["year"]>="2031"
                                   and r["b4_backlog_real_trn"]<1e-9), None)))
    write(out/"Annual_Comparison.csv",comparison)
    write(out/"Social_Ledger.csv",ledger)
    write(out/"Summary.csv",summary)
    fiscal=read(on/"Fiscal_BASE.csv")
    assert len(fiscal)==4*len(native) and len({(*key(r),r["scope"]) for r in fiscal})==len(fiscal)
    for r in fiscal:
        check(float(r["pb"]),float(r["primary_revenue"])-float(r["primary_expenditure"]),("fiscal PB",key(r)))
        check(float(r["debt_close"]),float(r["debt_open"])+float(r["net_financing"]),("debt",key(r)))
    write(out/"Fiscal_B4.csv",fiscal)
    inherited=rows(repo,CONFIG["b3_commit"],f"{B3_DIR}/Nonconvergence.csv")
    inherited_keys=sorted({key(r)[:-1] for r in inherited if r["model"]=="BASE"})
    (out/"Validation.json").write_text(json.dumps(dict(native_rows=len(native),annual_replay_max_abs=replay_max,
        b3_preserved_nonconverged_series=inherited_keys,
        fiscal_rows=len(fiscal), household_cells=29*len(native), nonconvergence=unconverged,
        native_checks=json.loads((on/"Validation.json").read_text())), indent=2)+"\n")
    return comparison


def sensitivity(off, household, employer, on, out):
    def subset(directory):
        return {key(r):r for r in read(directory/"Annual_BASE.csv")
                if r["path"]=="NEGATIVE_M05" and r["risk_case"]=="BACKGROUND"}
    stages=[subset(d) for d in (off,household,employer,on)]
    assert all(len(x)==90 and x.keys()==stages[0].keys() for x in stages)
    records=[]
    for k in sorted(stages[0]):
        values=[float(x[k][GDP]) for x in stages]
        assert all(x[k]["resolution_converged"]=="True" for x in stages)
        if k[-1]=="2026":
            for v in values[1:]:
                check(v,values[0],("sensitivity anchor",k))
        records.append(dict(zip(KEY,k),b3_off=values[0],household=values[1],
            employer=values[2],b4_on=values[3],household_step=values[1]-values[0],
            employer_step=values[2]-values[1],benefits_step=values[3]-values[2]))
    write(out/"Sensitivity.csv",records)


def ui(repo, records, out):
    source=blob(repo,CONFIG["b3_commit"],f"{B3_DIR}/public/index.html").decode()
    data = {}
    metrics = {"real_gdp_trn":["実質GDP","実質兆円"],"nominal_gdp_trn":["名目GDP","兆円"],
               "delta_real":["B4−B3 実質GDP","実質兆円"],"crisis_delta":["実質GDPの平時差","実質兆円"]}
    for model in ("b3","b4"):
        data[model] = [[*key(r)[:4],int(r["year"]),
                        r[f"{model}_converged"] in (True,"True"),
                        r[f"{model}_real_gdp_trn"],r[f"{model}_nominal_gdp_trn"],
                        r["delta_real_gdp_trn"] if model=="b4" else 0.,r[f"{model}_crisis_delta"]]
                       for r in records]
    html = source.replace("系列B3 暫定比較候補","B3／B4 社会保障接続の試験比較")
    html = re.sub(r'<select id="version-select">.*?</select>',
                  '<select id="version-select"><option value="both">B3とB4を重ねる</option>'
                  '<option value="b3">B3 BASE</option><option value="b4">B4 ON</option></select>',html)
    html = re.sub(r'<option value="(?:A\|NEGATIVE_M05|TAIWAN|NANKAI)">[^<]*</option>',"",html)
    html = re.sub(r'<ul>.*?</ul>',"""<ul>
<li>条件Cの2026〜2055年の事前計算です。+1%経路は平時のみです。</li>
<li>B4は2026年からの実質変化を接続した試験です。雇主負担の投資反応は未較正です。</li>
<li>集計値は同じ政策・モデルの平時を基準にしています。未収束系列は参考値です。</li>
</ul>""",html,flags=re.S)
    html = re.sub(r'<p>年次CSV .*?</p>', '<p><a href="Annual_Comparison.csv">年次比較CSV</a></p>', html)
    html = re.sub(r'<script>window.SPE_ROWS=.*?</script>(?:<script src="[^"]+"></script>){3}',
                  lambda _:f'<script>const SPE_ROWS={json.dumps(data,allow_nan=False,separators=(",",":"))};</script>',html)
    metadata=dict(metrics=metrics,version=REQUEST,policy_source="ed36668086af97f1b7cb43f86f694adab86c3b32",
                  model_source=CONFIG["b3_commit"])
    html = re.sub(r'^const data=.*?;$',lambda _:f"const data={json.dumps(metadata,ensure_ascii=False)};",html,flags=re.M)
    html = html.replace('  const risk=document.getElementById("risk").value;',
                        '''  const riskSelect=document.getElementById("risk");
  riskSelect.options[1].disabled=path==="BASE_1PCT";
  if (riskSelect.options[riskSelect.selectedIndex].disabled) riskSelect.value="BACKGROUND";
  const risk=riskSelect.value;''')
    html = html.replace('  const policies=Array.from(document.querySelectorAll("#policies input:checked"),n=>n.value);',
                        '''  const selected=Array.from(document.querySelectorAll("#policies input:checked"),n=>n.value);
  const versions=model==="both" ? ["b3","b4"] : [model];
  const policies=selected.flatMap(p=>versions.map(v=>p+"-"+v));''')
    html = re.sub(r'^  const series=.*?;$','''  const series=Object.fromEntries(policies.map(id=>{
    const [p,v]=id.split("-");
    labels[id]=labels[p]+" "+v.toUpperCase();
    colors[id]=colors[p]; dashes[id]=v==="b3"?[5,4]:[];
    return [id,SPE_ROWS[v].filter(r=>r[0]===condition&&r[1]===path&&r[2]===risk&&r[3]===p)];
  }));''',html,flags=re.M)
    html = re.sub(r'  document.getElementById\("model-note"\).textContent=\{.*?\}\[model\];',
                  '  document.getElementById("model-note").textContent="B3は破線、B4は実線。";',html,flags=re.S)
    html = html.replace('span.textContent=labels[p];','span.textContent=labels[p];span.className=p.endsWith("-b3")?"b3":"b4";')
    html = html.replace('.legend span:nth-child(2)::before','.legend .b3::before').replace(
        '.legend span:nth-child(3)::before{border-top-style:dotted}','.legend .b4::before{border-top-style:solid}')
    (out/"Comparison.html").write_text(html)


def manifest(directory):
    records=[]
    for p in sorted(directory.iterdir()):
        if p.is_file() and p.name != "Manifest.csv":
            data=p.read_bytes()
            records.append(dict(path=p.name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
    write(directory/"Manifest.csv",records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ("repo","off","on","out"):
        parser.add_argument("--"+opt,required=True,type=Path)
    parser.add_argument("--household",type=Path)
    parser.add_argument("--employer",type=Path)
    a=parser.parse_args()
    if bool(a.household) != bool(a.employer):
        parser.error("provide both staged sensitivity output paths")
    records=compare(a.repo,a.off,a.on,a.out)
    ui(a.repo,records,a.out)
    if a.household:
        sensitivity(a.off,a.household,a.employer,a.on,a.out)
    manifest(a.out)
