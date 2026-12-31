#!/usr/bin/env python3
"""Rebuild public/simulate from fixed commits of the public repository spe-flatvat/SPE.

usage: python3 -I -B Build.py --repo <clone> --out <new directory> [--fetch]

Needs only Python 3 and git. Every input is checked by size and SHA-256; the output is deterministic.
"""
import argparse
import csv
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ENGINE = "d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74"
SEPARATION = "4e022aec57d6673080e438732cfc2dc571ec6793"
SEP_DIR = "handoff/chatgpt-pyodide-runtime-separation-20270101/"
PRIOR = "216da2810119e0e4d527a96694ffb692adb46ac9"
PRIOR_DIR = "handoff/rp024-v1-publication-candidates-20261227/public/simulate/"
REFERENCE = ("fe09cb5fd21de88af6df832cdb941cc21f6db590",
             "handoff/chatgpt-v7-main-install-finalization-20261231/data/Annual.csv",
             "7d3bc5bff3bd6edc74aa12114478916d0744463013719642616baa10ce6108ec")
TOOLS = {  # inherited separation tools, imported unchanged
    "Connect.py": "1b89d79148557c44804fd40d01cb0998657155fa1410ddceaec21d5280681f8d",
    "SeparateRunner.py": "df1867094e841fb94e95e0316763894351d6475888d3aff48a70de13b9e377fb",
    "SeparateFiscal.py": "063867752bc34f96c81be4c8d3e68082b1a4446312f1297798acf08458aab3d0",
    "fiscal-public-edge/BindFiscal.py": "bfdbdc2139dee55a1ca45a8b98c2095d24c837a5b1fd71ab0462de2173e57647",
}
PRIOR_FILES = {"release.js": None, "runtime-lock.json": "6e1b16d45731b5fb8eb399cf5656e56ba0745a59be7992aff2c838b0a6ce093f",
               "packages.json": "5be966b21f585e0cd16b6c8678e18e820cb9515e1b857d9409db425d4a25e705"}
RELEASE_JS = "ebbe286fc10ee6ba"
WEB = ("index.html", "app.js", "worker.js", "Browser.py", "verified-runtime.js", "layout.json", "launch-sq.json")
# Six official cases. Job lines are the official v7 ones; the stage settings come from the earlier published
# browser specification; ZERO_SQ must reproduce web/launch-sq.json exactly.
JOBS = ("engine/m24_v7_candidate/config/Representative.txt", "95cbbc57cf3b4c23")
OLD_JOBS = ("engine/m24_v1/Config/Main.txt", "5acdad5d0101c893")
PRIOR_SPEC = ("specs/FINAL50_GM_PZ_P_SQ.json", "1ef2235ddcb7907c")
RAW_INDEX = ("engine/m24_v7_candidate/data/Raw_Index.csv", "fafed01799c26193")
CASES = ("ZERO_SQ", "ZERO_F", "ZERO_N3", "M05_SQ", "M05_F", "M05_N3")


def spec_file(case):
    return "launch-sq.json" if case == "ZERO_SQ" else "launch-" + case.lower().replace("_", "-") + ".json"


def launch_specs(repo):
    """Settings of the six cases from fixed public sources."""
    def words(line):
        return dict(w.replace("{INPUT}", "/spe/official-inputs").split("=", 1) for w in line.split()[2:])
    prior = json.loads(repo.blob(PRIOR, PRIOR_DIR + PRIOR_SPEC[0], PRIOR_SPEC[1]))
    [old] = [l for l in repo.blob(ENGINE, *OLD_JOBS).decode().splitlines() if l.startswith("FINAL50_GM_PZ_P_SQ ")]
    specs = {}
    for line in repo.blob(ENGINE, *JOBS).decode().splitlines():
        if not line.strip():
            continue
        case, policy = line.split()[:2]
        env = {k: v for k, v in prior["env"].items() if k not in words(old)}
        env.pop("SPE_F_REPAY_FUNDABLE", None)
        env.pop("SPE_RESEARCH_FX_RECYCLE", None)
        env.update(words(line))
        env["SPE_NATIVE_TAX_POLICY"] = policy
        env["SPE_PERSONAL_TAX"] = "BOTH" if policy == "N3" else "COMMON"  # TAXCOL column of the official runner
        if policy == "F":  # set by the official Native_Launch.sh for policy F only
            env.update(SPE_F_MED_DIAGNOSTIC="ON", SPE_MED_INPUT_SHARE=".46")
        text = json.dumps({**prior, "env": env}).replace("X_FINAL50_GM_PZ_P_SQ", "X_" + case)
        specs[case] = json.loads(text)
    if tuple(specs) != CASES:
        raise SystemExit("STOP: official case list changed")
    if specs["ZERO_SQ"] != json.loads((HERE / "web/launch-sq.json").read_text()):
        raise SystemExit("STOP: ZERO_SQ settings differ from the verified launch-sq.json")
    return specs
ENGINE_RUN = "2d168a8bc17e6879d3fa1614e0159568514729c6"
FIXED_RUN = "f27714111eef85defac5b4d70aa8950ed2642849"
FIXED_DIR = "handoff/rp024-b12-11-investment-self-induction-20261219/"


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Repo:
    def __init__(self, path, fetch):
        self.path, self.fetch = path, fetch

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.path), *args], check=True, capture_output=True).stdout

    def blob(self, commit, path, expected=None):
        if self.fetch and subprocess.run(["git", "-C", str(self.path), "cat-file", "-e", commit + "^{commit}"],
                                         capture_output=True).returncode:
            self.git("fetch", "--depth=1", "origin", commit)
        data = self.git("cat-file", "blob", f"{commit}:{path}")
        if expected and not sha(data).startswith(expected):
            raise SystemExit(f"STOP: unexpected content {commit}:{path}")
        return data


def once(source, old, new):
    if source.count(old) != 1:
        raise SystemExit(f"STOP: patch anchor not unique: {old!r}")
    return source.replace(old, new)


def load_tools(repo, folder):
    modules = {}
    for name, digest in TOOLS.items():
        target = folder / Path(name).name
        target.write_bytes(repo.blob(SEPARATION, SEP_DIR + name, digest))
    sys.path.insert(0, str(folder))
    for name in TOOLS:
        stem = Path(name).stem
        spec = importlib.util.spec_from_file_location(stem, folder / (stem + ".py"))
        module = importlib.util.module_from_spec(spec)
        sys.modules[stem] = module
        spec.loader.exec_module(module)
        modules[stem] = module
    return modules


def run_full_patch(repo, raw):
    """Replace the two development delivery ledgers read by Run_Full.py with pinned identities."""
    pins = {}
    for commit, folder, ledger, names in (
            (ENGINE_RUN, "engine/rp024/b11-4-engine/", "Manifest.csv",
             ("Run.py", "Allocation.py", "Fetch.py", "git", "Analyze.py")),
            (FIXED_RUN, FIXED_DIR, "Manifest.csv", ("ON_Patches.json",))):
        rows = {r["path"]: r for r in csv.DictReader(repo.blob(commit, folder + ledger).decode().splitlines())}
        for name in names:
            data = repo.blob(commit, folder + name)
            identity = (len(data), sha(data))
            if identity != (int(rows[name]["bytes"]), rows[name]["sha256"]):
                raise SystemExit(f"STOP: {name} differs from its fixed ledger")
            pins[name] = identity
    source = raw.decode()
    old = """    def verify(root,name):
        row=next(r for r in csv.DictReader((root/'Manifest.csv').read_text().splitlines()) if r['path']==name)
        raw=(root/name).read_bytes()
        assert len(raw)==int(row['bytes']) and hashlib.sha256(raw).hexdigest()==row['sha256']
        return raw
"""
    new = ("    PINNED=" + repr(pins) + """
    def verify(root,name):
        raw=(root/name).read_bytes()
        assert (len(raw),hashlib.sha256(raw).hexdigest())==PINNED[name]
        return raw
""")
    return once(source, old, new)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fetch", action="store_true", help="fetch missing fixed commits from origin")
    args = parser.parse_args()
    repo, out = Repo(args.repo, args.fetch), args.out
    out.mkdir(parents=True, exist_ok=False)
    sources = json.loads((HERE / "Sources.json").read_text())
    originals = {}
    for item in sources:
        data = repo.blob(item["commit"], item["path"])
        if (len(data), sha(data)) != (item["bytes"], item["sha256"]):
            raise SystemExit(f"STOP: fixed source differs {item['commit']}:{item['path']}")
        originals[f"git-blobs/{item['commit']}/{item['path']}"] = data

    with tempfile.TemporaryDirectory() as tmp:
        tools = load_tools(repo, Path(tmp))
        transforms = {
            "git-blobs/9b687e8c56206df5f28eb7eb9b06651f74f46204/handoff/chatgpt-common-integrated-runner-20261211/Run.py":
                ("SeparateRunner.separate: development records are not collected",
                 lambda raw: tools["SeparateRunner"].separate(raw)),
            "git-blobs/afa4cfd7c39bb146fc405811a3d964af48404054/handoff/rp024-model-integration-recalculation-20261214/Run.py":
                ("Connect.connect_parent: use the public release contract",
                 lambda raw: tools["Connect"].connect_parent(raw)),
            "git-blobs/f6861604ce1107a42247b6407b877f704798c744/handoff/chatgpt-sq-fiscal-completion-20261126/Run.py":
                ("SeparateFiscal.build + BindFiscal.bind: no custody replay; calculation inputs checked against the contract",
                 lambda raw: tools["BindFiscal"].bind(tools["SeparateFiscal"].build(raw).encode())),
            f"git-blobs/{ENGINE_RUN}/engine/rp024/b12-12-policy-compliant-off/code/Run_Full.py":
                ("delivery ledgers replaced by pinned size and SHA-256 of the same six files",
                 lambda raw: run_full_patch(repo, raw)),
            f"git-blobs/{ENGINE}/engine/m24_v7_candidate/Runtime/bank_cb/AgentYear.py":
                ("diagnostic-only (default OFF) build-machine path replaced by the module directory",
                 lambda raw: once(raw.decode(), 'str(Path("/home/claude/m22w/run-x/stages/bank_cb"))',
                                  "str(Path(__file__).resolve().parent)")),
        }
        files, derived = {}, {}
        for key, raw in sorted(originals.items()):
            data, folder = raw, "sources"
            if key in transforms:
                note, change = transforms.pop(key)
                data, folder = change(raw).encode(), "derived"
                derived[key] = {"parent_bytes": len(raw), "parent_sha256": sha(raw), "transform": note}
            target = out / folder / key.removeprefix("git-blobs/")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            files[key] = {"bytes": len(data), "sha256": sha(data)}
        if transforms:
            raise SystemExit("STOP: transform source missing " + ", ".join(transforms))

    def write(name, value):
        (out / name).write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")

    write("public-assets.json", {"engine": ENGINE, "files": files})
    write("derived.json", {"engine": ENGINE, "files": derived})
    specs = launch_specs(repo)
    commit, path, digest = REFERENCE
    table = list(csv.DictReader(io.StringIO(repo.blob(commit, path, digest).decode("utf-8-sig"))))
    index = list(csv.DictReader(io.StringIO(repo.blob(ENGINE, *RAW_INDEX).decode("utf-8-sig"))))
    observed = json.loads((HERE / "observed.json").read_text())
    reference, cases = {}, []
    for case in CASES:
        policy = specs[case]["env"]["SPE_NATIVE_TAX_POLICY"]
        growth = specs[case]["env"]["SPE_AC_GROWTH"]
        rows = [[int(r["year"]), float(r["real_gdp"]), float(r["household_income_real"])]
                for r in table if r["policy"] == policy and float(r["growth"]) == float(growth)]
        if [r[0] for r in rows] != list(range(2026, 2056)):
            raise SystemExit("STOP: reference years " + case)
        outputs = {r["path"].split("/", 2)[2]: r["sha256"] for r in index
                   if r["case"] == case and not r["path"].split("/", 2)[2].startswith("stage/")}
        reference[case] = {"rows": rows, "csv": outputs}
        cases.append({"id": case, "policy": policy, "growth": growth, "spec": spec_file(case),
                      "observed": observed.get(case)})
    write("reference.json", {"engine": ENGINE, "source": {"commit": commit, "path": path, "sha256": digest},
                             "index": {"commit": ENGINE, "path": RAW_INDEX[0]},
                             "columns": ["year", "real_gdp", "household_income_real"], "cases": reference})
    write("cases.json", {"engine": ENGINE, "cases": cases})
    for case in CASES[1:]:
        write(spec_file(case), specs[case])
    for name, expected in PRIOR_FILES.items():
        (out / name).write_bytes(repo.blob(PRIOR, PRIOR_DIR + name, expected or RELEASE_JS))
    for name in WEB:
        shutil.copyfile(HERE / "web" / name, out / name)
    listed = ("public-assets.json", "derived.json", "layout.json", "packages.json", "runtime-lock.json",
              "Browser.py", "reference.json", "cases.json", *map(spec_file, CASES))
    write("release.json", {"schema": 1, "version": "1.0-hatsuyume-candidate", "engine": ENGINE,
                           "files": {n: {"bytes": (out / n).stat().st_size, "sha256": sha((out / n).read_bytes())}
                                     for n in listed}})
    print(f"built {out}: {len(files)} fixed inputs ({len(derived)} derived), "
          f"{sum(f['bytes'] for f in files.values())} bytes, release {sha((out / 'release.json').read_bytes())}")


if __name__ == "__main__":
    main()
