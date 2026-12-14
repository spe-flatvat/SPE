"""Execute two legacy counterfactuals and a rate and a funding diagnostic."""
import argparse
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

PIN = "afa4cfd7c39bb146fc405811a3d964af48404054"
BASE = "handoff/rp024-model-integration-recalculation-20261214"

LEGACY_METHOD = '''
                if risk == "LEGACY_COMPOUND":
                    options = self.worker_legacy_options(options)
'''
LEGACY_HELPER = '''
            def worker_legacy_options(self, options):
                from Sens_Run import EVENTS
                events = {"conflict", "earthquake"}
                # Use the pinned historical event list and its recovery convention.
                active = [(year, kind, loss) for year, kind, loss in EVENTS if kind in events]
                if sorted((year, loss) for year, _, loss in active) != [(2027, .05), (2031, .03)]:
                    raise ValueError(active)
                from math import prod
                options["multipliers"] = [prod(1-loss*(1-(y-start)/5)
                    for start, _, loss in active if 0 <= y-start < 5) for y in range(2026,2056)]
                options["inflation"][1] = .05
                for i in range(1,30):
                    options["prices"][i] = options["prices"][i-1]*(1.02+options["inflation"][i])
                return options
'''

def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(old)
    return source.replace(old, new)

def run(repo, scratch, output):
    scratch.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=scratch) as tmp:
        root = Path(tmp)
        for name in ("Run.py", "Schedule.py", "Settings.json"):
            (root/name).write_bytes(subprocess.check_output(
                ["git","-C",str(repo),"cat-file","blob",f"{PIN}:{BASE}/{name}"]))
        entry = root/"Run.py"
        source = entry.read_text()
        source = replace_once(source, '    source = blob("Run.py").decode()', 
            '    source = blob("Run.py").decode()\n    source = source.replace(\'if risk in ("BACKGROUND", "NONE"):\', \'if risk in ("BACKGROUND", "NONE", "LEGACY_COMPOUND"):\')')
        source = replace_once(source, '                options = super().options(condition, path, risk, mode, anchor)',
            '                options = super().options(condition, path, "BACKGROUND" if risk == "LEGACY_COMPOUND" else risk, mode, anchor)'
            + LEGACY_METHOD.rstrip())
        source = replace_once(source, '        try:\n            model = Model()', LEGACY_HELPER+'\n        try:\n            model = Model()')
        start = source.index('            pending =')
        end = source.index('            def execute(job):',start)
        source = source[:start]+'''            c, p = jobs[0]
            old = dict(fixed["candidate"], schedule=None)
            pending = [
                ("OLD_LEGACY", c, p, "LEGACY_COMPOUND", old),
                ("REVISED_LEGACY", c, p, "LEGACY_COMPOUND", revised),
                ("REVISED_RATE1", c, p, "BACKGROUND", dict(revised, rate=.01)),
                ("REVISED_CAPOFF", c, p, "COMPOUND", dict(revised, frame="CAPOFF")),
            ]
'''+source[end:]
        entry.write_text(source)
        subprocess.run(["python",str(entry),"--repo",str(repo),"--scratch",str(scratch),
                        "--output",str(output),"--representative"], check=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("repo","scratch","output"):
        parser.add_argument("--"+option,type=Path,required=True)
    a = parser.parse_args()
    run(a.repo.resolve(),a.scratch.resolve(),a.output.resolve())
