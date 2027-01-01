"""Run SQ/F/N3 from fixed SPE model objects."""
import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import hashlib
import io
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Event, Thread

HERE = Path(__file__).resolve().parent
YEARS = list(range(2026, 2056))
POLICIES = ("SQ", "F", "N3")
SCOPES = ("CENTRAL", "LOCAL", "SOCIAL_SECURITY", "GENERAL_GOVERNMENT")
DIR = "handoff/"
PINS = {
    "M20": ("8641866a9012ed76ba093542a41b0cc4a2e6009c", "chatgpt-m20-formal-baseline-adoption-20261202"),
    "baseline": ("cd441e1c24d79ebd0ea9eb718081bf201deeed68", "chatgpt-baseline-consolidation-20261130"),
    "C5": ("e18b87ad32d9a70d8c7b061bffb7f98b193bcf30", "chatgpt-c5-addon-20261203"),
    "C41": ("58d837cafb248b66ddc77248a300972ded103236", "chatgpt-c4-1-calibration-20261205"),
    "C42": ("cd7590c2c0de40004ffb61b87a5cb225a7f29020", "chatgpt-c4-2-household-distribution-20261208"),
    "C43": ("ceb73d8ae8e2fc5bf5adb77492e9c1d0df74c714", "chatgpt-c4-3-household-correction-20261209"),
    "risk": ("e6419dff732f978af58eb4f2573fecd13c6c075b", "chatgpt-compound-risk-addon-20261206"),
    "capital": ("5fa8272deacc7adc14b9229e66a8e55cc3ec73d5", "chatgpt-capital-recovery-addon-20261207"),
    "supply": ("43113c6b486ab41c5e945948de29f9927ea12022", "chatgpt-c6-c7-supply-calibration-20261208"),
    "fiscal": ("656fe2b9e686e22bab3de449dbafb20c69a61ca7", "chatgpt-fiscal-dynamics-addon-20261209"),
    "F_recovery": ("3403c001b93a50dad51160aa5b493fcc2430341d", "chatgpt-f-fiscal-recovery-addon-20261210"),
    "VAT": ("e376d44ec88eafc4e4a1ca5184f2c6d2da184cc9", "chatgpt-f-vat-transmission-addon-20261210"),
    "frames": ("78572e9691dff59dedf901b4b3f4c7c598197099", "claude-common-fiscal-issuance-audit-20261210"),
    "audit_fiscal": ("baff8cfa1d2863fd3c87a90c5c242acf0e929a19", "claude-fiscal-stock-flow-audit-20261209"),
    "audit_F": ("addec5990b86b8180951de594f9c6f647bc65349", "claude-f-policy-transmission-audit-20261209"),
}


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def digest(data):
    return hashlib.sha256(data).hexdigest()


def packed(value):
    return json.dumps(value, sort_keys=True, allow_nan=False).encode()


def read(path):
    return json.loads(path.read_bytes())


def csv_rows(data):
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        fields = list(dict.fromkeys(k for row in rows for k in row))
        writer = csv.DictWriter(stream, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def close(a, b, label, tolerance=1e-8):
    if not math.isclose(a, b, abs_tol=tolerance, rel_tol=0):
        raise ValueError((label, a, b))


class Model:
    def blob(self, name, file):
        pin, folder = PINS[name]
        location = DIR + folder + "/" + file
        data = git(self.repo, "cat-file", "blob", f"{pin}:{location}")
        self.inputs[location] = dict(commit=pin, bytes=len(data), sha256=digest(data))
        return data


    def collect_development_evidence(self):
        manifest = {
            "M20": "Report.md", "baseline": "Stages.json", "C5": "C5_README.md",
            "C41": "Validation.json", "C42": "Custody.json", "C43": "Custody.json",
            "risk": "Validation.json", "capital": "Capital_Validation.json",
            "supply": "Validation.json", "fiscal": "Custody.json",
            "F_recovery": "Custody.json", "VAT": "Custody.json",
            "frames": "Work_Implementation_Handoff.md",
            "audit_fiscal": "Work_Implementation_Handoff.md",
            "audit_F": "Work_Implementation_Handoff.md",
        }
        for name, file in manifest.items():
            self.blob(name, file)

    def __init__(self, repo, root, checkpoint):
        self.repo, self.root, self.checkpoint = repo, root, checkpoint
        self.inputs = {}
        fixed = root / "fixed"
        fixed.mkdir()
        components = {
            "risk": ("Run.py", "Results.py", "Config.json"),
            "capital": ("Capital.py", "Parameters.json"),
            "supply": ("Supply.py", "Scenarios.json"),
            "C43": ("Household.py", "Plan.py", "Stage.py", "Settings.json"),
            "VAT": ("VAT.py",),
            "fiscal": ("Fiscal_Overlay.py",),
        }
        for name, files in components.items():
            for file in files:
                (fixed / file).write_bytes(self.blob(name, file))
        self.collect_development_evidence()
        grid_pin = "6ffd83bb2ce4944ea59690b63e93aca1f6826c40"
        loc = DIR + "chatgpt-n3-aligned-labor-baseline-20261123/BASE_SQ_UNCHANGED/Component_Initialization.json"
        grid = git(repo, "cat-file", "blob", f"{grid_pin}:{loc}")
        self.inputs[loc] = dict(commit=grid_pin, bytes=len(grid), sha256=digest(grid))
        (fixed / "Grid.json").write_bytes(packed(json.loads(grid)["household"]))
        self.household = read(fixed / "Settings.json")["main"]["AC01_AC07"]
        self.supply = read(fixed / "Scenarios.json")["fixed"]
        self.capital = read(fixed / "Parameters.json")
        self.frames = json.loads(self.blob("frames", "Code/Frames_Settings.json"))
        self.vat = csv_rows(self.blob("audit_F", "Results/F_Transmission_Annual.csv"))
        source = self.blob("audit_F", "Code/Recovery_Funding.py").decode()
        namespace = {}
        exec(source[source.index("def schedule_funded"):source.index("\n\nOPT =")], namespace)
        self.funded = namespace["schedule_funded"]
        sys.path.insert(0, str(fixed))
        from Stage import stage
        from Household import hook
        risk_ns = {"__file__": str(fixed / "Run.py"), "__name__": "fixed_risk"}
        exec((fixed / "Run.py").read_text(), risk_ns)
        self.blob_risk_series = risk_ns["series"]
        stage(fixed)
        worker = fixed / "Run.py"
        source = worker.read_text()
        start = source.index("def series(case, background):")
        end = source.index("def install(risk):", start)
        source = source[:start] + source[end:]
        worker.write_text(source)
        household = fixed / "Household.py"
        with household.open("a") as stream:
            stream.write("""
from VAT import common_investment
base_common = common
def common(src, factor, adjust):
    return common_investment(base_common(src, factor, adjust), options(), hook)
""")
        # Import under a separate name because this entry point is also Run.py.
        import importlib.util
        spec = importlib.util.spec_from_file_location("fixed_worker", worker)
        self.worker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.worker)
        self.worker.stage(repo, root)
        git(repo, "worktree", "add", "--detach", str(root / "tree"), grid_pin)
        import C4_Fiscal
        import C5
        from Fiscal_Overlay import simulate
        self.fiscal, self.c5, self.simulate = C4_Fiscal, C5, simulate
        self.worker_path = worker
        fiscal = Path(C4_Fiscal.__file__).read_text()
        fiscal = fiscal[fiscal.index("def integrate("):fiscal.index("def finish(")]
        fiscal = hook(
            fiscal, '("SQ", "F", "N3") if mode == "OFF" else ("N3",)', '("SQ", "F", "N3") if target is None else (target,)')
        fiscal = hook(fiscal, "                    ns.update(read_macros=read_macros, apply_policy=apply_policy)", """
                    def book(rt, amounts, scope, year, c):
                        entries = apply_policy(rt, amounts, scope, year, c)
                        if scope != "CENTRAL" or c not in conds:
                            return entries
                        macro = dataset[c, year, policy]
                        public = ledger[year - 2026]["public_reconstruction_real_trn"] * macro["nominal"] / macro["real"]
                        if not public:
                            return entries
                        matches = [e for e in entries if e.category == "capital_formation" and e.side == "out"]
                        if len(matches) != 1:
                            raise ValueError("Central capital formation is ambiguous")
                        return rt.build_ledger(replace(e, amount=e.amount + public) if e is matches[0] else e for e in entries)

                    ns.update(read_macros=read_macros, apply_policy=book)""")
        git(repo, "worktree", "add", "--detach", str(root / "fiscal-input"), C4_Fiscal.M20)
        fiscal = hook(fiscal, 'worktree = out / "fiscal-tree"', 'worktree = fiscal_input')
        fiscal = hook(fiscal, 'git(repo, "worktree", "add", "--detach", str(worktree), M20)', 'pass')
        fiscal = hook(fiscal, 'git(repo, "worktree", "remove", "--force", str(worktree))', 'pass')
        self.fiscal_code = compile(fiscal, "fixed GFS with public capital formation", "exec")
        self.signatures = [digest(packed([self.inputs, code, sys.version])) for code in (
            digest(Path(__file__).read_bytes()),
            # Stage A evaluator is byte-identical apart from checkpoint lookup.
            # Reuse its exact-option results across the orchestration correction.
            "806766e6611b7a4b22b54e1e94112714e27e7d15b241fc4e6937725e719276e5",
            "73448e562f3c68f66f72db04caeb84281105637c6e690b56c9f1a620ac6618f0",
        )]

    def evaluate(self, condition, path, target, options):
        stamps = [digest(packed([signature, condition, path, target, options])) for signature in self.signatures]
        marker = self.checkpoint / (stamps[0] + ".json")
        for stamp in stamps:
            source = self.checkpoint / (stamp + ".json")
            if source.exists():
                saved = read(source)
                if digest(packed(saved["payload"])) == saved["sha256"]:
                    return saved["payload"]
        with tempfile.TemporaryDirectory(dir=self.root) as folder:
            work = Path(folder)
            for name in ("support", "draft", "tree"):
                (work / name).symlink_to(self.root / name, target_is_directory=True)
            with tempfile.NamedTemporaryFile(dir=self.root, suffix=".log") as log:
                cmd = [sys.executable, "-B", str(self.worker_path), "--macro", str(work),
                       condition, path, options["case"], json.dumps(options)]
                result = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT)
                if result.returncode:
                    raise RuntimeError(Path(log.name).read_text()[-12000:])
            trace = work / "traces/COMMON_05" / f"{condition}_{path}"
            sq, parity, n3 = read(trace / "common_n3.json")
            f = read(trace / "f/F_Runtime_Trace.json")["years"]
            cells = read(trace / "C4_Fiscal_Trace.json")["cells"]
            factor = read(trace / "C41_Index.json")["factor"]
            f_rows = read(trace / "f.json")[0]
            c5_config = read(self.root / "support/C5_Config.json")
            c5_config.update(conditions=[condition], paths=[path])
            c5_config.update({k: v for k, v in options["supply_parameters"].items() if k == "capacity_absorption"})
            c5 = list(self.c5.trace_rows(c5_config, trace.parent))
            annual = []
            def collect(repo, dest, rows, verification, comparison, config):
                annual.extend(rows)
            ns = dict(vars(self.fiscal), MODES=("COMMON_05",), target=target, finish=collect,
                      replace=replace, ledger=options["capital"], fiscal_input=self.root/"fiscal-input")
            exec(self.fiscal_code, ns)
            ns["integrate"](self.repo, work, dict(conditions=[condition], paths=[path], reference_path=None))
            gfs, traces = {}, {}
            for policy in (POLICIES if target is None else (target,)):
                gfs[policy] = [r for r in csv_rows((work / "gfs" / f"{path}_COMMON_05_{policy}/Annual.csv").read_bytes())
                               if r["condition"] == condition]
                series = {"SQ": sq, "F": f, "N3": n3}[policy]
                traces[policy] = []
                for i, r in enumerate(series):
                    native = cells[i * 29:(i + 1) * 29] if policy == "N3" else []
                    s, t = sq[i], parity[i]
                    hh = {"SQ": s["macro_row"]["c42_household"], "F": f[i]["hh_trace"],
                          "N3": n3[i]["c42_household"]}[policy]
                    traces[policy].append(dict(year=r["year"], hh=hh, native=native, factor=factor[i],
                         pop=s["demography"]["population"] if policy == "SQ" else f_rows[i]["population"] if policy == "F" else None,
                         coreD=r["coreD"] if policy != "N3" else s["coreD"], anchor=sq[0]["coreD"],
                         core=s["coreY"] if policy == "SQ" else r["coreY"] if policy == "F" else t["coreY"],
                         supply=s["supply"] if policy == "SQ" else r["supply"] if policy == "F" else r["supply_real_trn"],
                         capital_policy_stock=r.get("K") if policy != "N3" else
                         r["capital_total_real_proxy_trn"]-t["macro_row"]["capital_total_real_trn"]+t["K"],
                         C=s["C"] if policy == "SQ" else r["C"] if policy == "F" else s["C"]+r["GDP_C_difference_trn"],
                         I=s["I"] if policy == "SQ" else r["I"] if policy == "F" else s["I"]+r["GDP_I_difference_trn"]))
            anchor = [{"Y": r["Y"], "coreY": r["coreY"]} for r in read(work / "traces/OFF" / f"{condition}_{path}/common_n3.json")[0]]
            payload = dict(annual=annual, c5=c5, gfs=gfs, traces=traces, anchor=anchor,
                sq_anchor=[dict(core=r["coreY"], supply=r["supply"], C=r["C"], I=r["I"]) for r in sq])
        data = packed(dict(payload=payload, sha256=digest(packed(payload))))
        with tempfile.NamedTemporaryFile(dir=self.checkpoint, delete=False) as stream:
            stream.write(data)
        Path(stream.name).replace(marker)
        return payload

    def options(self, condition, path, risk, mode, anchor=None):
        from Capital import apply_options, schedule
        raw = self.blob_risk_series
        options = apply_options(risk, anchor, raw, self.capital)
        if "capital" not in options:
            options["capital"] = schedule(risk, self.capital, options)
        vat = [r for r in self.vat if r["path"] == f"{condition}_{path}"]
        if [int(r["year"]) for r in vat] != YEARS:
            raise ValueError("VAT residual coverage")
        options["household"] = dict(self.household if mode["household"] else {},
             vat_investment_share=mode["vat"], fixed_residual=[float(r["business_benefit_not_traced"]) for r in vat])
        options["supply_parameters"] = mode["supply"]
        return options

    def frame(self, mode, gdp, backlog):
        name = mode["frame"]
        if name == "CAPOFF":
            return math.inf
        if name == "OFF_FIXED":
            return self.frames["cap_nominal_trn"] * mode["multiplier"]
        if name == "REGIME":
            name = "REF_FY21" if backlog > 1e-9 else "REF_FY19"
        ratio = self.frames["k0_gdp_link"] if name == "GDP_LINK" else self.frames["ref_pct_gdp"][name] / 100
        return ratio * gdp * mode["multiplier"]

    def accounts(self, payload, policy, mode, reference_backlog):
        base = {}
        for row in payload["gfs"][policy]:
            base.setdefault(row["scope"], []).append(row)
        result = {}
        for scope in SCOPES[:3]:
            rows = sorted(base[scope], key=lambda r: int(r["year"]))
            if [int(r["year"]) for r in rows] != YEARS:
                raise ValueError(("GFS coverage", policy, scope))
            first = rows[0]
            debt, assets = (float(first[k]) for k in ("conditional_opening_debt", "conditional_opening_assets"))
            variants = dict(OFF=None, REDEEM=1., ASSETS=0., SPLIT=.5)
            share = variants[mode["surplus"]] if scope == "CENTRAL" else None
            shift = mode["rate"] if scope == "CENTRAL" else 0.
            scope_rows = []
            for i, row in enumerate(rows):
                get = lambda k: float(row[k])
                cap = self.frame(mode, get("nominal_gdp"), reference_backlog[max(i-1, 0)]) if scope == "CENTRAL" else get("conditional_new_issuance_cap")
                # Stock/flow and disposition are the pinned fiscal overlay, applied
                # one year at a time so that the cap can follow the annual frame.
                fixed_debt, fixed_assets = get("conditional_opening_debt"), get("conditional_opening_assets")
                r = get("conditional_interest_paid") / fixed_debt if fixed_debt else 0.
                y = get("conditional_interest_received") / fixed_assets if fixed_assets else 0.
                balance = get("conditional_balance")
                year = int(row["year"])
                step = self.simulate([year], [balance], [get("conditional_opening_debt")],
                    [get("conditional_opening_assets")], [get("conditional_debt")], debt, assets,
                    r, y, cap, dict(s=share, excess=True, dyn=True, shift=shift, order="ASSETS_FIRST"),
                    a_floor=float(first["conditional_opening_assets"]))[0]
                paid, received = (r + shift) * debt, y * assets
                residual = balance - (get("pb") - get("conditional_interest_paid") + get("conditional_interest_received"))
                close(step["balance"], get("pb") - paid + received + residual, "opening-interest bridge", 2e-7)
                close(step["debt_close"], debt + step["net_financing"], "debt stock flow")
                close(step["assets_close"], assets + step["asset_acquisition"] - step["asset_drawdown"], "asset stock flow")
                step.update(scope=scope, pb=get("pb"), primary_revenue=get("primary_revenue"),
                     primary_expenditure=get("primary_expenditure"), interest_paid=paid, interest_received=received,
                     frame_cap_nominal=cap if math.isfinite(cap) else None,
                     uncovered_need=max(0., -step["unallocated_cash"]),
                     need=max(0., -step["balance"]), tax=sum(get(k) for k in self.fiscal.TAXES))
                debt, assets = step["debt_close"], step["assets_close"]
                scope_rows.append(step)
            result[scope] = scope_rows
        result[SCOPES[-1]] = []
        for i, row in enumerate(sorted(base[SCOPES[-1]], key=lambda r: int(r["year"]))):
            cum = {k: sum(result[s][i][k] for s in SCOPES[:3]) for k in
                   ("debt_open", "debt_close", "assets_open", "assets_close", "net_issuance", "net_redemption",
                    "net_debt", "net_financing", "asset_acquisition", "asset_drawdown", "balance",
                    "unallocated_cash", "interest_paid", "interest_received", "uncovered_need", "need")}
            result[SCOPES[-1]].append(dict(cum, year=int(row["year"]), scope=SCOPES[-1],
                pb=float(row["pb"]), primary_revenue=float(row["primary_revenue"]),
                primary_expenditure=float(row["primary_expenditure"]),
                tax=sum(float(row[k]) for k in self.fiscal.TAXES), frame_cap_nominal=None))
        return result

    def run_group(self, item):
        label, condition, path, risk, mode = item
        background_options = self.options(condition, path, "BACKGROUND", mode)
        background = self.evaluate(condition, path, None, background_options)
        physical_options = self.options(condition, path, risk, mode, background["anchor"])
        fixed = physical_options["capital"]
        backlog = [r["backlog_real_trn"] for r in fixed]
        answer = {}
        for policy in POLICIES:
            options = physical_options
            bg_account = self.accounts(background, policy, mode, [0.]*30)
            if risk in ("BACKGROUND", "NONE"):
                evaluated = background if risk == "BACKGROUND" else self.evaluate(condition, path, None, options)
                answer[policy] = (evaluated, self.accounts(evaluated, policy, mode, [0.]*30), fixed, [0.]*30, 0, True)
                continue
            current = self.evaluate(condition, path, None, options)
            acct = self.accounts(current, policy, mode, backlog)
            if mode["frame"] == "CAPOFF":
                answer[policy] = (current, acct, fixed, [None]*30, 0, True)
                continue
            bg = [r for r in background["annual"] if r["policy"] == policy]
            def rooms(payload, act):
                annual = [r for r in payload["annual"] if r["policy"] == policy]
                central, bg_central = act["CENTRAL"], bg_account["CENTRAL"]
                values, deflators = [], []
                prior = lambda i: max(0, i-1)
                for i, now in enumerate(annual):
                    j = prior(i)
                    lag = mode["timing"] == "LAG"
                    cap = self.frame(mode, bg[j]["nominal_gdp_trn"] if lag else now["nominal_gdp_trn"], backlog[j])
                    demand = max(0., central[j]["need"] - (options["capital"][j]["public_reconstruction_real_trn"] *
                                 annual[j]["nominal_gdp_trn"] / annual[j]["real_gdp_trn"]))
                    drag = max(0., demand - bg_central[j]["need"]) if mode["room"] == "R2" else 0.
                    values.append(max(0., cap-bg_central[j]["need"]-drag))
                    anchor = bg[j] if lag else now
                    deflators.append(anchor["nominal_gdp_trn"]/anchor["real_gdp_trn"])
                return values, deflators

            last_ledger = fixed
            work_residual = 0.
            for iteration in range(1, self.frames["iterate_max"] + 1):
                room, deflator = rooms(current, acct)
                p = self.capital
                budget = [r/d for r, d in zip(room, deflator)]
                reserve = 0.
                if iteration == self.frames["iterate_max"] and mode["timing"] == "ITERATE":
                    # Use twice the previous work residual as a numerical
                    # allowance on the final trial. It is not a fiscal rule.
                    reserve = 2*work_residual*p["cost_per_repair"]*p["public_share"] + 1e-9
                    budget = [max(0., r-reserve) for r in budget]
                fit = self.funded(risk, self.capital, options, budget)
                # Preserve breakdowns from the same physical ledger conventions.
                for i, row in enumerate(fit):
                    row.update(damage_tw_real_trn=fixed[i]["damage_tw_real_trn"],
                               damage_na_real_trn=(max(0.,row["capital_open_real_trn"]*(1-p["depreciation"])) * p["damage"]["na"]
                                                  if fixed[i]["damage_na_real_trn"] else 0.),
                               imported_real_trn=row["work_units"]*p["cost_per_repair"]*p["import_share"])
                    row["displaced_real_trn"] = (row["public_reconstruction_real_trn"] + row["private_reconstruction_real_trn"] -
                                                row["imported_real_trn"] - row["reconstruction_net_demand_real_trn"])
                    close(row["backlog_open_real_trn"] + row["damage_tw_real_trn"] + row["damage_na_real_trn"] -
                          row["repairs_real_trn"], row["backlog_real_trn"], "recovery backlog")
                channels = ("supply_share", "reconstruction_net_demand_real_trn", "public_reconstruction_real_trn")
                unchanged = all(all(a[k] == b[k] for k in channels)
                                for a,b in zip(options["capital"], fit, strict=True))
                options = dict(options, capital=fit)
                if not unchanged:
                    current = self.evaluate(condition, path, policy, options)
                    acct = self.accounts(current, policy, mode, backlog)
                updated, updated_deflator = rooms(current, acct)
                effective = [min(r["need_work"], r["physical_limit"], n/d/(p["cost_per_repair"]*p["public_share"]))
                             for r, n, d in zip(fit, updated, updated_deflator)]
                work_residual = max(abs(a-r["work_units"]) for a,r in zip(effective,fit,strict=True))
                converged = all(abs(a-r["work_units"]) < 1e-9 and
                                r["public_reconstruction_real_trn"]*d <= limit+1e-9
                                for a,r,d,limit in zip(effective,fit,updated_deflator,updated,strict=True))
                last_ledger = fit
                if mode["timing"] == "LAG" or converged:
                    break
            checked_rooms = room if mode["timing"] == "LAG" else updated
            last_ledger = [dict(r, final_iteration_numerical_allowance_real_trn=reserve) for r in last_ledger]
            answer[policy] = (current, acct, last_ledger, checked_rooms, iteration, converged or mode["timing"] == "LAG")
        return item, answer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--stage", choices=("A", "B", "smoke"), default="B")
    parser.add_argument("--parallel", type=int, choices=(1, 2), default=2)
    args = parser.parse_args()
    repo, scratch, output = (p.resolve() for p in (args.repo, args.scratch, args.output))
    output.mkdir(parents=True)
    scratch.mkdir(parents=True, exist_ok=True)
    checkpoint = scratch / "checkpoints"
    checkpoint.mkdir(exist_ok=True)
    config = read(HERE / "Settings.json")
    default = config["candidate"]
    jobs = [(label, c, p, r, dict(default, **changes))
            for label, changes in config["stages"][args.stage].items()
            for c, p in (config["paths"] if label == "candidate" and args.stage == "B" else config["paths"][:1])
            for r in (config["risks"] if label == "candidate" and args.stage == "B" else
                      ["NONE"] if label == "c43_replay" else ["BACKGROUND"] if args.stage == "smoke" else ["BACKGROUND", "COMPOUND"])]
    stop = Event()
    def beat():
        while not stop.wait(20):
            print("heartbeat: integrated macro/fiscal workers active", flush=True)
    thread = Thread(target=beat, daemon=True)
    thread.start()
    try:
        with tempfile.TemporaryDirectory(dir=scratch) as folder:
            root = Path(folder)
            try:
                model = Model(repo, root, checkpoint)
                if args.stage == "smoke":
                    print(model.run_group(jobs[0])[1]["SQ"][0]["annual"][0], flush=True)
                else:
                    from Export import publish
                    def run(job):
                        result = model.run_group(job)
                        print("completed", *job[:4], flush=True)
                        return result
                    with ThreadPoolExecutor(max_workers=args.parallel) as pool:
                        backgrounds = list(pool.map(run, [j for j in jobs if j[3] in ("BACKGROUND", "NONE")]))
                        crises = list(pool.map(run, [j for j in jobs if j[3] not in ("BACKGROUND", "NONE")]))
                    results = backgrounds + crises
                    publish(model, config, results, output, args.stage)
            finally:
                if (root / "tree").exists():
                    git(repo, "worktree", "remove", "--force", str(root / "tree"))
                if (root / "fiscal-input").exists():
                    git(repo, "worktree", "remove", "--force", str(root / "fiscal-input"))
    finally:
        stop.set()
        thread.join()


if __name__ == "__main__":
    sys.modules["Integrated"] = sys.modules["__main__"]
    main()


class PublicExecutionModel(Model):
    """Explicit entry for a caller supplying a verified public asset contract."""
    def __init__(self, repo, root, checkpoint, *, asset_root, manifest_path, manifest_sha256):
        from hashlib import sha256
        raw = manifest_path.read_bytes()
        if sha256(raw).hexdigest() != manifest_sha256:
            raise ValueError("Public release manifest digest differs")
        manifest = json.loads(raw)
        if manifest["engine"] != "d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74":
            raise ValueError("Public release engine differs")
        checked = {}
        asset_root = asset_root.resolve(strict=True)
        for name, entry in manifest["files"].items():
            path = (asset_root / name).resolve(strict=True)
            if not path.is_relative_to(asset_root) or not path.is_file():
                raise ValueError("Invalid public asset path")
            data = path.read_bytes()
            actual = {"bytes": len(data), "sha256": sha256(data).hexdigest()}
            if actual != entry:
                raise ValueError("Public asset integrity failure: " + name)
            checked[name] = actual
        if not checked:
            raise ValueError("Public release has no assets")
        self.public_execution_evidence = checked
        super().__init__(repo, root, checkpoint)

    def collect_development_evidence(self):
        # The explicit public entry records only the release assets it verified.
        if not self.public_execution_evidence:
            raise ValueError("Missing public release evidence")

