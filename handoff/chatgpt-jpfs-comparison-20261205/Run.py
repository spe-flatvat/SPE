"""Limited independent jpfs / SPE SQ comparison, without repository source edits."""
import argparse
import csv
import html
import importlib.metadata as md
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from japan_fiscal_simulator import DSGEModel, ImpulseResponseSimulator, JapanCalibration

TREE = "6ffd83bb2ce4944ea59690b63e93aca1f6826c40"
SENS = "5092714fa0fea288e346934c0231e78f3304156a"
DRAFT = "3c77eafc2073fdaba4c129164817d2f57c9421b9"
DRAFT_PATH = "handoff/claude-n3-model-draft-20261121/SPE_N3_Medical_On_CommonSQ_Draft_DRAFT_20261121.py"
M20 = "235d6e78e4c57d5335a26d8abe0da9429b3462a8"
JPFS_VERSION = "0.6.0"


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def blob(repo, commit, path):
    return git(repo, "cat-file", "blob", commit + ":" + path)


def one_year_pulse(simulator, instrument, name, value, quarters):
    # Superposition in the published linear IRF. Solve the innovation sequence
    # required for exactly four quarters of treatment, then a zero instrument.
    irf = simulator.simulate(name, shock_size=0.01, periods=quarters).responses
    response = {k: np.zeros(quarters) for k in irf}
    innovations = []
    for t in range(quarters):
        target = value if t < 4 else 0.0
        weight = (target - response[instrument][t]) / irf[instrument][0]
        innovations.append(weight * .01)
        for k, result in response.items():
            result[t:] += weight * irf[k][:quarters-t]
    expected = np.zeros(quarters)
    expected[:4] = value
    np.testing.assert_allclose(response[instrument], expected, atol=1e-12)
    return response, innovations


def jpfs_results(config):
    model = DSGEModel(JapanCalibration.create().parameters)
    sim = ImpulseResponseSimulator(model)
    ss = model.steady_state
    share = ss.government_spending / ss.output
    q = config["years"] * 4
    rows, quarterly = [], []
    for case, (vat, gdp_share) in config["cases"].items():
        if gdp_share:
            x, innovations = one_year_pulse(sim, "g", "e_g", gdp_share/share, q)
        else:
            x, innovations = one_year_pulse(sim, "tau_c", "e_tau", vat, q)
        if not all(np.isfinite(v).all() for v in x.values()):
            raise ValueError(f"Non-finite jpfs output: {case}")
        level = np.cumsum(x["pi"])
        for j in range(q):
            quarterly.append(dict(case=case,quarter=j+1,innovation=innovations[j],**{k:float(v[j]) for k,v in x.items()}))
        for i in range(config["years"]):
            a, b = 4*i, 4*i+4
            mean = lambda k: float(np.mean(x[k][a:b]))
            # Both monetary flows are scaled in steady-state GDP units.
            cumulative_g = share * x["g"][:b].sum()
            rows.append(dict(model="jpfs",case=case,year=config["first_year"]+i,horizon=i+1,
               vat_rate_pp=100*mean("tau_c"),government_pct_anchor_gdp=100*share*mean("g"),
               real_gdp_delta_pct=100*mean("y"),consumption_delta_pct=100*mean("c"),
               investment_delta_pct=100*mean("i"),
               price_level_proxy_delta_pct=100*float(np.mean(level[a:b])),
               price_measure="quarterly inflation deviations cumulated, annual mean",
               inflation_delta_pp=100*float(x["pi"][a:b].sum()), nominal_rate_delta_pp=400*mean("R"),
               cumulative_spending_multiplier=float(x["y"][:b].sum()/cumulative_g) if abs(cumulative_g)>1e-12 else None,
               tax_delta_trn=None,partial_balance_delta_trn=None))
    return rows, quarterly, model


def spe_capture(support, checkout, draft, stage, vat, government, year):
    sys.path.insert(0, str(support))
    import Runtime_Sens as runtime
    import Sens_Run as spec

    original = runtime.adapt

    def adapt(source, factors, prices, growth, mode):
        source = original(source, factors, prices, growth, mode)
        def hook(old, new):
            nonlocal source
            if source.count(old) != 1:
                raise ValueError(f"SPE fixed source hook changed: {old}")
            source = source.replace(old, new)
        old = "        f=_vat_flows(c,p,y,coreN,omit,halt)"
        hook(old, f"""        if y=={year} and spec['id']=='SQ_COMMON_ON' and {vat!r}:
            _vat_namespace=_vat_flows.__globals__
            _fixed_rates=_vat_namespace['rates']
            def _temporary_rates(year_, spec_):
                std_,food_=_fixed_rates(year_,spec_)
                return std_+{vat!r},food_
            _vat_namespace['rates']=_temporary_rates
            try:
                f=_vat_flows(c,p,y,coreN,omit,halt)
            finally:
                _vat_namespace['rates']=_fixed_rates
        else:
            f=_vat_flows(c,p,y,coreN,omit,halt)
        _experiment_g={government!r} if y=={year} and spec['id']=='SQ_COMMON_ON' else 0.""")
        hook("        Y=min(desired,capacity)", "        desired+=_experiment_g\n        Y=min(desired,capacity)")
        hook("w['service_production_nominal_delta_trn']/coreD-unmet),'GDP decomposition')",
             "w['service_production_nominal_delta_trn']/coreD+_experiment_g-unmet),'GDP decomposition')")
        hook("expenditure+=w['government_cost_delta_trn']",
             "expenditure+=w['government_cost_delta_trn']+_experiment_g*coreD")
        return source
    runtime.adapt = adapt
    try:
        capture, sq, _ = runtime.run_common(checkout, stage, draft, spec.risk_factors(), None,
                                              spec.growth_path("BASE_1PCT"), "A")
    finally:
        runtime.adapt = original
    return {r["year"]:r for r in capture["records"] if r["case"] == sq}


def spe_results(repo, config, temp):
    checkout = temp / "spe_tree"
    git(repo, "worktree", "add", "--detach", str(checkout), TREE)
    try:
        support = temp / "support"; support.mkdir()
        for name in ("Sens_Run.py","Runtime_Sens.py"):
            path = "handoff/claude-common-nonlabor-growth-sensitivity-20261203/Code/" + name
            (support/name).write_bytes(blob(repo, SENS, path))
        draft = temp / "draft"
        draft_file = draft / DRAFT_PATH
        draft_file.parent.mkdir(parents=True)
        draft_file.write_bytes(blob(repo,DRAFT,DRAFT_PATH))
        start=config["first_year"]
        def isolate(case, vat, government):
            stage = temp / case
            payload = temp / f"{case}.json"
            subprocess.run([sys.executable,"-B",__file__,"--spe-worker",str(support),
                            str(checkout),str(draft),str(stage),str(vat),str(government),
                            str(start),str(payload)], check=True)
            return {int(k):v for k,v in json.loads(payload.read_text()).items()}

        reference = isolate("BASE", 0, 0)
        original = blob(repo,M20,"handoff/chatgpt-common-economic-fiscal-comparison-20261129/Annual_Comparison.csv")
        fixed = [r for r in csv.DictReader(original.decode().splitlines())
                 if (r["policy"],r["condition"],r["scope"])==("SQ","A","GENERAL_GOVERNMENT")]
        assert len(fixed)==30
        baseline_error=max(abs(reference[int(r["year"])]["Y"]-float(r["real_gdp_trn"])) for r in fixed)
        if baseline_error>1e-9:
            raise ValueError(f"SPE baseline mismatch: {baseline_error}")
        rows = []
        anchor=reference[start]["Y"]
        for case,(vat,gdp_share) in config["cases"].items():
            government = gdp_share * anchor
            result = reference if case=="BASE" else isolate(case, vat, government)
            total=0.
            for i,y in enumerate(range(start,start+config["years"])):
                x,b=result[y],reference[y]
                m,n=x["macro_row"],b["macro_row"]
                total+=x["Y"]-b["Y"]
                invx=m["capital_replacement_investment_real_trn"]+x["I"]
                invb=n["capital_replacement_investment_real_trn"]+b["I"]
                price=(x["N"]/x["Y"])/(b["N"]/b["Y"])
                xp,bp=result[y-1],reference[y-1]
                infl=(x["N"]/x["Y"])/(xp["N"]/xp["Y"])-(b["N"]/b["Y"])/(bp["N"]/bp["Y"])
                rows.append(dict(model="SPE",case=case,year=y,horizon=i+1,vat_rate_pp=100*vat if not i else 0.,
                  government_pct_anchor_gdp=100*gdp_share if not i else 0.,
                  real_gdp_delta_pct=100*(x["Y"]/b["Y"]-1),
                  consumption_delta_pct=100*(m["household_consumption_real_proxy_trn"]/n["household_consumption_real_proxy_trn"]-1),
                  investment_delta_pct=100*(invx/invb-1), price_level_proxy_delta_pct=100*(price-1),
                  price_measure="implicit GDP deflator, SPE proxy",inflation_delta_pp=100*infl,
                  nominal_rate_delta_pp=None,cumulative_spending_multiplier=total/government if government else None,
                  tax_delta_trn=m["tax_diagnostic_trn"]-n["tax_diagnostic_trn"],
                  partial_balance_delta_trn=m["fiscal_balance_partial_trn"]-n["fiscal_balance_partial_trn"]))
            for i,y in enumerate(range(start,start+config["years"])):
                m=result[y]["macro_row"];b=reference[y]["macro_row"]
                assert math.isclose(m["fiscal_balance_partial_trn"]-b["fiscal_balance_partial_trn"],
                    m["tax_diagnostic_trn"]-b["tax_diagnostic_trn"]-
                    (m["expenditure_diagnostic_trn"]-b["expenditure_diagnostic_trn"]),abs_tol=1e-9)
            print("SPE",case,"completed",flush=True)
        return rows, baseline_error, anchor
    finally:
        git(repo,"worktree","remove","--force",str(checkout))


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer=csv.DictWriter(f,list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    config=json.loads(Path(__file__).with_name("Config.json").read_text())
    assert md.version("jpfs")==JPFS_VERSION
    a.out.mkdir(parents=True, exist_ok=False)
    jp,q,model=jpfs_results(config)
    write_csv(a.out/"JPFS_Quarterly.csv",q)
    with tempfile.TemporaryDirectory(prefix="spe-jpfs-") as scratch:
        spe,error,anchor=spe_results(a.repo.resolve(),config,Path(scratch))
    rows=jp+spe
    assert len(rows)==len({(r["model"],r["case"],r["year"]) for r in rows})==100
    assert all(v is None or not isinstance(v,float) or math.isfinite(v) for r in rows for v in r.values())
    write_csv(a.out/"Annual_Comparison.csv",rows)
    picks=[r for r in rows if r["horizon"] in (1,2,3,5,10)]
    fields=("model","case","horizon","real_gdp_delta_pct","consumption_delta_pct","investment_delta_pct",
            "price_level_proxy_delta_pct","nominal_rate_delta_pp","cumulative_spending_multiplier")
    def cell(v):
        return html.escape("—" if v is None else f"{v:.5f}" if isinstance(v,float) else str(v))
    body="".join("<tr>"+"".join(f"<td>{cell(r[k])}</td>" for k in fields)+"</tr>" for r in picks)
    header="".join(f"<th scope=col>{k}</th>" for k in fields)
    (a.out/"Comparison.html").write_text(
        '<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        '<title>SPE / jpfs 比較</title><style>body{font:16px system-ui;margin:2rem;color:#172c42}'
        'section{overflow:auto}th,td{padding:.55rem;text-align:right;white-space:nowrap}'
        'tr:nth-child(even){background:#edf3f9}</style><h1>SPE / jpfs 比較</h1>'
        '<p>基準との差。GDP・消費・投資・物価は%、金利は年率換算pp。物価の定義はモデル間で異なる。</p>'
        '<section><table><thead><tr>'+header+'</tr></thead><tbody>'+body+'</tbody></table></section></html>\n',
        encoding="utf-8")
    (a.out/"Verification.json").write_text(json.dumps(dict(status="PASS",annual=len(rows),quarters=len(q),
        spe_M20_baseline_max_error_trn=error,spe_spending_anchor_GDP_trn=anchor,
        jpfs_G_share=model.steady_state.government_spending/model.steady_state.output,
        jpfs_release=md.version("jpfs"),python=sys.version.split()[0]),indent=2)+"\n")


if __name__=="__main__":
    if sys.argv[1:2] == ["--spe-worker"]:
        support, checkout, draft, stage, vat, government, year, payload = sys.argv[2:]
        result = spe_capture(*map(Path,(support,checkout,draft,stage)),float(vat),float(government),int(year))
        Path(payload).write_text(json.dumps(result))
    else:
        main()
