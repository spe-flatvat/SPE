"""Common nonlabour-growth sensitivity runner (NON-CANONICAL investigation run; M20 baseline untouched).
Runs the fixed F / SQ / N3 macro runtimes of the M20 dynamics stage (586cceb2) with a common nonlabour growth path.
usage: python3 Sens_Run.py --root FIXED_TREE_6ffd83bb --outdir OUT --draftsrc DRAFT_FILE [--only COND:PATH]
"""
import argparse, json, math, subprocess, sys, time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
YEARS = list(range(2026, 2056))
DRAFT = "handoff/claude-n3-model-draft-20261121/SPE_N3_Medical_On_CommonSQ_Draft_DRAFT_20261121.py"
EVENTS = [(2027, "conflict", .05), (2031, "earthquake", .03)] + \
         [(y, "disaster", .01) for y in range(2029, 2056, 3)] + [(y, "climate", .005) for y in range(2028, 2056, 2)]


def growth_path(name):
    """Nonlabour growth for the transition into year 2026+i (index 0 unused, set to the same first value)."""
    def g(y):
        if name == "BASE_1PCT": return .01
        if name == "DECLINE_1_06_03": return .01 if y <= 2034 else .006 if y <= 2044 else .003
        if name == "STAGNATION_0": return 0.
        if name == "NEGATIVE_M05": return -.005
        raise KeyError(name)
    return [g(y) for y in YEARS]


def risk_factors():
    """Recovering risk factors of condition C (conflict/earthquake 5-year linear recovery, others 1 year), as in Run.py of 586cceb2."""
    out = []
    for y in YEARS:
        pieces = []
        for start, ev, loss in EVENTS:
            if start > y: continue
            dur = 5 if ev in ("conflict", "earthquake") else 1
            pieces.append(1 - loss * max(0., 1 - (y - start) / dur))
        out.append(math.prod(pieces))
    return out


def prices_P2():
    d0 = 600 / 580
    seq = [d0]
    for y in YEARS[1:]:
        seq.append(seq[-1] * (1.07 if y == 2027 else 1.02))
    return seq


def worker(a):
    sys.path.insert(0, str(HERE))
    import Runtime_Sens as R
    cfg = json.loads(a.input.read_text())
    root, out = a.root.resolve(), a.outdir
    out.mkdir(parents=True, exist_ok=True)
    mode = cfg["cond"]
    prices = cfg["prices"] if mode == "C" else None
    if a.worker == "f":
        data = R.run_f(root, out / "f", cfg["factors"], prices, False, cfg["growth"], mode)
        (out / "f.json").write_text(json.dumps(data))
    else:
        capture, sq, native = R.run_common(root, out / "capture", a.draft, cfg["factors"], prices, cfg["growth"], mode)
        sq_rows = [r for r in capture["records"] if r["case"] == sq]
        nat_rows = [r for r in capture["records"] if r["case"] == native]
        p_n3 = prices if mode == "C" else [r["coreD"] for r in sq_rows]
        n3 = R.run_n3(root, out / "n3", capture, sq, native, p_n3, mode)
        (out / "common_n3.json").write_text(json.dumps([sq_rows, nat_rows, *n3]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--outdir", type=Path, required=True)
    ap.add_argument("--draft", type=Path)
    ap.add_argument("--worker")
    ap.add_argument("--input", type=Path)
    ap.add_argument("--only")
    ap.add_argument("--draftsrc", type=Path)
    a = ap.parse_args()
    if a.worker:
        return worker(a)
    paths = ["BASE_1PCT", "DECLINE_1_06_03", "STAGNATION_0", "NEGATIVE_M05"]
    jobs = [(c, p) for c in ("A", "C") for p in paths]
    if a.only: jobs = [tuple(a.only.split(":"))]
    draft = a.outdir / "_draft"
    (draft / DRAFT).parent.mkdir(parents=True, exist_ok=True)
    (draft / DRAFT).write_bytes(a.draftsrc.read_bytes())
    for cond, name in jobs:
        job = a.outdir / f"{cond}_{name}"
        job.mkdir(parents=True, exist_ok=True)
        cfg = job / "Inputs.json"
        cfg.write_text(json.dumps(dict(cond=cond, name=name, growth=growth_path(name), factors=risk_factors(), prices=prices_P2())))
        for w in ("f", "common_n3"):
            t = time.time()
            subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", w, "--root", str(a.root),
                            "--outdir", str(job), "--input", str(cfg), "--draft", str(draft)], check=True)
            print(cond, name, w, round(time.time() - t, 1), "s", flush=True)


if __name__ == "__main__":
    main()
