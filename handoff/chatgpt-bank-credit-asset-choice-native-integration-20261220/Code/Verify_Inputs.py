"""Compare extracted bytes directly against their fixed Git objects."""
import csv
import hashlib
from pathlib import Path
import subprocess
import sys


root, artifact = map(Path, sys.argv[1:3])
repo = root / "source"
pin = "be90f225bcd0589706fd2618c9e7b220e65667cd"
bank = "1ef41775b14bd10874e63b5a5083c6800131620c"
row = "26659ef171cc4ba986e493c5bbc569fa2d5f2ace"
work = "422533b11d9a01addc5a87956b568ec85a542b01"
finance = "2f1c15610c21a69de47f81317cfdebb15c9f026e"
paths = [
    (pin, "chatgpt-bank-credit-asset-choice-native-integration-request", root / "source"),
    (work, "chatgpt-cross-agent-discontinuity-diagnostic", root / "source"),
    (row, "chatgpt-external-sector-native-integration", root / "source"),
    (bank, "claude-bank-credit-asset-choice-validity", root / "inputs"),
]


def git(*args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


with (artifact / "Data/Input_Verification.csv").open("w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["commit", "git_path", "size_bytes", "sha256", "comparison"])
    for commit, name, local in paths:
        directory = "handoff/" + name + "-20261220"
        for path in git("ls-tree", "-r", "--name-only", commit, directory).decode().splitlines():
            expected = git("cat-file", "blob", f"{commit}:{path}")
            assert expected == (local / path).read_bytes(), (commit, path)
            writer.writerow([commit, path, len(expected), hashlib.sha256(expected).hexdigest(), "BYTE_EQUAL"])
    path = "handoff/claude-financial-agent-credit-supply-20261220/Data/BOJ_Heterogeneity_2026Q1.csv"
    expected = git("cat-file", "blob", f"{finance}:{path}")
    assert expected == (root / "inputs" / path).read_bytes()
    writer.writerow([finance, path, len(expected), hashlib.sha256(expected).hexdigest(), "BYTE_EQUAL"])
    expected = git("cat-file", "blob", f"{bank}:handoff/claude-bank-credit-asset-choice-validity-20261220/Code/bank_credit.py")
    assert (artifact/"Code/bank_credit.py").read_bytes() == expected
