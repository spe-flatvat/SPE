#!/usr/bin/env python3
"""Diagnostic (synthetic inputs, no economic claim): arrears, carry-over and cure in the loan cohort engine used by
the household mortgage connection.  usage: diag_credit.py <stage folder> <out.csv>"""
import csv
import sys

sys.path.insert(0, sys.argv[1])
from credit_engine import cohort_step, cohort_new

TERM = 35
state, rows, due_paid = cohort_new(), [], []
funds_path = {2027: 0.0, 2028: 10.0, 2029: 0.2, 2030: 0.0, 2031: 10.0, 2032: 10.0}
drawn = 0.0
for year, funds in funds_path.items():
    draw = 35.0 if year == 2027 else 0.0
    res, new = cohort_step(state, year, draw, funds, TERM, 0.5)
    drawn += draw
    paid = sum(c["paid"] for c in new["cohorts"])
    due = sum(c.get("due_cum", 0.0) for c in new["cohorts"])
    rows.append(dict(year=year, draw=draw, funds=funds, due_cumulative=due, paid_cumulative=paid,
                     overdue=max(0.0, due - paid), outstanding=drawn - paid))
    state = new
with open(sys.argv[2], "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader(); w.writerows(rows)
ok = (rows[2]["overdue"] > 0 and rows[3]["overdue"] > rows[2]["overdue"] and rows[4]["overdue"] < 1e-9
      and abs(rows[-1]["outstanding"] - (drawn - rows[-1]["paid_cumulative"])) < 1e-12)
print("PASS" if ok else "FAIL")
for r in rows:
    print({k: round(v, 4) for k, v in r.items()})
