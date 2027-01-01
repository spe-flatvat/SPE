"""Replay the fixed integrated F entry with an isolated VAT schedule."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import importlib.util
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PIN_FOLDER = "handoff/chatgpt-common-integrated-runner-20261211"
def load_integrated(repo, root, config):
    import subprocess
    def blob(name):
        return subprocess.check_output(["git", "-C", str(repo), "cat-file", "blob",
                                        f'{config["integrated_commit"]}:{PIN_FOLDER}/{name}'])
    source = blob("Run.py").decode()
    needle = "payload = dict(annual=annual, c5=c5, gfs=gfs, traces=traces, anchor=anchor,"
    assert source.count(needle) == 1
    source = source.replace(needle, needle.replace("dict(", "dict(f_rows=f_rows, ", 1))
    (root/"Settings.json").write_bytes(blob("Settings.json"))
    export = blob("Export.py").decode()
    old_check = '    target = 1080 if stage == "B" else 180\n    if sum(r["scenario"] == "candidate" for r in annual) != target:'
    new_check = '    target = Counter(job[0] for job, _ in results)\n    if Counter(r["scenario"] for r in annual) != {k: n*90 for k,n in target.items()}:'
    assert export.count(old_check) == 1
    (root/"Export.py").write_text("from collections import Counter\n" + export.replace(old_check, new_check).replace(
        "candidate_rows=target", 'candidate_rows=sum(r["scenario"] == "candidate" for r in annual)'))
    source_path = root/"Integrated.py"
    source_path.write_text(source)
    spec = importlib.util.spec_from_file_location("Integrated", source_path)
    integrated = importlib.util.module_from_spec(spec)
    sys.modules["Integrated"] = integrated
    spec.loader.exec_module(integrated)
    sys.path.insert(0, str(root))
    return integrated, blob


def run(repo, scratch, output, representative):
    import json
    config = json.loads((HERE/"Settings.json").read_text())
    output.mkdir(parents=True)
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        root = Path(tmp)
        integrated, blob = load_integrated(repo, root, config)
        from Export import publish, write_csv
        fixed = integrated.read(root/"Settings.json")
        class Model(integrated.PublicExecutionModel):
            def __init__(self):
                checkpoint = scratch/"checkpoints"
                checkpoint.mkdir(exist_ok=True)
                from js import spePublicManifestDigest
                super().__init__(repo, root, checkpoint, asset_root=Path("/spe"),
                                 manifest_path=Path("/spe/public-assets.json"),
                                 manifest_sha256=str(spePublicManifestDigest))
                support = root/"support"
                shutil.copyfile(HERE/"Schedule.py", support/"Schedule.py")
                runtime = support/"Runtime_Sens.py"
                source = runtime.read_text()
                needle = "        model.patch = patch\n        return model"
                assert source.count(needle) == 1
                runtime.write_text(source.replace(needle, """        model.patch = patch
        from os import environ
        schedule = json.loads(environ.get("SPE_RISK_OPTIONS", "{}")).get("rp024_schedule")
        if schedule is not None:
            from Schedule import install, install_household
            old_load = model.load
            def load_scheduled(c):
                components = old_load(c)
                install(components[4], schedule)
                install_household(components[4], json.loads(environ["SPE_RISK_OPTIONS"])["rp024_household"])
                return components
            model.load = load_scheduled
        return model"""))
                # Invalidate earlier payloads and include both adapter files in checkpoints.
                self.signatures = [integrated.digest(integrated.packed(
                    [self.signatures[0], integrated.digest(Path(__file__).read_bytes()),
                     integrated.digest((HERE/"Schedule.py").read_bytes())]))]
                self.residuals = {}

            def options(self, condition, path, risk, mode, anchor=None):
                options = super().options(condition, path, risk, mode, anchor)
                options["rp024_schedule"] = mode["schedule"]
                options["rp024_household"] = config["household"]
                if mode["schedule"]:
                    options["household"]["fixed_residual"] = (
                        self.residuals[condition, path] if mode["vat"] else [0.]*30)
                return options

        try:
            model = Model()
            jobs = fixed["paths"][:1] if representative else fixed["paths"]
            risks = ["BACKGROUND", "COMPOUND"] if representative else fixed["risks"]
            revised = dict(fixed["candidate"], schedule=config["revised"])
            pilot = dict(revised, vat=0.)
            groups = []
            for condition, path in jobs:
                background = model.run_group(("VAT_OFF", condition, path, "BACKGROUND", pilot))
                if (condition, path) == tuple(jobs[0]):
                    groups.append(background)
                payload = background[1]["F"][0]
                annual = [r for r in payload["annual"] if r["policy"] == "F"]
                model.residuals[condition, path] = [
                    row["business_total_fixed_volume_benefit_trn"]
                    - row["household_wage_allocation_trn"]
                    - row["VAT_induced_investment_trn"] * a["nominal_gdp_trn"]/a["real_gdp_trn"]
                    for row, a in zip(payload["f_rows"], annual, strict=True)
                ]
                print("regenerated VAT residual", condition, path, flush=True)
            pending = [("candidate", c, p, risk, revised) for c,p in jobs for risk in risks]
            c, p = jobs[0]
            pending += [("VAT_OFF", c, p, "COMPOUND", pilot)]
            pending += [("OFF_FIXED", c, p, r, dict(revised, frame="OFF_FIXED"))
                        for r in ("BACKGROUND", "COMPOUND")]
            def execute(job):
                group = model.run_group(job)
                print("completed", *job[:4], flush=True)
                return group
            with ThreadPoolExecutor(max_workers=2) as pool:
                groups.extend(pool.map(execute, pending))
            for row in model.vat:
                c, p = next((c,p) for c,p in fixed["paths"] if row["path"] == f"{c}_{p}")
                if (c,p) in model.residuals:
                    row["business_benefit_not_traced"] = model.residuals[c,p][int(row["year"])-2026]
            publish(model, fixed, groups, output, "B")
            premiums = []
            for (label,c,p,risk,_), answer in groups:
                for policy, (payload,*_) in answer.items():
                    for row in payload["gfs"][policy]:
                        if row["scope"] == "GENERAL_GOVERNMENT":
                            premiums.append(dict(scenario=label,condition=c,path=p,risk_case=risk,
                                                 policy=policy,year=row["year"],
                                                 social_contributions=row["social_contributions"]))
            write_csv(output/"Social_Contributions.csv", premiums)
            vat_rows = []
            for (label,c,p,risk,mode), answer in groups:
                for row in answer["F"][0]["f_rows"]:
                    fields = ("standard_rate", "food_rate", "modeled_VAT_trn", "A_relief_trn", "B_used_trn",
                              "C_cash_trn", "fund_income_trn", "transition_support_trn", "maximum_relief_rate", "household_direct_price_benefit_trn",
                              "business_total_fixed_volume_benefit_trn", "F_remaining_unrecoverable_trn",
                              "new_recovered_input_VAT_trn", "statutory_fixed_basket_index_2026_100")
                    record = dict(scenario=label, condition=c, path=p, risk_case=risk, policy="F", year=row["year"])
                    record.update({k:row[k] for k in row if k in fields or k.endswith("_coverage")})
                    vat_rows.append(record)
            write_csv(output/"VAT_Trace.csv", vat_rows)
        finally:
            for name in ("tree", "fiscal-input"):
                if (root/name).exists():
                    integrated.git(repo, "worktree", "remove", "--force", str(root/name))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--representative", action="store_true")
    args = parser.parse_args()
    run(args.repo.resolve(), args.scratch.resolve(), args.output.resolve(), args.representative)
