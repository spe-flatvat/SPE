"""Run B10-3 and the B10-2 control through the fixed native runtime."""
import argparse
import csv
import io
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
B3_DIR = "handoff/rp024-b3-integration-20261215"
CONFIG = json.loads((HERE/"Settings.json").read_text())


def blob(repo, pin, path):
    return subprocess.check_output(["git", "-C", str(repo), "cat-file", "blob", f"{pin}:{path}"])


def rows(repo, pin, path):
    return list(csv.DictReader(io.StringIO(blob(repo, pin, path).decode())))


def build_schedule(repo, mode):
    b3 = rows(repo, CONFIG["b3_commit"], f"{B3_DIR}/Annual_BASE.csv")
    payroll = {r["year"]: float(r["social_contributions"])/float(r["implicit_gdp_deflator"])
               for r in b3 if (r["condition"], r["path"], r["risk_case"], r["policy"])
               == ("C", "NEGATIVE_M05", "BACKGROUND", "SQ")}
    deflators = {r["year"]: float(r["model_deflator"])/100*(600/580) for r in rows(
        repo, CONFIG["sq_deflator_commit"], "handoff/chatgpt-sq-common-fiscal-20261126/Diagnostics.csv")
        if r["condition"] == "C"}
    fiscal = rows(repo, CONFIG["sq_fiscal_commit"], "handoff/chatgpt-sq-fiscal-completion-20261126/Annual.csv")
    benefits = {r["year"]: {k: float(r[k])/deflators[r["year"]] for k in ("pension", "care")}
                for r in fiscal if r["condition"] == "C" and r["scope"] == "SOCIAL_SECURITY"
                and r["variant"] == "CENTRAL_ESTIMATE"}
    sna = CONFIG["sna_2024_billion_yen"]
    assert payroll.keys() == benefits.keys() == {str(y) for y in range(2026,2056)}
    annual = {}
    for year, total in payroll.items():
        delta = total-payroll["2026"]
        annual[year] = dict(
            contributions_real=delta,
            household_real=delta*sna["household_actual"]/sum(sna.values()),
            employer_real=delta*sna["employer_actual"]/sum(sna.values()),
            other_imputed_real=delta*sna["other_imputed"]/sum(sna.values()),
            pension_real=benefits[year]["pension"]-benefits["2026"]["pension"],
            care_real=benefits[year]["care"]-benefits["2026"]["care"])
    return dict(mode=mode, annual=annual,
                employer_investment_response=CONFIG["employer_investment_response"],
                care_domestic_response=CONFIG["care_domestic_response"])


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"B4 runner hook is ambiguous or missing: {old}")
    return source.replace(old, new)


def run(repo, scratch, out, family):
    mode = "ON"
    scratch.mkdir(parents=True, exist_ok=True)
    schedule = build_schedule(repo, "ON")
    schedule["experiment"] = mode
    if mode in ("OFF","ON","ECON","HALF"):
        shares = CONFIG["sna_2024_billion_yen"]
        schedule["b5"] = dict(alpha=.5,
                              dynamic_contributions=True,
                              shares={k:v/sum(shares.values()) for k,v in shares.items()})
    if mode in ("OFF","ON","ECON","HALF"):
        from Capacity import REFERENCE
        parameters=CONFIG["b6"]
        by_path={}
        for row in csv.DictReader(REFERENCE.read_text().splitlines()):
            by_path.setdefault(row["condition"]+"|"+row["path"],{})[row["year"]]=parameters["core_stock_reference_multiple"]*float(row["core_real_SQ"])
        schedule["b6"] = dict(labor_cap=parameters["labor_cap"],
            labor_response=parameters["labor_response"],
            renewal_cap=parameters["renewal_cap"],
            rationing_weight=parameters["rationing_weight"],
            renewal={p:{str(y):max(0.,stock[str(y)]-(1-parameters["renewal_reference_depreciation"])*stock[str(y-1)]) if y>2026 else 0.
                        for y in range(2026,2056)} for p,stock in by_path.items()})
    if mode in ("OFF","ON","ECON","HALF"):
        price = CONFIG["b7"]
        schedule["b7"] = dict(persistence=price["persistence"],
            demand_response=price["demand_response"],
            cost_response=price["cost_response"],
            wage_reset_lag_share=price["wage_reset_lag_share"])
    if mode!="OFF":
        limits=CONFIG["b8"]
        schedule["b8"]=dict(contestable_material_share=limits["half_contestable_material_share"] if mode=="HALF" else limits["contestable_material_share"],
                            full_access_headroom=limits["full_access_headroom"], max_iterate=limits["max_iterate"],
                            stock_based_regime=mode!="ECON")
    with TemporaryDirectory(dir=scratch) as temporary:
        temporary = Path(temporary)
        source = blob(repo, CONFIG["b3_commit"], f"{B3_DIR}/Run.py").decode()
        source = replace(source, '        entry=base/"Run.py"',
                         '        shutil.copyfile(HERE/"Transmission.py",base/"Transmission.py")\n'
                         '        shutil.copyfile(HERE/"Income.py",base/"Income.py")\n'
                         '        shutil.copyfile(HERE/"Price.py",base/"Price.py")\n'
                         '        shutil.copyfile(HERE/"Resilience.py",base/"Resilience.py")\n'
                         '        shutil.copyfile(HERE/"Capacity.py",base/"Capacity.py")\n'
                         '        shutil.copyfile(HERE/"Patch.py",base/"Patch.py")\n'
                         '        shutil.copyfile(HERE/"Schedule.json",base/"B4.json")\n'
                         '        shutil.copyfile(HERE/"Growth.py",base/"Growth.py")\n'
                         '        entry=base/"Run.py"')
        source = replace(source, '                runtime.write_text(text)',
'''                self.b4=json.loads((HERE/"B4.json").read_text())
                if self.b4["mode"]!="OFF":
                    text=text.replace(hook,hook+"\\n                    from Transmission import instrument\\n                    source=instrument(source)")
                    sq_hook="        source = adapt(original(source, settings), factors, prices, growth, mode)"
                    assert text.count(sq_hook)==1
                    text=text.replace(sq_hook,sq_hook+"\\n        from Transmission import instrument\\n"
                                      "        if settings.get('id')=='SQ_COMMON_ON': source=instrument(source)")
                    shutil.copyfile(HERE/"Transmission.py",support/"Transmission.py")
                    shutil.copyfile(HERE/"Income.py",support/"Income.py")
                    shutil.copyfile(HERE/"Price.py",support/"Price.py")
                    shutil.copyfile(HERE/"Capacity.py",support/"Capacity.py")
                    if "b5" in self.b4:
                        text=text.replace("'lg','Hprev','hh_trace']", "'lg','Hprev','hh_trace','b5_state']")
                        text=text.replace("'growth']", "'growth','b5_state']")
                        calibration=support/"Calibration.py"
                        cal=calibration.read_text()
                        common="def common_overlay(source, factor, adjustment, hook):"
                        n3cal="def instrument(runner, factor, adjust, old_tax, premium, hook):"
                        control='json.loads(__import__("os").environ.get("SPE_RISK_OPTIONS","{}")).get("b4_inputs",{}).get("b5")'
                        cal=cal.replace(common,common+"\\n    if "+control+": adjustment=[0.]*30")
                        cal=cal.replace(n3cal,n3cal+"\\n    if "+control+": adjust=[0.]*30")
                        calibration.write_text(cal)
                    from Transmission import instrument_n3
                    n3=root/"tree/handoff/chatgpt-n3-native-vs-diagnostic-separation-20261123/Resolved_Separation_Runtime.py.txt"
                    n3.write_text(instrument_n3(n3.read_text()))
                self.signatures=[integrated.digest(integrated.packed([self.signatures,self.b4,
                    *[integrated.digest((HERE/n).read_bytes()) for n in ("Transmission.py","Income.py","Patch.py","Capacity.py","Price.py","Resilience.py")]]))]
                if __import__("os").environ.get("SPE_B10_MODEL")=="ON":
                    shutil.copyfile(HERE/"Growth.py",support/"Growth.py")
                    self.signatures.append(integrated.digest(integrated.packed([(HERE/"Growth.py").read_text(),__import__("os").environ["SPE_B102_MODE"],__import__("os").environ["SPE_B103_MODE"]])))
                runtime.write_text(text)''')
        source = replace(source, '                options["b24_on"]=selection=="FEEDBACK"',
                         '                options["b24_on"]=selection=="FEEDBACK"\n'
                         '                if selection and self.b4["mode"]!="OFF":\n'
                         '                    options["b4_inputs"]=self.b4\n'
                         '                    if "b6" in self.b4:\n'
                         '                        options["b4_inputs"]=dict(self.b4,b6=dict(self.b4["b6"],\n'
                         '                            renewal=self.b4["b6"]["renewal"][condition+"|"+path],legacy_core_state=condition=="A"))\n'
                         '                    if "b8" in self.b4: options["b8"]=self.b4["b8"]\n'
                         '                    if __import__("os").environ.get("SPE_B10_MODEL")=="ON":\n'
                         '                        options["b10_technology_growth"]={"NEGATIVE_M05":-.005,"BASE_1PCT":.01}[path]\n'
                         '                        price_mode=__import__("os").environ["SPE_B103_MODE"]\n'
                         '                        if price_mode!="OFF":\n'
                         '                            options["b103_external_reference"]={"ON":.02,"P0":0.,"P1":.01,"P3":.03,"NOREAL":.02}[price_mode]\n'
                         '                            options["b103_real_feedback"]=price_mode!="NOREAL"')
        source=replace(source,"for c,p in jobs for risk in risks]","for c,p in jobs for risk in risks if risk == 'BACKGROUND' or (p == 'NEGATIVE_M05' and risk == 'COMPOUND')]")
        price_mode=os.environ["SPE_B103_MODE"]
        if price_mode in ("P0","P1","P3","NOREAL"):
            wanted="p == 'NEGATIVE_M05' and risk in ('BACKGROUND','COMPOUND')" if price_mode!="NOREAL" else "risk == 'BACKGROUND' and p == 'NEGATIVE_M05'"
            source=replace(source,"if risk == 'BACKGROUND' or (p == 'NEGATIVE_M05' and risk == 'COMPOUND')","if "+wanted)
        job_filter = f'[(c,p) for c,p in fixed["paths"] if c=={family!r}]'
        base_jobs = 'fixed["paths"][:1] if representative else fixed["paths"]'
        base_risks = '["BACKGROUND", "COMPOUND"] if representative else fixed["risks"]'
        source = replace(source, '        start=src.index("            pending =")',
                         f'        src=replace(src, {base_jobs!r}, {job_filter!r})\n'
                         f'        src=replace(src, {base_risks!r}, {('fixed["risks"]')!r})\n'
                         '        start=src.index("            pending =")')
        export_lines = """                source_gfs=next(g for g in payload["gfs"][policy]
                    if g["scope"]=="GENERAL_GOVERNMENT" and int(g["year"])==year)
                step.update(social_contributions=float(source_gfs["social_contributions"]))
                state=trace.get("b5_income")
                if state is not None:
                    step.update({"b5_"+k:v for k,v in state.items()})
                    wage0=rows[0]["nominal_wage_proxy_man"]
                    step["b5_nominal_wage_proxy_man"]=wage0*state["nominal_wage_index_including_gap"]
                    step["b5_real_wage_proxy_man"]=wage0*state["real_wage_index_including_gap"]/(600/580)
                if state is not None and policy=="F":
                    f_native=payload["f_rows"][i]
                    for indicator in ("education_effective_labor_added","skill_stock_worker_equivalents",
                                      "matured_skill_worker_equivalents","education_facility_domestic_nominal_trn"):
                        step["b6_f_"+indicator]=f_native.get(indicator)
                policy_price=trace["policy_price"]
                step.update({"policy_"+name:value for name,value in policy_price.items()})
                annual.append(step)"""
        export_hook = f"\n    export = export.replace('                annual.append(step)', {export_lines!r})"
        macro_anchor = '    source = blob("Run.py").decode()'
        macro_hook = macro_anchor+'\n    from Patch import integrated as b5_instrument\n    source=b5_instrument(source)'
        source = replace(source, "        entry.write_text(src)",
                         '        export_pos=src.index("\\n",src.index(\'    export = blob("Export.py").decode()\'))\n'
                         f"        src=src[:export_pos]+{export_hook!r}+src[export_pos:]\n"
                         f"        src=replace(src,{macro_anchor!r},{macro_hook!r})\n"
                         "        entry.write_text(src)")
        (temporary/"B3.py").write_text("from pathlib import Path\nimport shutil\nHERE=Path(__file__).resolve().parent\n"+source)
        (temporary/"Schedule.json").write_text(json.dumps(schedule))
        for filename in ("Transmission.py","Income.py","Patch.py","Capacity.py","Price.py","Resilience.py","Growth.py"):
            (temporary/filename).write_bytes((HERE/filename).read_bytes())
        subprocess.run(["python","-B",str(temporary/"B3.py"),"--repo",str(repo),
                        "--scratch",str(scratch),"--out",str(out)],check=True)
    (out/"Schedule.json").write_text(json.dumps(schedule,indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("repo", "scratch", "out"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--mode", choices=("ON", "OFF", "P0", "P1", "P3", "NOREAL"), required=True)
    args = parser.parse_args()
    os.environ["SPE_B10_MODEL"]="ON"
    os.environ["SPE_B102_MODE"]="ON"
    os.environ["SPE_B103_MODE"]=args.mode
    run(args.repo.resolve(), args.scratch.resolve(), args.out.resolve(), "C")
