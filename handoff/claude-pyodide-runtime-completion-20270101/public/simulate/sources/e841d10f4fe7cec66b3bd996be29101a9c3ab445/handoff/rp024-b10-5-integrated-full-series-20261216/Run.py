"""Extend the pinned B10-4 native runner to the missing B9 series."""
import argparse
import csv
import hashlib
from pathlib import Path
import os
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PIN = "c8c7f178a2da278c763b9eda1f7591ce96b7113b"
BASE = "handoff/rp024-b10-4-fiscal-crisis-resilience-20261216"
PATHS = ("A_NEGATIVE_M05", "C_NEGATIVE_M05", "C_BASE_1PCT")


def main(args):
    with TemporaryDirectory() as directory:
        stage = Path(directory)
        manifest = {}
        if args.b104_copy:
            data = (args.b104_copy / "Manifest.csv").read_bytes()
            if hashlib.sha256(data).hexdigest() != "ad136819e9f5aaaab14a60c32649cc8e62c87aaddaf830886db7653a98bc0bf9":
                raise ValueError("B10-4 fixed manifest mismatch")
            manifest = {r["path"]: r["sha256"] for r in csv.DictReader(data.decode().splitlines())}
        for name in ("Run.py", "Finance.py", "Settings.json"):
            if args.b104_copy:
                data = (args.b104_copy / name).read_bytes()
            else:
                data = subprocess.check_output(["git", "-C", str(args.repo), "cat-file", "blob",
                                                f"{PIN}:{BASE}/{name}"])
            if manifest and hashlib.sha256(data).hexdigest() != manifest[name]:
                raise ValueError(f"B10-4 fixed asset mismatch: {name}")
            (stage / name).write_bytes(data)
        entry = stage / "Run.py"
        code = entry.read_text()
        anchor = '        runmode=__import__("os").environ["SPE_B104_MODE"]'
        if code.count(anchor) != 1:
            raise ValueError("Fixed job selector mismatch")
        family, path = args.path.split("_", 1)
        risk = "risk in ('TAIWAN','NANKAI')" if args.path == "C_NEGATIVE_M05" else "risk != 'BACKGROUND'"
        if family == "A":
            risk = "True" if args.mode == "OFF" else "risk != 'BACKGROUND'"
        if args.vat_off:
            risk = "risk == 'BACKGROUND'"
        selection = f'p == {path!r} and ({risk})'
        replacement = f'''        source=replace(source,"if risk == 'BACKGROUND' or (p == 'NEGATIVE_M05' and risk == 'COMPOUND')",
                       "if " + {selection!r})
''' + anchor
        code = code.replace(anchor, replacement)
        code = code.replace("job[3] == 'COMPOUND'", "job[3] != 'BACKGROUND'")
        path_selector = 'if c=={family!r} and p=={os.environ["SPE_B105_PATH"]!r}]' 
        customize = [f"        source=source.replace('if c=={{family!r}}]', {path_selector!r})"]
        if args.vat_off:
            target = "                group = model.run_group(job)"
            addition = r'                job=(*job[:4],dict(job[4],vat=0.0))\n' + target
            code = code.replace("                + pre)", f"                + {addition!r})")
        if family == "A":
            customize.append("""        source=patch(source,'args.out.resolve(), "C")','args.out.resolve(), "A")')""")
        code = code.replace("        entry.write_text(source)", "\n".join([*customize, "        entry.write_text(source)"]))
        entry.write_text(code)
        command = ["python3", "-B", str(entry), "--repo", str(args.repo.resolve()),
                   "--scratch", str(args.scratch.resolve()), "--out", str(args.out.resolve()),
                   "--mode", args.mode]
        if args.b103_copy:
            command.extend(("--fixed-copy",str(args.b103_copy.resolve())))
        subprocess.run(command, check=True, env=dict(os.environ, SPE_B105_PATH=path))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("repo", "scratch", "out", "b103-copy", "b104-copy"):
        parser.add_argument("--"+name,type=Path,required=name in ("repo","scratch","out"))
    parser.add_argument("--path",choices=PATHS,required=True)
    parser.add_argument("--mode",choices=("ON","OFF"),required=True)
    parser.add_argument("--vat-off",action="store_true")
    main(parser.parse_args())
