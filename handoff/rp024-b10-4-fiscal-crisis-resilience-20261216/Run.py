"""Run the fixed B10-3 native entry point with a tagged recovery-finance hook."""
import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BASE = "handoff/rp024-b10-3-price-nominal-real-dynamics-20261216"
SETTINGS = json.loads((HERE / "Settings.json").read_text())
ASSETS = ("Run.py", "Settings.json", "Transmission.py", "Income.py", "Patch.py",
          "Capacity.py", "Price.py", "Resilience.py", "Growth.py", "SQ_Core_Reference.csv")


def patch(source, old, new):
    if source.count(old) != 1:
        raise ValueError(old)
    return source.replace(old, new)


def run(args):
    with TemporaryDirectory() as tmp:
        stage = Path(tmp)
        for name in ASSETS:
            data = ((args.fixed_copy / name).read_bytes() if args.fixed_copy else
                    subprocess.check_output(["git", "-C", str(args.repo), "cat-file", "blob",
                                             f'{SETTINGS["b103_commit"]}:{BASE}/{name}']))
            (stage / name).write_bytes(data)
        # Embed the hook in the staged support module so native workers need no new
        # import path. The fixed revision's modules on disk remain untouched.
        resilience = stage / "Resilience.py"
        source = resilience.read_text()
        source = source.replace("def integrated(source):", "def b103_integrated(source):", 1)
        finance = (HERE / "Finance.py").read_text()
        finance = finance.replace("def integrated(source, replace):", "def b104_integrated(source, replace):")
        finance = finance.replace("        from Finance import funded_patch, draw_limit\\n", "")
        finance = finance.replace('        from Resilience import funded_source\n', '')
        finance = finance.replace('        from Finance import funded_patch, draw_limit\n', '')
        finance = finance.replace('namespace["draw_limit"] = draw_limit',
                                  'from Resilience import draw_limit, funded_patch, funded_source\n        namespace["draw_limit"] = draw_limit')
        # Replace before the legacy hook inserts its own compile step.
        finance = finance.replace('    source = replace(source, \'        self.funded = namespace["schedule_funded"]\',',
            '    source = replace(source, \'        self.funded = namespace["schedule_funded"]\',')
        resilience.write_text(source + "\n" + finance + "\n\ndef integrated(source):\n"
                              "    return b104_integrated(b103_integrated(source), one)\n")
        entry = stage / "Run.py"
        source = entry.read_text()
        anchor = '        job_filter = '
        ix = source.index(anchor)
        source = source[:ix] + '''        runmode=__import__("os").environ["SPE_B104_MODE"]
        if runmode in ("LOW","HIGH"):
            source=replace(source,"if risk == 'BACKGROUND' or (p == 'NEGATIVE_M05' and risk == 'COMPOUND')",
                           "if p == 'NEGATIVE_M05' and risk == 'COMPOUND'")
        if runmode in ("P3","P3OFF"):
            source=replace(source,"if p == 'NEGATIVE_M05' and risk in ('BACKGROUND','COMPOUND')",
                           "if p == 'NEGATIVE_M05' and risk == 'COMPOUND'")
        pre = "                group = model.run_group(job)"
        post = ("                import os, json\\n"
                "                rules=json.loads(os.environ['SPE_B104_RULES'])\\n"
                "                if rules and job[3] == 'COMPOUND':\\n"
                "                    job=(*job[:4],dict(job[4],b104_rules=rules))\\n"
                + pre)
        source=replace(source,'        start=src.index("            pending =")',
                       f'        src=replace(src,{pre!r},{post!r})\\n'
                       '        start=src.index("            pending =")')
''' + source[ix:]
        entry.write_text(source)
        factor = SETTINGS["multipliers"][args.mode]
        rules = {k: SETTINGS[k] for k in ("first_issue_year", "last_issue_year")}
        for name in ("annual_cap_nominal_trn", "total_cap_nominal_trn"):
            rules[name] = SETTINGS[name] * factor
        env = dict(os.environ, SPE_B104_MODE=args.mode,
                   SPE_B104_RULES=json.dumps(rules if factor else None))
        price = "P3" if args.mode.startswith("P3") else "ON"
        subprocess.run(["python3", "-B", str(entry), "--repo", str(args.repo.resolve()),
                        "--scratch", str(args.scratch.resolve()), "--out", str(args.out.resolve()),
                        "--mode", price], env=env, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("repo", "scratch", "out", "fixed-copy"):
        parser.add_argument("--" + name, type=Path, required=name != "fixed-copy")
    parser.add_argument("--mode", choices=SETTINGS["multipliers"], required=True)
    run(parser.parse_args())
