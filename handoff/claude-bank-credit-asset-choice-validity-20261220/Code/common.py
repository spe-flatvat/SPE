"""Fixed-input registry (inputs materialised with git archive <commit> <base>; see Reproduce.md)."""
import os, csv
FIXED = {
 "w4225": ("422533b11d9a01addc5a87956b568ec85a542b01", "handoff/chatgpt-cross-agent-discontinuity-diagnostic-20261220/"),
 "w2665": ("26659ef171cc4ba986e493c5bbc569fa2d5f2ace", "handoff/chatgpt-enterprise-profit-native-integration-20261220/"),
 "w6d68": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/"),
}
USED = [("w4225", f"Results/{c}_Trace.csv", f"{c} annual trace") for c in ("C1E0", "C1E1", "C2E0", "C2E1")]
USED += [("w4225", "Results/Portfolio_Branches.csv", "bank portfolio branches by year"), ("w4225", "Results/First_Years.csv", "first years of constraint states"),
         ("w2665", "Data/MOF_r6.csv", "MOF corporate statistics FY2024 (non-financial)"), ("w6d68", "Data/Extracted/sjlong.csv", "BOJ flow of funds extract")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else float("nan")
    except ValueError: return float("nan")
