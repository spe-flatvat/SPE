"""Fixed-input registry (inputs materialised with git archive <commit> <base>)."""
import os, csv
FIXED = {
 "wfc3c": ("fc3ce4a7a2b8713fa0028c2f9160fd8c91f31a4d", "handoff/chatgpt-bank-credit-asset-choice-native-integration-20261220/"),
 "w6d68": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/"),
}
USED = [("wfc3c", "Results/Annual.csv", "annual native results of the latest Work (12 cases, 2026-2055)"),
        ("w6d68", "Data/Extracted/sjlong.csv", "BOJ flow of funds extract"),
        ("w6d68", "Data/Extracted/2024i5_jp.csv", "SNA institutional-sector income and outlay (households)")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else float("nan")
    except ValueError: return float("nan")
