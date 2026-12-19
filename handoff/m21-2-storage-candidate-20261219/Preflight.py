#!/usr/bin/env python3
"""Check storage layout, stage both launchers, and verify existing HTML datasets."""
import argparse
import base64
from collections import Counter
import csv
import gzip
import hashlib
import importlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent
OFF = "2812582f56f0e9e2cf564cf3c00732934c14c6db"
ON = "4305016a334931046fbdf53a4e77c7fc1b417581"
B11 = "f27714111eef85defac5b4d70aa8950ed2642849"


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def check(repo, worktree):
    sys.dont_write_bytecode = True

    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args])

    storage = rows(ROOT / "Storage_Manifest.csv")
    indexed = subprocess.check_output(["git", "-C", str(worktree), "ls-files", "-z"]).decode().split("\0")[:-1]
    dirty = subprocess.check_output(["git", "-C", str(worktree), "status", "--porcelain=v1",
                                     "-z", "--untracked-files=all"]).decode().split("\0")[:-1]
    assert len(indexed) == 151 and set(dirty) == {"?? " + r["main_path"] for r in storage}
    for r in storage:
        p = worktree / r["main_path"]
        data = p.read_bytes()
        assert len(data) == int(r["bytes"]) and hashlib.sha256(data).hexdigest() == r["sha256"]
        assert bool(p.stat().st_mode & 0o111) == (r["git_mode"] == "100755")
        if p.suffix == ".py" or p.name == "git":
            compile(data, str(p), "exec")
    print("main check: 151 tracked files unchanged (13 M20); 185 additions with original modes and bytes")
    print("Python", sys.version.split()[0], {n: importlib.metadata.version(n) for n in ("numpy", "pandas", "playwright")})
    engine = worktree / "engine/rp024/b11-4-engine"
    sys.path.insert(0, str(engine))
    import Run
    import Fetch
    import Analyze
    import Integrate
    import UI
    records = rows(ROOT / "Retrieval_Results.csv")
    dirs = {pin: next(r["source_path"].rsplit("/", 1)[0] for r in storage
                      if r["source_commit"] == pin and r["source_path"].endswith("/Manifest.csv"))
            for pin in (OFF, ON)}
    paths = {r["source_path"]: worktree / r["main_path"] for r in storage}
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        cache = scratch / "cache"
        for r in records:
            pin, name = r["source_commit"], r["source_path"]
            local = cache / pin / name
            local.parent.mkdir(parents=True, exist_ok=True)
            data = git("cat-file", "blob", pin + ":" + name)
            assert len(data) == int(r["actual_bytes"]) and hashlib.sha256(data).hexdigest() == r["actual_sha256"]
            local.write_bytes(data)
        Fetch.prepare(cache)
        fixed = (cache / B11 / next(r["source_path"] for r in records if r["source_commit"] == B11
                                    and r["source_path"].endswith("/ON_Patches.json"))).parent
        manifest_name = fixed.relative_to(cache / B11).as_posix() + "/Manifest.csv"
        (fixed / "Manifest.csv").write_bytes(git("cat-file", "blob", B11 + ":" + manifest_name))
        data = (fixed / "Manifest.csv").read_bytes()
        print("additional fixed B12-11 Manifest", B11, manifest_name, len(data), hashlib.sha256(data).hexdigest())
        off = cache / OFF / dirs[OFF]
        on = cache / ON / dirs[ON]
        for name in ("Run_Full.py", "Manifest.csv", "Comparison_Standalone.html", "Annual.csv"):
            assert (off / name).is_file()
        original_off = paths[dirs[OFF] + "/Run_Full.py"]
        original_on = paths[dirs[ON] + "/Run_Financing.py"]
        launches = []
        def capture(argv, *, stdout, stderr, env):
            entry = Path(argv[2])
            compile(entry.read_bytes(), str(entry), "exec")
            mode = argv[argv.index("--mode") + 1]
            if mode == "ON":
                assert entry.read_bytes() == paths[dirs[ON] + "/Native_Entry.py"].read_bytes()
            pin, folder = Fetch.PINS["b104"]
            ref = f"{pin}:handoff/{folder}/Finance.py"
            actual = subprocess.check_output([str(engine / "git"), "cat-file", "blob", ref], env=env)
            assert actual == git("cat-file", "blob", ref)
            launches.append((mode, argv[argv.index("--path") + 1]))
            return SimpleNamespace(returncode=0)
        common = ["--engine", str(engine), "--cache", str(cache), "--fixed", str(fixed),
                  "--trees", str(scratch / "trees"), "--route", "A_NEGATIVE_M05"]
        for mode, entry in (("OFF", original_off), ("ON", original_on)):
            importlib.reload(Run)
            Run.subprocess = SimpleNamespace(run=capture, STDOUT=subprocess.STDOUT)
            sys.argv = [str(entry), *common, "--work", str(scratch / mode)]
            if mode == "ON":
                sys.argv += ["--b1212", str(off)]
            try:
                runpy.run_path(str(entry), run_name="__main__")
            except SystemExit as e:
                assert e.code in (None, 0), e.code
        assert launches == [("OFF", "A_NEGATIVE_M05"), ("ON", "A_NEGATIVE_M05")]
        print("OFF/ON: real launcher imports, Manifest checks, dynamic entry generation/compilation, fixed Git shim read; native solver intercepted")
        for pin in ("6ffd83bb2ce4944ea59690b63e93aca1f6826c40", "235d6e78e4c57d5335a26d8abe0da9429b3462a8"):
            print("fixed worktree input", pin, len(git("ls-tree", "-r", "--name-only", pin).splitlines()), "paths")
        peace_key = lambda r: (r["condition"], r["path"], r["risk_case"], r["policy"], int(r["year"]))
        data_off = rows(off / "Annual.csv")
        data_on = rows(paths[dirs[ON] + "/Annual_ON.csv"])
        old = {peace_key(r): r for r in data_off}
        new = {peace_key(r): r for r in data_on}
        for dataset in (old, new):
            assert len(dataset) == 1080
            assert Counter(Counter(k[:4] for k in dataset).values()) == {30: 36}
        peace = [key for key in new if key[2] == "BACKGROUND"]
        assert len(peace) == 270 and set(old) == set(new)
        for key in peace:
            assert float(new[key]["real_gdp_trn"]) == float(old[key]["real_gdp_trn"])
            assert float(new[key]["supplemental_issue"]) == 0
        for pin, label, dataset in ((OFF, "B1212", old), (ON, "B1214_ON", new)):
            html = paths[dirs[pin] + "/Comparison_Standalone.html"].read_text()
            packed = re.search(r'id="offline-data" type="application/octet-stream">([^<]+)', html)[1]
            payload = json.loads(gzip.decompress(base64.b64decode(packed)))
            fields = list(json.loads(re.search(r"const fields=(\{[^\n]+\});", html)[1]))
            indices = {name: fields.index(name) + 6 for name in ("real_gdp_trn", "nominal_gdp_trn")}
            count = 0
            for route in payload["series"].values():
                for row in route[label]:
                    fixed_row = dataset[tuple(row[:5])]
                    assert all(math.isclose(float(fixed_row[n]), row[i], rel_tol=1e-12) for n, i in indices.items())
                    count += 1
            assert count == 1080
            print(label, "HTML embedded GDP data 2160 values match fixed annual data")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("worktree", type=Path)
    a = parser.parse_args()
    check(a.repo.resolve(), a.worktree.resolve())
