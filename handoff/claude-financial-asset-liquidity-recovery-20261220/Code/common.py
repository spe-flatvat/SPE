"""Fixed-input registry (inputs are materialised with git archive <commit> <base>; see Reproduce.md)."""
import os, csv
FIXED = {
 "w52": ("f52600d642bbc1aad02154f0ef78377413157431", "handoff/chatgpt-external-financial-native-integration-20261220/"),
 "w6d68": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/"),
}
CASES = ("R2", "E1", "E2", "E3B")
USED = []
for c in CASES:
    for f in ("Credit_Annual", "External_Annual", "Supply_Allocation", "Annual_State", "Cash_Annual", "unpaid_lines"):
        if f == "External_Annual" and c == "R2": continue
        USED.append(("w52", f"Results/{c}/{f}.csv", f"{c} {f}"))
USED += [("w52", "Results/E2/BOP.csv", "E2 BOP"), ("w52", "Results/E2/External_Books.csv", "E2 external claim holdings by origin/item"),
         ("w52", "Results/E2/External_Acquisitions.csv", "E2 acquisitions"),
         ("w52", "Results/E2/Balance_Sheets.csv", "E2 balance sheets"),
         ("w52", "Results/Cumulative.csv", "cumulative comparison"),
         ("w52", "Data/Observed_Reference_Positions.csv", "observed references (Work copy)"),
         ("w6d68", "Data/Extracted/sjlong.csv", "BOJ flow of funds extract")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s): return float(s) if s not in ("", None) else 0.0
