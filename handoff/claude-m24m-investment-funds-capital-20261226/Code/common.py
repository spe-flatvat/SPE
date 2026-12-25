"""Shared loaders for the M24m tables and checks."""
import csv
import pandas as pd
PURCHASES = ("capex_purchase", "consumption_incl_vat", "patient_charge_within_consumption")
Y = list(range(2027, 2056))
read = lambda p: list(csv.DictReader(open(p, encoding="utf-8")))
def cases():
    new = {r["case"]: r for r in read("Config/Cases.csv")}; old = {r["case"]: r for r in read("Config/Reused_Cases.csv")}
    return new, old, {**old, **new}
_c = {}
def rd(R, c, f):
    if (c, f) not in _c:
        d = pd.read_csv(f"{R}/X_{c}/{f}.csv", low_memory=False)
        if "year" in d.columns:
            d = d[pd.to_numeric(d.year, errors="coerce").notna()].copy(); d["year"] = d.year.astype(int)
        _c[c, f] = d
    return _c[c, f]
def switches(v):
    s = dict(x.split("=", 1) for x in (v.get("switches") or "").split())
    return set(filter(None, s.get("SPE_INVEST_EXCLUDE", "").split(","))), s.get("SPE_INVEST_MAINT", "")
NC = {r["case"] for r in read("Config/Nonconverged.csv")}   # kept and reported, left out of tables and comparisons
def is_run(v): return v["profile"] not in ("REGRESSION", "PRESERVE") and v["case"] not in NC
