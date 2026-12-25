"""M24f common decomposition of consumption-tax differences, one code path for SQ, F and N3.

Reads only Tax_Audit_Annual.csv and Kernel_ON_Annual.csv of two runs plus the class table.  The rate table below is written
independently of tax_policy.py (the engine) so that the closing of D1 is a real check.
    T = B*tau + held + medical ,  tau = sum_k tau_k
    dT = sum_k B0*dtau_k (direct) + tau0*dB (base) + sum_k dtau_k*dB (cross, never allocated) + dheld + dmedical + residual
    dB is split with P = defl*price_factor, q = B/P  into defl, price_factor, defl x factor, quantity, price x quantity.
This is an accounting identity, NOT a causal attribution.  Composition shares are fixed model inputs, so a composition effect is 0 by construction.
"""
import math, os
import pandas as pd

FS, THIRDS = 0.25, {2033: 1 / 3, 2034: 2 / 3}
KEYS = ("std", "food", "separated", "moved", "broad_out", "broad_credit")


def law_food(year, law):
    if not law: return 0.08
    return {2027: (9 * .01 + 3 * .08) / 12, 2028: .01, 2029: (3 * .01 + 9 * .08) / 12}.get(year, 0.08)


def rates(policy, year, law, executed_std=None):
    """(standard, food). N3 takes its executed standard rate from the run (it is a decision of the run, not a table value)."""
    if policy == "SQ": return 0.10, law_food(year, law)
    if policy == "F":
        if year >= 2033: return 0.05, 0.05
        if year >= 2030: return 0.08, 0.08
        return 0.10, min(0.01 if year >= 2027 else 0.08, law_food(year, law))
    return executed_std, (law_food(year, law) if year < 2030 else executed_std)


def share_broad(year):
    return 0.0 if year < 2033 else THIRDS.get(year, 1.0)


def inc(rate):
    return rate / (1 + rate)


def tau(row, law, table, edu):
    """Components of the tax per unit of household gross for one audit row."""
    y, pol = int(row.year), row.policy
    rs, rf = rates(pol, y, law, row.rate_std)
    out = dict.fromkeys(KEYS, 0.0)
    out["std"], out["food"] = (1 - FS) * inc(rs), FS * inc(rf)
    mode = row.base_mode
    if mode.startswith("COMMON_"):
        if row.cf_tax != "OFF":
            out["separated"] = -sum(v["share"] * inc(rs) for v in table.values())
            if mode == "COMMON_HOLD": out["moved"] = sum(v["share"] * inc(0.10) for v in table.values())
            if row.cf_tax != "SEP" and pol == "F":
                for k in row.broaden:
                    b = share_broad(y)
                    out["broad_out"] += table[k]["share"] * b * inc(0.05)
                    if row.credit: out["broad_credit"] -= table[k]["theta"] * table[k]["share"] * b * inc(0.05)
    elif mode == "M24C_EDU":
        plain = lambda a, b: (1 - FS) * inc(a) + FS * inc(b)
        out["separated"] = -edu * plain(rs, rf)
        out["moved"] = edu * plain(0.10, law_food(y, law))
        if pol == "F": out["broad_out"] = edu * share_broad(y) * inc(0.05)
    return out


def load(run_dir, law, table, edu=0.0, broaden=(), credit=False):
    a = pd.read_csv(os.path.join(run_dir, "Tax_Audit_Annual.csv"))
    k = pd.read_csv(os.path.join(run_dir, "Kernel_ON_Annual.csv")).set_index("year")
    a["broaden"] = [tuple(broaden)] * len(a); a["credit"] = credit
    rows = []
    for r in a.itertuples():
        t = tau(r, law, table, edu)
        rows.append(dict(year=int(r.year), B=r.gross, held=r.held, med=max(0.0, r.medical_net), accrued=r.accrued, defl=float(k.defl[r.year]),
                         pf=r.price_factor, tau=math.fsum(t.values()), **{"tau_" + n: v for n, v in t.items()}))
    d = pd.DataFrame(rows).set_index("year")
    d["independent_tax"] = d.B * d.tau + d.held + d.med
    d["q"] = d.B / (d.defl * d.pf)
    return d, a.set_index("year")


def decompose(base, case):
    """base, case: frames from load().  Returns one row per year; the listed contribution columns add up to 'difference' exactly."""
    o = pd.DataFrame(index=base.index)
    o["difference"] = case.accrued - base.accrued
    dB = case.B - base.B
    for n in KEYS: o["direct_" + n] = base.B * (case["tau_" + n] - base["tau_" + n])
    P0, P1 = base.defl * base.pf, case.defl * case.pf
    dd, dp, dq = case.defl - base.defl, case.pf - base.pf, case.q - base.q
    o["base_price_deflator"] = base.tau * base.q * dd * base.pf
    o["base_price_factor"] = base.tau * base.q * base.defl * dp
    o["base_price_interaction"] = base.tau * base.q * dd * dp
    o["base_quantity"] = base.tau * P0 * dq
    o["base_price_x_quantity"] = base.tau * (P1 - P0) * dq
    for n in KEYS: o["cross_" + n] = (case["tau_" + n] - base["tau_" + n]) * dB
    o["held_change"] = case.held - base.held
    o["medical_change"] = case.med - base.med
    cols = [c for c in o.columns if c != "difference"]
    o["residual_unexplained"] = o.difference - o[cols].sum(axis=1)
    return o
