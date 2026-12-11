"""Collect the current run's exact artifacts and verify them after a Git fetch."""
import argparse
import csv
import hashlib
import io
import itertools
import json
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
KEY = ("scenario", "condition", "path", "risk_case", "policy", "year")
POLICIES = ("SQ", "F", "N3")
SCOPES = ("CENTRAL","LOCAL","SOCIAL_SECURITY","GENERAL_GOVERNMENT")
STATIC = ("Run.py", "Export.py", "Collect.py", "Settings.json", "README_Run.md", "Colab.ipynb")
YEARS = tuple(str(i) for i in range(2026,2056))


def collect(generated, package, log, stage, repo=None):
    config = json.loads((HERE/"Settings.json").read_bytes())
    expected = {}
    prefixes = ("Annual", "C5", "Fiscal", "Cash_Sources", "Summary")
    for label in config["stages"][stage]:
        choices = config["paths"] if label == "candidate" and stage == "B" else config["paths"][:1]
        risks = config["risks"] if label == "candidate" and stage == "B" else (
            ["NONE"] if label == "c43_replay" else ["BACKGROUND", "COMPOUND"])
        groups = [(label,c,p,r) for (c,p),r in itertools.product(choices, risks)]
        year_keys = {(*g,policy,y) for g,policy,y in itertools.product(groups,POLICIES,YEARS)}
        for prefix in prefixes:
            fields = KEY
            keys = year_keys
            if prefix == "Fiscal":
                fields += ("scope",)
                keys = {(*k,s) for k,s in itertools.product(year_keys, SCOPES)}
            elif prefix == "Summary":
                fields = KEY[:-1]
                keys = {k[:-1] for k in year_keys}
            expected[f"{prefix}_{label}.csv"] = (fields,keys)
        if label in ("candidate","c43_replay"):
            for g in groups:
                expected["Cells_"+"_".join(g)+".csv"] = (KEY+("cell",), {
                    (*k,str(j)) for k in year_keys if k[:4] == g for j in range(29)})
    expected["UI.csv"] = (KEY, set().union(*(keys for name,(fields,keys) in expected.items()
                                              if name.startswith("Annual_"))))
    generated_files = set(expected) | {"UI_Dictionary.json","Dependencies.json","Validation.json"}
    if {p.name for p in generated.iterdir()} != generated_files:
        raise ValueError("Missing or unexpected run outputs")
    for name, (fields, wanted) in expected.items():
        with (generated/name).open(newline="") as stream:
            keys = [tuple(r[k] for k in fields) for r in csv.DictReader(stream)]
        if len(keys) != len(wanted) or set(keys) != wanted:
            raise ValueError(("incomplete or duplicate output keys", name))
    package.parent.mkdir(parents=True,exist_ok=True)
    if package.exists():
        raise FileExistsError(package)
    supplements = {}
    if stage == "B":
        if repo is None:
            raise ValueError("Stage B requires the fixed Git source for N3 reference verification")
        from Evidence import assess, report
        fixed, evidence = assess(repo, generated)
        buffer = io.StringIO(newline="")
        writer = csv.DictWriter(buffer, list(fixed[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(fixed)
        supplements = {"N3_Internal_Fixed_Reference.csv": buffer.getvalue().encode(),
                       "Transmission_Validation.json": (json.dumps(evidence,indent=2)+"\n").encode()}
    records = []
    inputs = [(generated/name,"Results/"+name,"generated") for name in sorted(generated_files)]
    inputs += [(HERE/name,"Static/"+name,"static") for name in STATIC]
    if stage == "B":
        inputs.append((HERE/"Evidence.py","Static/Evidence.py","static"))
    inputs += [(log,"Logs/Execution.log","log")]
    with tempfile.TemporaryDirectory(dir=package.parent) as temp:
        root = Path(temp)/"package"
        root.mkdir()
        for src, path, category in inputs:
            data = src.read_bytes()
            if not data:
                raise ValueError(("empty artifact", src))
            dest = root/path
            dest.parent.mkdir(exist_ok=True)
            dest.write_bytes(data)
            records.append(dict(path=path, category=category, bytes=len(data), sha256=hashlib.sha256(data).hexdigest()))
        for name, data in supplements.items():
            path = "Results/" + name
            (root/path).write_bytes(data)
            records.append(dict(path=path,category="generated",bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
        if stage == "B":
            data = report(generated, evidence).encode()
            (root/"Report.md").write_bytes(data)
            records.append(dict(path="Report.md",category="generated",bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
        (root/"Manifest.json").write_text(json.dumps(dict(stage=stage, files=records),indent=2)+"\n")
        (root/"SHA256SUMS.txt").write_text("".join(f"{r['sha256']}  {r['path']}\n" for r in records))
        root.rename(package)


def verify(repo, commit, prefix, package):
    def blob(path):
        return subprocess.check_output(["git","-C",str(repo),"cat-file","blob",f"{commit}:{prefix}/{path}"])
    raw = (package/"Manifest.json").read_bytes()
    if raw != blob("Manifest.json") or (package/"SHA256SUMS.txt").read_bytes() != blob("SHA256SUMS.txt"):
        raise ValueError("Fixed manifest does not match")
    manifest = json.loads(raw)
    for r in manifest["files"]:
        data = blob(r["path"])
        if len(data) != r["bytes"] or hashlib.sha256(data).hexdigest() != r["sha256"]:
            raise ValueError(("fixed GitHub byte mismatch",r["path"]))
    print("CUSTODY PASS", commit, len(manifest["files"]), "files")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--generated", type=Path)
    p.add_argument("--package", type=Path, required=True)
    p.add_argument("--log", type=Path)
    p.add_argument("--stage", choices=("A","B"), default="B")
    p.add_argument("--repo", type=Path)
    p.add_argument("--commit")
    p.add_argument("--prefix")
    a = p.parse_args()
    if a.commit:
        verify(a.repo, a.commit, a.prefix, a.package)
    else:
        collect(a.generated, a.package, a.log, a.stage, a.repo)
