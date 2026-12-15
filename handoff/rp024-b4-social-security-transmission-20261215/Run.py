"""Recalculate the nine B4 representative series on the fixed B3 BASE entry."""
import argparse
import csv
import io
import json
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


def run(repo, scratch, out, mode):
    scratch.mkdir(parents=True, exist_ok=True)
    schedule = build_schedule(repo, mode)
    with TemporaryDirectory(dir=scratch) as temporary:
        temporary = Path(temporary)
        source = blob(repo, CONFIG["b3_commit"], f"{B3_DIR}/Run.py").decode()
        source = replace(source, '        entry=base/"Run.py"',
                         '        shutil.copyfile(HERE/"Transmission.py",base/"Transmission.py")\n'
                         '        shutil.copyfile(HERE/"Schedule.json",base/"B4.json")\n'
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
                    from Transmission import instrument_n3
                    n3=root/"tree/handoff/chatgpt-n3-native-vs-diagnostic-separation-20261123/Resolved_Separation_Runtime.py.txt"
                    n3.write_text(instrument_n3(n3.read_text()))
                self.signatures=[integrated.digest(integrated.packed([self.signatures,self.b4,
                    integrated.digest((HERE/"Transmission.py").read_bytes())]))]
                runtime.write_text(text)''')
        source = replace(source, '                options["b24_on"]=selection=="FEEDBACK"',
                         '                options["b24_on"]=selection=="FEEDBACK"\n'
                         '                if selection and self.b4["mode"]!="OFF": options["b4_inputs"]=self.b4')
        job_filter = '[(c,p) for c,p in fixed["paths"] if c=="C"]'
        native_risks = 'if p=="NEGATIVE_M05" or risk=="BACKGROUND"'
        if mode in ("HOUSEHOLD", "EMPLOYER"):
            job_filter = '[(c,p) for c,p in fixed["paths"] if c=="C" and p=="NEGATIVE_M05"]'
            native_risks = 'if risk=="BACKGROUND"'
        source = replace(source, 'for c,p in jobs for risk in risks]',
                         f'for c,p in jobs for risk in risks {native_risks}]')
        # The base entry computes the fixed F VAT pilot before constructing pending.
        base_jobs = 'fixed["paths"][:1] if representative else fixed["paths"]'
        source = replace(source, '        start=src.index("            pending =")',
                         f'        src=replace(src, {base_jobs!r}, {job_filter!r})\n'
                         '        start=src.index("            pending =")')
        export_lines = """                source_gfs=next(g for g in payload["gfs"][policy]
                    if g["scope"]=="GENERAL_GOVERNMENT" and int(g["year"])==year)
                step.update(social_contributions=float(source_gfs["social_contributions"]))
                annual.append(step)"""
        export_hook = f"\n    export = export.replace('                annual.append(step)', {export_lines!r})"
        source = replace(source, "        entry.write_text(src)",
                         '        export_pos=src.index("\\n",src.index(\'    export = blob("Export.py").decode()\'))\n'
                         f"        src=src[:export_pos]+{export_hook!r}+src[export_pos:]\n"
                         "        entry.write_text(src)")
        (temporary/"B3.py").write_text("from pathlib import Path\nimport shutil\nHERE=Path(__file__).resolve().parent\n"+source)
        (temporary/"Schedule.json").write_text(json.dumps(schedule))
        (temporary/"Transmission.py").write_bytes((HERE/"Transmission.py").read_bytes())
        subprocess.run(["python","-B",str(temporary/"B3.py"),"--repo",str(repo),
                        "--scratch",str(scratch),"--out",str(out)],check=True)
    (out/"B4_Schedule.json").write_text(json.dumps(schedule,indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("repo", "scratch", "out"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--mode", choices=("OFF", "HOUSEHOLD", "EMPLOYER", "ON"), default="ON")
    args = parser.parse_args()
    run(args.repo.resolve(), args.scratch.resolve(), args.out.resolve(), args.mode)
