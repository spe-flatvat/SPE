"""Diagnostic: strength of the GDP-gap -> household income feedback (parameter income_feedback, pinned 0.08).
Does NOT modify the pinned runner or fixed inputs. Loads Run.py (commit 9b687e8c) unchanged, builds the Model, then in the *temporary* work copy
extends the table of household overrides in Household.py by two keys ("fb" -> income_feedback, "wgap" -> wage_gap_elasticity), and runs one group
with options["household"] = pinned AC01_AC07 + {fb:..., wgap:...}. fb=pinned value reproduces the candidate (checked by the caller).
Usage: python3 -B Diag_IncomeFeedback.py RUN_PY REPO SCRATCH OUT_JSON CONDITION PATH RISK FB [WGAP]
"""
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

RUN, REPO, SCR, OUT, COND, PATH, RISK, FB = sys.argv[1:9]
WGAP = sys.argv[9] if len(sys.argv) > 9 else None
spec = importlib.util.spec_from_file_location("Integrated", RUN)
mod = importlib.util.module_from_spec(spec)
sys.modules["Integrated"] = mod
spec.loader.exec_module(mod)
Model = mod.Model
scratch = Path(SCR)
scratch.mkdir(parents=True, exist_ok=True)
(scratch / "checkpoints").mkdir(exist_ok=True)
config = mod.read(Path(RUN).parent / "Settings.json")
mode = dict(config["candidate"], **config["stages"]["B"]["candidate"])
OLD = 'table={"mpc":"generic_mpc","dom":"domestic_share","lam":"lambda_C"}'
NEW = 'table={"mpc":"generic_mpc","dom":"domestic_share","lam":"lambda_C","fb":"income_feedback","wgap":"wage_gap_elasticity"}'
with tempfile.TemporaryDirectory(dir=scratch) as folder:
    root = Path(folder)
    try:
        model = Model(Path(REPO), root, scratch / "checkpoints")
        patched = 0
        for f in root.rglob("Household.py"):
            if f.is_symlink() or "tree" in f.parts[len(root.parts):] or "fiscal-input" in f.parts[len(root.parts):]:
                continue
            t = f.read_text()
            if OLD in t:
                f.write_text(t.replace(OLD, NEW))
                patched += 1
        assert patched >= 1, "Household.py override table not found"
        extra = dict(fb=float(FB))
        if WGAP is not None:
            extra["wgap"] = float(WGAP)
        model.household = dict(model.household, **extra)
        item, answer = model.run_group(("candidate", COND, PATH, RISK, mode))
        res = dict(condition=COND, path=PATH, risk=RISK, fb=float(FB), wgap=None if WGAP is None else float(WGAP), patched_files=patched,
                   policies={})
        for pol, (cur, acct, ledger, rooms, iters, conv) in answer.items():
            ann = [a for a in cur["annual"] if a["policy"] == pol]
            res["policies"][pol] = dict(iterations=iters, converged=conv,
                real_gdp=[a["real_gdp_trn"] for a in ann], nominal_gdp=[a["nominal_gdp_trn"] for a in ann],
                tax=[a.get("tax_revenue_trn") for a in ann])
        Path(OUT).write_text(json.dumps(res))
        print("done", COND, PATH, RISK, FB, WGAP, {p: v["converged"] for p, v in res["policies"].items()}, flush=True)
    finally:
        for w in ("tree", "fiscal-input"):
            if (root / w).exists():
                mod.git(Path(REPO), "worktree", "remove", "--force", str(root / w))
