"""Fixed-input registry (materialised with git archive <commit> <base>)."""
import os, csv
FIXED = {
 "w8d64": ("8d64c5347aeddfacff22c8b8e914b1f322be17fe", "handoff/chatgpt-cross-agent-credit-loss-native-integration-20261220/"),
 "w4225": ("422533b11d9a01addc5a87956b568ec85a542b01", "handoff/chatgpt-cross-agent-discontinuity-diagnostic-20261220/"),
 "w6d68": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/"),
}
USED = [("w8d64", "Results/Bank_Provision_and_Capacity.csv", "bank annual credit capacity, reserves, deposits, bonds (C1/C2 D1/D2)"),
        ("w8d64", "Results/Annual.csv", "latest Work annual results D1/D2"),
        ("w4225", "Results/Portfolio_Branches.csv", "bank portfolio branches (liquidity use coefficient)"),
        ("w6d68", "Data/Extracted/sjlong.csv", "BOJ flow of funds extract")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else float("nan")
    except ValueError: return float("nan")
