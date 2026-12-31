"""SPE Engine v7.0 fixed-source acquisition and one-case native launcher."""
import csv
import hashlib
import importlib.metadata
import os
from pathlib import Path
import platform
import subprocess

COMMIT = "d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74"
REPO = "https://github.com/spe-flatvat/SPE.git"
CANDIDATE = Path("engine/m24_v7_candidate")
BASE = Path("engine/m24_v1")
ANNUAL = "7d3bc5bff3bd6edc74aa12114478916d0744463013719642616baa10ce6108ec"
PACKAGES = {"numpy": "2.3.5", "pandas": "2.2.3", "scipy": "1.17.0",
            "openpyxl": "3.1.5", "et-xmlfile": "2.0.0"}


def call(*args, **kwargs):
    return subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def acquire(work):
    work = Path(work).resolve()
    work.mkdir()
    source = work / "source.git"
    call("git", "init", "--bare", source)
    git = ("git", "-C", source)
    call(*git, "fetch", "--depth=1", REPO, COMMIT)
    actual = call(*git, "rev-parse", "FETCH_HEAD", capture_output=True, text=True).stdout.strip()
    if actual != COMMIT:
        raise RuntimeError("取得したエンジンのSHAが固定版と一致しません")
    archive = work / "engine.tar"
    call(*git, "archive", "-o", archive, COMMIT, CANDIDATE, BASE)
    call("tar", "-xf", archive, "-C", work)
    archive.unlink()
    verify(work)
    return work


def verify(work):
    candidate = work / CANDIDATE
    call("sha256sum", "-c", "--quiet", "Main_Install_SHA256SUMS.txt", cwd=candidate)
    annual = candidate / "data/Annual.csv"
    if hashlib.sha256(annual.read_bytes()).hexdigest() != ANNUAL:
        raise RuntimeError("公開年次台帳が固定版と一致しません")
    base_pins = work / BASE / "M22/Fixed_Dependencies.csv"
    if base_pins.read_bytes() != (candidate / "config/Fixed_Dependencies.csv").read_bytes():
        raise RuntimeError("基底の固定依存台帳が一致しません")


def execute(work, policy="SQ", growth="0"):
    work = Path(work).resolve()
    verify(work)
    if platform.python_version() != "3.12.16":
        raise RuntimeError("Python 3.12.16 が必要です")
    for name, version in PACKAGES.items():
        if importlib.metadata.version(name) != version:
            raise RuntimeError(f"{name}=={version} が必要です")
    if policy not in ("SQ", "F", "N3") or growth not in ("0", "-0.005"):
        raise ValueError("固定公開ケースを選択してください")
    candidate, base = work / CANDIDATE, work / BASE
    tag = ("ZERO" if growth == "0" else "M05") + "_" + policy
    lines = (candidate / "config/Representative.txt").read_text().splitlines()
    [job] = [line for line in lines if line.split()[:2] == [tag, policy]]
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1",
               MKL_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    for key in ("SPE_F_REPAY_FUNDABLE", "SPE_RESEARCH_FX_RECYCLE", "SPE_CANDIDATE_GROWTH"):
        env.pop(key, None)
    import sys
    env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env["PATH"]
    from tempfile import mkdtemp
    attempt = Path(mkdtemp(prefix=tag + "-", dir=work))
    runtime = attempt / "runtime"
    jobs = attempt / "case.txt"
    jobs.write_text(job + "\n")
    print("出力先", runtime, flush=True)
    call("bash", base / "run.sh", "setup", runtime, env=env)
    stage = runtime / "stages/bank_cb"
    call("bash", candidate / "code/Apply.sh", stage, env=env)
    with (candidate / "code/F_Ledger_Guard.patch").open("rb") as patch:
        call("patch", "--batch", "--forward", "--fuzz=0", "-p1", stdin=patch, cwd=stage)
    call("sha256sum", "-c", "--quiet", candidate / "config/Runtime_SHA256SUMS.txt", cwd=stage)
    with (runtime / "Batch.log").open("w") as log:
        call("bash", base / "Run_Cases.sh", base / "M22", runtime, jobs,
             candidate / "inputs", "1", stdout=log, env=env)
    statuses = [line.split()[:2] for line in (runtime / "Batch.log").read_text().splitlines() if line.strip()]
    if statuses != [[tag, "exit=0"]]:
        raise RuntimeError(f"計算が完走しませんでした。{runtime / 'Batch.log'} を確認してください")
    return runtime


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["acquire", "verify", "run"])
    parser.add_argument("work", type=Path)
    parser.add_argument("--policy", choices=["SQ", "F", "N3"], default="SQ")
    parser.add_argument("--growth", choices=["0", "-0.005"], default="0")
    args = parser.parse_args()
    if args.mode == "acquire":
        print(acquire(args.work))
    elif args.mode == "verify":
        verify(args.work.resolve())
    else:
        print(execute(args.work, args.policy, args.growth))
