"""Before / after of the wedge-search change on the seven M24aq over-limit cases.
usage: python -I -B Code/solver_compare.py <runs dir> <timing log> [<timing log> ...]   (writes Results/Solver_Before_After.csv)
Before = SPE_WEDGE_SOLVER unset (same conditions as M24aq), after = ENDPOINT."""
import json, re, subprocess, sys, tempfile
from pathlib import Path
import pandas as pd

runs = Path(sys.argv[1])
secs = {t: int(s) for f in sys.argv[2:] for t, s in re.findall(r"^(\S+) exit=0 sec=(\d+)$", Path(f).read_text(), re.M)}
PAIRS = [("GM_CP_P_N3", "GM_CP_PW_N3", "GM_CP_PE_N3"), ("GM_PZ_P_N3", "GM_PZ_PW_N3", "GM_PZ_PE_N3"),
         ("GM_TW_P_N3", "GM_TW_PW_N3", "GM_TW_PE_N3"), ("GM_NA_P_N3", "GM_NA_P_N3", "GM_NA_PE_N3"),
         ("GM_PZ_PA_N3", "GM_PZ_PA_N3", "GM_PZ_PAE_N3"), ("GM_PZ_PB_N3", "GM_PZ_PB_N3", "GM_PZ_PBE_N3"),
         ("GM_CP_PS4_F", "GM_CP_PS4_F", "GM_CP_PS4E_F")]
store = Path(tempfile.mkdtemp())


def facts(tag):
    subprocess.run([sys.executable, "-I", "-B", "Code/checks_ar.py", "one", str(runs), tag, str(store)], check=True)
    v = json.loads((store / f"{tag}.check.json").read_text())
    it = pd.read_csv(runs / f"X_{tag}" / "Iterations.csv")
    res = [c for c in it.columns if c.endswith("residual")]
    final = it.groupby("year").tail(1)[res].abs().max().max()
    money = max(v["agg"][k][2] for k in ("C23", "C24", "C25", "C26", "C27") if k in v["agg"])
    bad = sum(v["agg"][k][1] for k in ("C23", "C24", "C25", "C26", "C27") if k in v["agg"])
    return dict(column_max=int(v["agg"]["C13"][2]), year_count_max=int(v["agg"]["C13Y"][2]), rows=len(it), final_residual_max=final,
                cash_residual_max=money, cash_failures=bad, seconds=secs.get(tag))


# Posting logs can hold extra zero-amount rows or list the same postings in another order, so numeric columns are
# summed by the descriptive columns (year, payer, payee, item, ...) before comparing.  Counters and row ids are not amounts.
COUNTERS = {"iteration", "iterations", "clearing_iterations", "settlement_row", "row", "sequence", "seq"}


def compare_table(x, y):
    keys = [c for c in x.columns if c == "year" or not pd.api.types.is_numeric_dtype(x[c]) or pd.api.types.is_bool_dtype(x[c])]
    # row ids, and dictionary / list text that only restates numbers, are not keys
    keys = [c for c in keys if c not in ("invoice_id", "id") and not x[c].astype(str).str.startswith(("{", "[")).any()]
    nums = [c for c in x.columns if c not in keys and pd.api.types.is_numeric_dtype(x[c]) and c not in COUNTERS]
    if not nums:
        return 0.0, ""
    agg = lambda d: d.assign(**{k: d[k].astype(str) for k in keys}).groupby(keys)[nums].sum() if keys else d[nums]
    u, v = agg(x), agg(y)
    u, v = u.align(v, join="outer", fill_value=0.0)
    d = (u - v).abs().fillna(0.0)
    return float(d.to_numpy().max()) if d.size else 0.0, str(d.max().idxmax()) if d.size else ""


def difference(a, b):
    same = diff = 0; worst = 0.0; where = ""; rowcount = []
    for f in sorted((runs / f"X_{a}").glob("*.csv")):
        g = runs / f"X_{b}" / f.name
        if f.read_bytes() == g.read_bytes():
            same += 1; continue
        diff += 1
        if f.name in ("Iterations.csv", "SS_Trial_2040_2054.csv"):   # records of the search itself
            continue
        x, y = pd.read_csv(f, low_memory=False), pd.read_csv(g, low_memory=False)
        if x.shape != y.shape:
            rowcount.append(f"{f.name}:{len(x)}->{len(y)}")
        m, c = compare_table(x, y)
        if m > worst:
            worst, where = m, f"{f.name}:{c}"
    return dict(files_identical=same, files_different=diff, max_abs_difference_by_key=worst, largest_at=where, row_count_differences=";".join(rowcount))


rows = []
for case, before, after in PAIRS:
    a, b = facts(before), facts(after)
    rows.append(dict(case=case, **{f"before_{k}": v for k, v in a.items()}, **{f"after_{k}": v for k, v in b.items()},
                     **difference(before, after)))
R = pd.DataFrame(rows)
R.to_csv("Results/Solver_Before_After.csv", index=False, float_format="%.6g")
print(R.set_index("case").T.to_string())
