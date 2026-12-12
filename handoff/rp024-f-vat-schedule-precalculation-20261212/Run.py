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
METRICS = (
    "real_gdp_trn", "nominal_gdp_trn", "tax_revenue_trn", "consumption_tax",
    "gross_income", "household_resource_nominal_trn", "consumption_real_trn",
    "investment_real_trn", "implicit_gdp_deflator",
    "pb", "central_pb", "gg_pb", "central_net_issuance", "central_debt",
    "central_uncovered_need", "gg_conditional_debt", "backlog_real_trn",
    "repairs_real_trn", "public_reconstruction_nominal_trn", "resource_room_nominal_trn",
    "funding_over_nominal_trn", "unmet_demand_real_trn", "vat_added_target_nominal_trn",
)
VAT = (
    "standard_rate", "food_rate", "statutory_fixed_basket_index_2026_100",
    "modeled_VAT_trn", "household_direct_price_benefit_trn", "household_wage_allocation_trn",
    "business_total_fixed_volume_benefit_trn", "F_remaining_unrecoverable_trn",
    "new_recovered_input_VAT_trn", "seller_input_credit_trn", "buyer_input_credit_trn",
    "output_VAT_covered_sectors_trn", "C_cash_trn", "fund_income_trn",
    "household_disposable_nominal_trn",
)
PERIODS = ((2026, 2055), (2027, 2029), (2030, 2032), (2033, 2037), (2038, 2055))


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
    (root/"Export.py").write_text("from collections import Counter\n" + export.replace(old_check, new_check))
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
        controls = {}
        for label in ("candidate", "VAT_OFF"):
            controls[label] = {
                (r["condition"], r["path"], r["risk_case"], r["policy"], int(r["year"])): r
                for r in integrated.csv_rows(blob(f"Stage_B/Results/Annual_{label}.csv"))
            }

        class Model(integrated.Model):
            def __init__(self):
                checkpoint = scratch/"checkpoints"
                checkpoint.mkdir(exist_ok=True)
                super().__init__(repo, root, checkpoint)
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
            from Schedule import install
            old_load = model.load
            def load_scheduled(c):
                components = old_load(c)
                install(components[4], schedule)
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
                if mode["schedule"]:
                    options["household"]["fixed_residual"] = (
                        self.residuals[condition, path] if mode["vat"] else [0.]*30)
                return options

        try:
            model = Model()
            jobs = fixed["paths"][:1] if representative else fixed["paths"]
            risks = ["BACKGROUND", "COMPOUND"] if representative else fixed["risks"]
            current = dict(fixed["candidate"], schedule={})
            revised = dict(fixed["candidate"], schedule=config["revised"])
            # Current parameters match the fixed VAT defaults, so its wrapper
            # captures the same ledger while leaving its historical residual intact.
            pilot = dict(revised, vat=0.)
            groups = []
            detail = {}
            for condition, path in jobs:
                for label, mode in (("CURRENT", current), ("REVISED_VAT_OFF", pilot)):
                    run_job(model, (label, condition, path, "BACKGROUND", mode), groups, detail)
                f_rows, annual = detail["REVISED_VAT_OFF", condition, path, "BACKGROUND"]
                model.residuals[condition, path] = [
                    row["business_total_fixed_volume_benefit_trn"]
                    - row["household_wage_allocation_trn"]
                    - row["VAT_induced_investment_trn"] * a["nominal_gdp_trn"]/a["real_gdp_trn"]
                    for row, a in zip(f_rows, annual, strict=True)
                ]
            def execute(job):
                return model.run_group(job)
            pending = []
            for condition, path in jobs:
                for risk in risks:
                    pending.append(("REVISED", condition, path, risk, revised))
                    if risk != "BACKGROUND":
                        pending.append(("CURRENT", condition, path, risk, current))
                    if (condition, path, risk) == ("C", "NEGATIVE_M05", "COMPOUND"):
                        pending.append(("REVISED_VAT_OFF", condition, path, risk, pilot))
            with ThreadPoolExecutor(max_workers=2) as pool:
                for group in pool.map(execute, pending):
                    record(group, groups, detail)
            # Export uses the old residual table for its display column. Replace
            # that display value below with the actual rate/base for each arm.
            exported = root/"exported"
            exported.mkdir()
            publish(model, fixed, groups, exported, "B")
            annual = {
                (r["scenario"], r["condition"], r["path"], r["risk_case"], r["policy"], int(r["year"])): r
                for f in sorted(exported.glob("Annual_*.csv"))
                for r in integrated.csv_rows(f.read_bytes())
            }
            from Compare import compare
            compare(integrated, write_csv, output, controls, annual, detail, model.residuals, jobs, risks)
        finally:
            for name in ("tree", "fiscal-input"):
                if (root/name).exists():
                    integrated.git(repo, "worktree", "remove", "--force", str(root/name))


def record(group, groups, detail):
    job, answer = group
    payload = answer["F"][0]
    detail[job[:4]] = (payload["f_rows"], [r for r in payload["annual"] if r["policy"] == "F"])
    groups.append(group)
    print("completed", *job[:4], flush=True)


def run_job(model, job, groups, detail):
    record(model.run_group(job), groups, detail)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--representative", action="store_true")
    args = parser.parse_args()
    run(args.repo.resolve(), args.scratch.resolve(), args.output.resolve(), args.representative)
