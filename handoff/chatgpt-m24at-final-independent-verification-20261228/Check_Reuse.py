"""Qualify earlier independent M24ar raw files as M24at macro candidates."""
import csv
import hashlib
import re
import sys
from pathlib import Path

import pandas as pd

at, ar, old_runs, prior_delivery, output = map(Path, sys.argv[1:])


def jobs(root):
    return {values[0]: set(values[1:]) for values in
            (line.split() for line in (root / "Config/Jobs.txt").read_text().splitlines())}


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


old_jobs, new_jobs = jobs(ar), jobs(at)
a, b = (pd.read_csv(p / "Data/Annual_Comparison.csv").set_index(["run", "year"]) for p in (ar, at))
inp = sorted(set(re.findall(r"\{INPUT\}/([^ ]+)", (at / "Config/Jobs.txt").read_text())))
same_inputs = all(digest(at / "Config" / p) == digest(ar / "Config" / p) for p in inp)
with (output / "Reuse_Eligibility.csv").open("w", newline="") as handle:
    w = csv.writer(handle)
    w.writerow(["case", "reuse", "only_switch", "same_inputs", "matched_prior_raw",
                "prior_raw_expected", "min_old_room_above_demand", "min_prior_room_above_demand",
                "fixed_old_new_max_annual_gap", "remarks"])
    for tag, params in sorted(new_jobs.items()):
        if not re.fullmatch(r"(GM|G0)_(PZ|TW|NA|CP)_P_(SQ|F|N3)", tag):
            continue
        if tag.startswith("GM") and tag.endswith("N3"):
            w.writerow([tag, "NO", "", "", "", "", "", "", "", "changed credit path; rerun required"])
            continue
        p = old_runs / ("X_" + tag)
        proof = pd.read_csv(prior_delivery / "Cases" / tag / "Raw_Hashes.csv").set_index("file")
        files = proof.index.tolist()
        matching = [name for name in files if (p/name).exists()
                    and digest(p/name) == proof.at[name, "sha256"]
                    and (p/name).stat().st_size == int(proof.at[name, "bytes"])]
        credit = pd.read_csv(p / "Credit_Annual.csv").set_index("year").loc[2027:2055]
        e = pd.read_csv(p / "enterprise_profit.csv").query('sector == "NFC"').set_index("year")
        base = (e.entrepreneurial_profit - e.tax_accrued + e.cfc).clip(lower=0)
        previous = base.shift().loc[2027:2055]
        old_margin = float((credit.signed_debt_room - credit.demand_nfc).min())
        new_margin = float((6 * previous - credit.debt_nfc_at_screen - credit.demand_nfc).min())
        left, right = a.loc[tag].select_dtypes("number").align(b.loc[tag].select_dtypes("number"), join="inner")
        fixed_delta = float((left - right).abs().max().max())
        switch = params == (old_jobs[tag] | {"SPE_CREDIT_BASE=PRIOR"})
        reuse = (switch and same_inputs and len(matching) == len(files) and old_margin > 0
                 and new_margin > 0 and fixed_delta == 0)
        w.writerow([tag, "YES" if reuse else "NO", switch, same_inputs, len(matching), len(files),
                    old_margin, new_margin, fixed_delta,
                    "accepted-path constraint + fixed paired equality; trial path not proven"])
