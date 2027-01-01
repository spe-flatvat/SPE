#!/usr/bin/env python3
"""Observe a converged native series using the fixed Claude diagnostic ledger."""
import argparse
from copy import deepcopy
import csv
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import sys

YEARS = tuple(range(2026, 2056))
SCOPES = ("CENTRAL", "LOCAL", "SOCIAL_SECURITY", "GENERAL_GOVERNMENT")
DELTA = 0.07790225103535901
TOL = 1e-8
CAPITAL_FIELDS = ("capital_open", "capital_close", "formation", "depreciation",
                  "desired", "capacity", "technology", "labor_index", "disruption")


@dataclass(frozen=True)
class Series:
    policy: str
    condition: str = "C"
    path: str = "NEGATIVE_M05"
    risk: str = "BACKGROUND"


def load_baseline(path):
    """Validate the intake envelope, with explicit missing values and source provenance."""
    doc = json.loads(path.read_text())
    if doc["schema"] != "spe-agent-baseline-v1" or doc["model_year"] != 2026:
        raise ValueError("Unsupported baseline envelope")
    unique = set()
    for section in ("observed_accounts", "opening_2026", "flows_2026"):
        if not isinstance(doc[section], list) or not doc[section]:
            raise ValueError(f"Missing records in {section}")
        for r in doc[section]:
            key = tuple(r[k] for k in ("sector", "item", "period", "timing", "side"))
            if not all(isinstance(k, str) and k.strip() for k in (*key, r["source_ref"], r["definition"])):
                raise ValueError(f"Missing record definition in {section}")
            if (section, key) in unique or r["unit"] not in ("JPY_TRN_NOMINAL", "JPY_TRN_REAL_2026"):
                raise ValueError(f"Duplicate record or unknown unit in {section}")
            unique.add((section, key))
            expected = {"opening_2026": ("2026", "OPEN"), "flows_2026": ("2026", "FLOW")}
            if section in expected and (r["period"], r["timing"]) != expected[section]:
                raise ValueError(f"Incorrect stock/flow timing in {section}")
            if r["status"] not in ("OBSERVED", "DERIVED", "MISSING", "DIAGNOSTIC"):
                raise ValueError("Unsupported provenance status")
            amount = r["value"]
            if r["status"] == "MISSING":
                if amount is not None or not r.get("missing_reason"):
                    raise ValueError("Missing values need null and a reason")
            elif type(amount) not in (int, float) or not math.isfinite(amount):
                raise ValueError("Explicit finite value required")
    return doc


def select(df, s):
    return df.loc[(df.policy == s.policy) & (df.condition == s.condition) &
                  (df.path == s.path) & (df.risk_case == s.risk)].copy()


def indexed(df):
    frame = df.set_index("year").sort_index()
    if tuple(frame.index) != YEARS:
        raise ValueError("Expected one observation per year, 2026–2055")
    return frame


def read_native(annual, fiscal, series):
    import pandas as pd
    n = indexed(select(pd.read_csv(annual), series))
    f = select(pd.read_csv(fiscal), series)
    if not n.resolution_converged.eq(True).all() or len(f) != len(SCOPES)*len(YEARS):
        raise ValueError("Native solution incomplete or unconverged")
    fiscal_by_scope = {name: indexed(f[f.scope == name]) for name in SCOPES}
    a = n[["gg_pb"]].copy()
    iv = n[["b5_b10_"+field for field in CAPITAL_FIELDS]].copy()
    iv.columns = list(CAPITAL_FIELDS)
    iv["nominal_realized_formation_at_output_price"] = iv.formation * n.implicit_gdp_deflator
    if not iv.apply(lambda col: col.map(math.isfinite)).all().all():
        raise ValueError("Missing native capital input")
    if max(abs(iv.depreciation.iloc[1:] - DELTA*iv.capital_open.iloc[1:])) > TOL:
        raise ValueError("B11 depreciation mismatch")
    return a, iv, n, fiscal_by_scope


def new_ledger(frames, opening, adapter):
    from spe_agents.model import PAR, Rules, Run, read_opening
    from spe_agents.ledger import Ledger, SECTORS, INSTR
    # Initialize the upstream year transition with native frames instead of its fixed replay loader.
    run = Run.__new__(Run)
    run.A, run.I, run.N, run.F = frames
    run.par, run.mode, run.label = dict(PAR), "OFF", "OBSERVE_DIAGNOSTIC"
    run.adapter, run.rules, run.led = adapter, Rules(), Ledger()
    for row in read_opening(opening):
        value = float(row["value_trn"])
        if not math.isfinite(value) or row["sector"] not in SECTORS or row["instrument"] not in INSTR:
            raise ValueError("Invalid opening stock")
        sides = {"A": run.led.A, "L": run.led.L}
        sides[row["side"]][row["sector"]][row["instrument"]] += value
    run.led.fin_sync()
    fin_assets = sum(run.led.A["FIN"].values())
    fin_liabilities = sum(run.led.L["FIN"].values())
    run.fin_nw_open_derived = fin_liabilities-fin_assets
    run.led.A["FIN"]["OTHER"] += run.fin_nw_open_derived
    run.K, run.out = float(run.I.loc[2026, "capital_open"]), []
    run.prev_sgross = run.prev_dep_nfc_free = None
    run.nw_prev = {s: run.nw(s) for s in SECTORS}
    return run


class Observer:
    """One committed state, with independently disposable same-year trial states."""
    def __init__(self, state):
        self.state = state
        self.next_year = YEARS[0]
        self._trial = None

    def trial(self, year):
        self.discard()
        if year != self.next_year or year not in YEARS:
            raise ValueError("Out-of-sequence year")
        base = self.state
        immutable_inputs = (base.A, base.I, base.N, base.F)
        trial = deepcopy(base, {id(frame): frame for frame in immutable_inputs})
        trial.year(year)
        row = trial.out[-1]
        native = trial.N.loc[year]
        from spe_agents.ledger import SECTORS
        identities = [row["dNW_"+s]-row["NL_"+s] for s in SECTORS]
        identities.extend((sum(row["NL_"+s] for s in SECTORS),
                           row["K_close"]-trial.I.loc[year, "capital_close"],
                           row["gdp_real"]-native.real_gdp_trn,
                           row["gov_ss_pb_ledger"]-row["gg_pb_fixed"]))
        if not all(math.isfinite(x) and abs(x) <= TOL for x in identities):
            raise ValueError(f"Year {year} identity failure: {identities}")
        if not all(ok for _, ok, _ in trial.led.check()):
            raise ValueError(f"Year {year} financial counterpart failure")
        self._trial = trial
        return dict(row)

    def discard(self):
        self._trial = None

    def commit(self):
        if self._trial is None:
            raise ValueError("No validated trial to commit")
        self.state = self._trial
        self._trial = None
        self.next_year += 1


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def connect(mode, annual, fiscal, fixed, out, opening, baseline=None):
    import pandas as pd
    s = Series("SQ")
    a, iv, n, f = read_native(annual, fiscal, s)
    stem = "C_NEGATIVE_M05__BACKGROUND.csv"
    fn = indexed(select(pd.read_csv(fixed / ("Native_Annual_"+stem)), s))
    ff = select(pd.read_csv(fixed / ("Native_Fiscal_"+stem)), s)
    comparison = []
    scope_pairs = [("ANNUAL", n, fn)]
    scope_pairs.extend((scope, frame, indexed(ff[ff.scope == scope])) for scope, frame in f.items())
    for name, actual, reference in scope_pairs:
        for col in actual.select_dtypes("number").columns.intersection(reference.select_dtypes("number").columns):
            x, y = actual[col], reference[col]
            if not x.notna().equals(y.notna()):
                raise ValueError(f"Missing data pattern differs: {name}/{col}")
            valid = x.notna()
            if valid.any():
                delta = float((x[valid]-y[valid]).abs().max())
                comparison.append((name, col, int(valid.sum()), delta, delta <= TOL))
    if not comparison or not all(row[-1] for row in comparison):
        raise ValueError("Native OFF differs from fixed baseline")
    before = {p: digest(p) for p in (annual, fiscal)}
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(comparison, columns=("scope","field","matched_years","max_abs_diff","passed")).to_csv(out/"Native_Comparison.csv", index=False)
    n.assign(**{"agent_mode": mode}).to_csv(out/"Native_SQ_Annual.csv",index=True)
    pd.concat(f.values()).to_csv(out/"Native_SQ_Fiscal.csv",index=True)
    if baseline:
        doc = load_baseline(baseline)
        print("Baseline intake validated; statistical records held separate from the diagnostic ledger:",
              {k: len(doc[k]) for k in ("observed_accounts", "opening_2026", "flows_2026")})
    if mode == "OBSERVE":
        from spe_agents.adapters import SQAdapter
        observer = Observer(new_ledger((a, iv, n, f), opening, SQAdapter()))
        for year in YEARS:
            observer.trial(year)
            observer.commit()
        result = observer.state
        tables = {
            "Agent_Annual": (result.out, None),
            "Agent_Transactions": (result.led.flows, ("year","payer","payee","item","amount_nominal_trn")),
            "Agent_Balance_Sheets": (result.led.snapshots, ("year","sector","instrument","open_asset","open_liability","close_asset","close_liability","flow","revaluation")),
            "Agent_Unfunded": (result.led.shortfalls, ("year","sector","type","amount_nominal_trn")),
        }
        for name, (data, cols) in tables.items():
            pd.DataFrame(data,columns=cols).to_csv(out/(name+".csv"),index=False)
        # Native intents, realizations and existing policy effects are reported, never added to demand.
        boundary = iv.assign(native_consumption_real=n.consumption_real_trn,
                             native_consumption_increment=n.b5_b10_consumption_increment,
                             native_investment_display_real=n.investment_real_trn,
                             native_available_orders_real=n.b5_b10_available_orders,
                             native_policy_cash_nominal=n.b5_b125_policy_cash,
                             legacy_demand_core_real=n.b5_b10_legacy_demand_core,
                             output_deflator=n.implicit_gdp_deflator,
                             consumption_price=n.b5_b7_consumption_price,
                             investment_price=n.b5_b7_investment_price,
                             feedback_consumption_real=0.0, feedback_investment_real=0.0)
        boundary.to_csv(out/"Observation_Boundary.csv")
        print(f"Committed {len(result.out)} years, transactions={len(result.led.flows)}, stocks={len(result.led.snapshots)}")
    if before != {p: digest(p) for p in before}:
        raise ValueError("Native outputs were modified")
    print(f"Native input SHA-256 unchanged: {before[annual]} {before[fiscal]}")
    print(f"Compared {len(comparison)} native numeric fields/scopes across {len(n)} years")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode", choices=("OFF", "OBSERVE"), required=True)
    for flag in ("agent", "annual", "fiscal", "fixed", "out"):
        p.add_argument("--"+flag, type=Path, required=True)
    p.add_argument("--baseline", type=Path)
    args = p.parse_args()
    sys.path.insert(0, str(args.agent / "Code"))
    connect(args.mode,args.annual,args.fiscal,args.fixed,args.out,
            args.agent/"Data/Opening_Balance_Sheet.csv",args.baseline)
