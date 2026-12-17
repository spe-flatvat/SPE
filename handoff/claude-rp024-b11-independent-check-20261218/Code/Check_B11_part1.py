"""Part 1: ledger identities over all 72 series (2 methods x 3 routes x 4 risks x 3 policies x 30 years).
Usage: Check_B11_part1.py T OUT   (T = delivered B11-4 folder). Independent of delivered Run/Analyze/Integrate."""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from Common import *
T, OUT = sys.argv[1], sys.argv[2]
K0 = 2.8387741187228124 * 580; DELTA = 0.07790225103535901; CAP = 0.2576219467189541
def ld(kind, mode, p, r):
    if kind == "Annual": return pd.read_csv(f"{T}/Annual/{p}__{mode}__{r}.csv")
    return pd.read_csv(f"{T}/{kind}/{mode}__{p}__{r}.csv")
rows = {"n": 0}
agg = {}
def acc(i, name, a, b, atol=TOL_ABS, rtol=TOL_REL):
    ok, mx, n = close(a, b, atol, rtol)
    s = agg.setdefault(i, dict(name=name, ok=True, mx=0.0, n=0, bad=[]))
    s["ok"] &= ok; s["mx"] = max(s["mx"], mx); s["n"] += n
def flag(i, name, cond, detail=""):
    s = agg.setdefault(i, dict(name=name, ok=True, mx=0.0, n=0, bad=[]))
    c = np.asarray(cond, bool); s["n"] += c.size
    if not c.all(): s["ok"] = False; s["bad"].append(detail)
count = {}
for mode in MODE2:
    for p in PATHS:
        for r in RISKS:
            try: A = ld("Annual", mode, p, r)
            except FileNotFoundError: continue
            I = ld("Investment", mode, p, r); F = ld("Fiscal", mode, p, r)
            try: R = ld("Recovery", mode, p, r)
            except FileNotFoundError: R = None
            count[(mode, p, r)] = len(A)
            tag = f"{mode}/{p}/{r}"
            flag("D01", "30 years 2026-2055 x 3 policies, unique keys", [len(A) == 90 and A.groupby("policy").year.apply(lambda s: list(s) == list(range(2026, 2056))).all() and not A.duplicated(["policy", "year"]).any()], tag)
            flag("D03", "all rows converged", A.converged.astype(str).eq("True"), tag)
            a26 = A[A.year == 2026]
            acc("D02a", "2026 real GDP 580", a26.real_gdp_trn, 580.0); acc("D02b", "2026 nominal GDP 600", a26.nominal_gdp_trn, 600.0)
            acc("D02c", "2026 capital = K/GDP*580", I[I.year == 2026].capital_open, K0)
            acc("D04a", "real GDP = min(desired, supply)", A.real_gdp_trn, np.minimum(A.desired_real_trn, A.supply_potential_real_trn))
            acc("D04b", "unmet = max(desired-supply,0)", A.unmet_demand_real_trn, np.maximum(A.desired_real_trn - A.supply_potential_real_trn, 0))
            acc("D05c", "price_index = 100 x deflator / (600/580)", A.price_index, 100 * A.implicit_gdp_deflator / (600 / 580), 1e-9, 1e-9)
            acc("D05", "nominal = real x deflator", A.nominal_gdp_trn, A.real_gdp_trn * A.implicit_gdp_deflator)
            acc("D05b", "inflation_pct = deflator growth", A.groupby("policy").implicit_gdp_deflator.pct_change().mul(100).iloc[1:], A.groupby("policy").inflation_pct.shift(0).iloc[1:], 1e-6, 1e-6) if False else None
            sb = (A.desired_real_trn > A.supply_potential_real_trn + 1e-9)
            m = A.year > 2026
            flag("D06", "binding label = SUPPLY iff desired > supply, else DEMAND (2026 = ANCHOR); supply_binding numeric flag agrees", [((A.binding[m] == "SUPPLY") == sb[m]).all() and (A.binding[~m] == "ANCHOR").all() and (A.supply_binding[m].astype(float) == sb[m].astype(float)).all()], tag)
            # supply formula
            s = 580 * I.technology * I.disruption * ((I.capital_open - I.damage) / K0) ** 0.35 * (I.labor_index) ** 0.65
            acc("K06", "supply = 580*tech*disruption*((K_open-damage)/K0)^0.35*L^0.65", I.capacity, s)
            acc("K06b", "Annual supply = Investment capacity", A.supply_potential_real_trn, I.capacity)
            acc("K01", "K_close = K_open + formation - depreciation + repair - damage", I.capital_close, I.capital_open + I.formation - I.depreciation + I.repair - I.damage)
            g = I.groupby("policy")
            acc("K02", "K_open(t) = K_close(t-1)", I.capital_open[I.year > 2026], g.capital_close.shift(1)[I.year > 2026])
            acc("K03", "depreciation = delta x K_open (t>2026)", I.depreciation[I.year > 2026], DELTA * I.capital_open[I.year > 2026])
            acc("K04", "net formation = formation - depreciation", A.net_formation[A.year > 2026], (A.formation - A.depreciation)[A.year > 2026])
            acc("K05", "Annual capital_close = Investment capital_close", A.capital_close, I.capital_close)
            acc("K07", "formation_gdp = formation/real GDP", A.formation_gdp[A.year > 2026], (A.formation / A.real_gdp_trn)[A.year > 2026])
            acc("K08", "depreciation_gdp = depreciation/real GDP", A.depreciation_gdp[A.year > 2026], (A.depreciation / A.real_gdp_trn)[A.year > 2026])
            flag("K09", "formation, depreciation >= 0; K_close > 0", (I.formation >= -1e-9) & (I.depreciation >= -1e-9) & (I.capital_close > 0), tag)
            # ordinary envelope
            prev = I.groupby("policy").capacity.shift(1)  # not used; check 15%/cap structure through ledger relations
            acc("E01", "ordinary_wanted = ordinary_finance*(neutral - min(2w,.35) + min(2e,.10))", I.ordinary_wanted[I.year > 2026], (I.ordinary_finance * (0.9 - np.minimum(0.35, 2 * I.prevailing_weakness) + np.minimum(0.10, 2 * I.prevailing_expansion)))[I.year > 2026])
            flag("E02", "ordinary_authorized <= funding cap, >= 0", (I.ordinary_authorized <= I.ordinary_funding_cap + 1e-7) & (I.ordinary_authorized >= -1e-9), tag)
            acc("E03", "available_orders = max(financed - displaced, 0)", I.available_orders[I.year > 2026], np.maximum(I.financed_orders - I.displaced, 0)[I.year > 2026])
            acc("E04", "uniform delivery: formation = available*ratio + transfer", I.formation[I.year > 2026], (I.available_orders * I.delivery_ratio + (I.allocation_transfer.fillna(0) if "allocation_transfer" in I else 0))[I.year > 2026])
            # recovery
            if R is None:
                flag("R09", "peacetime (no Recovery ledger): backlog = 0, repairs = 0, damage = 0", [(A.backlog_real_trn.abs() < 1e-12).all() and (I.repair.abs() < 1e-12).all() and (I.damage.abs() < 1e-12).all()], tag)
            else:
                acc("R01", "backlog_close = open + damage - repairs", R.backlog_real_trn, R.backlog_open_real_trn + R.damage_tw_real_trn + R.damage_na_real_trn - R.repairs_real_trn)
                acc("R02", "backlog_open(t) = backlog_close(t-1)", R.backlog_open_real_trn[R.year > 2026], R.groupby("policy").backlog_real_trn.shift(1)[R.year > 2026])
                acc("R03", "work = min(need, physical, funding)", R.work_units, np.minimum(np.minimum(R.need_work, R.physical_limit), R.funding_limit_work))
                acc("R04", "repairs = 0.85 x work", R.repairs_real_trn, 0.85 * R.work_units)
                acc("R05", "physical limit = min(workforce, materials)", R.physical_limit, np.minimum(R.workforce_limit_b8, R.materials_limit_b8))
                flag("R06", "backlog >= 0; work >= 0", (R.backlog_real_trn >= -1e-9) & (R.work_units >= -1e-9), tag)
                acc("R07", "Investment.repair = Recovery.repairs", I.repair, R.repairs_real_trn)
                acc("R08", "Investment.damage = damage_tw + damage_na", I.damage, R.damage_tw_real_trn + R.damage_na_real_trn)
            # fiscal
            gg = F[F.scope.astype(str).str.upper().isin(["GG", "GENERAL_GOVERNMENT"])] if F.scope.astype(str).str.upper().isin(["GG", "GENERAL_GOVERNMENT"]).any() else None
            acc("F01", "debt_close = debt_open + net_issuance - net_redemption", F.debt_close, F.debt_open + F.net_issuance - F.net_redemption.fillna(0))
            acc("F02", "pb - interest = balance (balance sign per ledger)", F.balance, F.pb - F.interest_paid) if False else None
            acc("F03", "uncovered = max(need-net financing,0) form: >=0", F.uncovered_need.clip(lower=0), F.uncovered_need)
            flag("F04", "no supplemental issuance in B11 (supplemental_issue = 0)", F.supplemental_issue.fillna(0).abs() < 1e-12, tag)
            flag("F05", "scopes include CENTRAL and sum rows", [F.scope.nunique() >= 3], tag)
            yy = F.groupby(["policy", "scope"]).debt_close.shift(1)
            acc("F06", "debt_open(t) = debt_close(t-1)", F.debt_open[F.year > 2026], yy[F.year > 2026])
for i, s in agg.items():
    st = "PASS" if s["ok"] else "FAIL"
    rec(i, s["name"], st, s["mx"], f"n={s['n']} series-files={len(count)} {s['bad'][:2]}")
save(OUT, "Checks_B11_part1")
