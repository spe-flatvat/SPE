"""M24am self-checks (not independent verification).
usage: python -I -B checks_am.py <runs dir> <delivery dir> <M24ak Raw_Run_Hashes.csv>"""
import csv, hashlib, math, sys, collections
from pathlib import Path
import pandas as pd

RUNS, OUT, REF = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
TOL = 1e-8
rows = []


def add(cid, name, n, bad, worst="", note=""):
    rows.append(dict(id=cid, check=name, items=n, failures=bad, worst=worst, result="PASS" if not bad else "FAIL", note=note))


def rd(t, f):
    p = RUNS / ("X_" + t) / f
    return pd.read_csv(p, low_memory=False) if p.exists() and p.stat().st_size > 2 else None


tags = sorted(p.name[2:] for p in RUNS.glob("X_G*") if (p / "Kernel_ON_Annual.csv").exists())
want = [l.split()[0] for l in open(OUT / "Config/Jobs.txt") if l.strip()]
add("C01", "all registered runs reach 2055", len(want), sum(1 for t in want if t not in tags or int(rd(t, "Kernel_ON_Annual.csv").year.max()) != 2055))

# C02 regression with switches off: every CSV identical to M24ak
ref = collections.defaultdict(dict)
for r in csv.DictReader(open(REF)):
    ref[r["tag"]][r["file"]] = r["sha256"]
n = bad = 0; detail = []
for case in ("PZ", "NA", "CP"):
    for p in ("SQ", "F", "N3"):
        t, old = f"G0_{case}_CUR_{p}", f"AK_M_{case}_{p}"
        d = RUNS / ("X_" + t)
        new = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in d.glob("*.csv")}
        files = set(ref[old]) | set(new)
        diff = [f for f in files if ref[old].get(f) != new.get(f)]
        n += len(files); bad += len(diff); detail += [f"{t}:{f}" for f in diff]
add("C02", "default-OFF regression: CSV bytes equal to M24ak (9 cases)", n, bad, ";".join(detail[:5]))

agg = collections.defaultdict(lambda: [0, 0, 0.0])
def acc(cid, value, limit=TOL):
    a = agg[cid]; v = float(value)
    a[0] += 1; a[2] = max(a[2], v)
    if not v <= limit:
        a[1] += 1

for t in tags:
    g, case, cond, pol = t.split("_")
    m = rd(t, "Government_Market.csv")
    acc("C03", (m.settled + m.unraised - m.net_need).abs().max())
    acc("C04", m.boj_underwriting.abs().max())
    for who in ("fin", "hh", "nfc"):
        acc("C05", (m[who + "_actual"] - m[who + "_approved"]).max())
    need = m.arrears_need if "arrears_need" in m else 0.0
    acc("C06", (m.offer - m.net_need).max())
    if cond not in ("NOC", "NOCA", "IMP", "IMPB", "STRESS"):
        acc("C07", (m.offer - m.frame).max())
    else:
        acc("C07b", m.above_frame.abs().max())
    dr = rd(t, "Debt_Roll_Annual.csv")
    acc("C08", dr.identity_residual.abs().max(), 1e-6)
    tot = dr[dr.holder == "TOTAL"]
    acc("C09", (tot.maturity_redemption - tot.refunding_issue).abs().max())
    off = tot.close - tot.gov_liability_close
    acc("C10", off.max() - off.min(), 1e-6)
    gc = rd(t, "Native_Government_Cash.csv")
    acc("C23", gc.cash_identity.abs().max())
    acc("C24", gc.fin_deposit_counterparty_residual.abs().max())
    c = rd(t, "Cash_Annual.csv")
    acc("C11" + g, max(0.0, -c[[x for x in c.columns if x.startswith("dep_")]].min().min()), 1e-6)
    acc("C12" + g, c.negative_funding_cases.abs().max() if "negative_funding_cases" in c else 0.0)
    it = rd(t, "Iterations.csv")
    acc("C13", it.groupby("year").iteration.max().max(), 1800)
    f = rd(t, "F_Rebate_Annual.csv")
    if pol != "F":
        acc("C14", 0 if list(f.status) == ["INERT_NOT_F"] else 1, 0)
    else:
        acc("C15", (f.repayment_paid - f.repayment_scheduled).abs().max())
        cash = f.rebate_booked + f.repayment_scheduled - f.free_cash
        if set(f["mode"]) <= {"CASH", "DEFER"}:
            acc("C16", cash.max())
        acc("C17", (f.repayment_scheduled - f.maturing).max())
        acc("C18", f.rebate_arrears_close.abs().max())
        sus = f[f.suspended.astype(bool)]
        if len(sus):
            acc("C22", (sus.rebate_booked.abs() + sus.repayment_scheduled.abs()).max())
    dl = rd(t, "F_Defer_Ledger.csv")
    if dl is not None and f is not None and pol == "F":
        ex = dl.groupby("source_year")[["executed_repayment", "executed_rebate"]].sum()
        last = dl.sort_values("year").groupby("source_year").last()
        plan = dl.groupby("source_year")[["planned_repayment", "planned_rebate"]].first()
        acc("C19", (plan.planned_repayment - ex.executed_repayment - last.unexecuted_repayment).abs().max())
        acc("C19", (plan.planned_rebate - ex.executed_rebate - last.unexecuted_rebate).abs().max())
        acc("C20", abs(f.planned_rebate.sum() + f.planned_repayment.sum() - ex.values.sum() - f.sort_values("year").deferred_balance.iloc[-1]), 1e-6)

u = OUT / "Data/Unpaid_Decomposition.csv"
if u.exists():
    d = pd.read_csv(u)
    for v in d.residual.abs():
        acc("C21", v, 1e-6)

NAMES = {"C03": "bond settled + unraised = borrowing need", "C04": "no central-bank underwriting", "C05": "purchase within buyer approval",
         "C06": "order not above borrowing need", "C07": "order within the frame (framed conditions)", "C07b": "nothing above frame when no frame",
         "C08": "debt roll holder identity (1e-6)", "C09": "maturity redemption = refunding issue", "C10": "holder total minus government bond liability is the same every year (1e-6; pre-existing opening offset)",
         "C11G0": "no negative deposits, growth 0% (1e-6)", "C11GM": "no negative deposits, growth -0.5% (1e-6)",
         "C12G0": "no negative funding case, growth 0%", "C12GM": "no negative funding case, growth -0.5%", "C13": "iterations within 1800",
         "C14": "F allocation inert for SQ and N3", "C15": "scheduled repayment actually paid", "C16": "rebate + repayment within free cash",
         "C17": "repayment within maturing bonds", "C18": "no rebate arrears", "C19": "deferral ledger conservation by source year",
         "C20": "planned = executed + deferred balance (1e-6)", "C21": "unpaid decomposition residual (1e-6)", "C22": "nothing executed in suspended years", "C23": "government and social-security cash conservation", "C24": "government deposits matched by the counterparty"}
for k in NAMES:
    a = agg[k]
    note = "" if a[0] else "no items"
    if k in ("C11GM", "C12GM") and a[1]:
        note = "recorded model limitation at -0.5% (also under the unchanged current condition); not hidden, tolerance unchanged"
    add(k, NAMES[k], a[0], a[1], f"{a[2]:.3g}", note)
pd.DataFrame(rows).to_csv(OUT / "Results/Checks.csv", index=False)
with open(OUT / "Results/Raw_Run_Hashes.csv", "w", newline="") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["tag", "file", "bytes", "sha256"])
    for t in tags:
        for f in sorted((RUNS / ("X_" + t)).glob("*.csv")):
            b = f.read_bytes(); w.writerow([t, f.name, len(b), hashlib.sha256(b).hexdigest()])
for r in rows:
    print(r["id"], r["result"], r["items"], r["failures"], r["worst"])
