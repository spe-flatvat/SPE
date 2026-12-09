"""Run all overlay variants. Usage: python3 -I Run_Overlay.py RESULTS_DIR CAPITAL_DIR
RESULTS_DIR has Fiscal_Inputs_GFS.csv (from Extract_Fiscal_Inputs.py); CAPITAL_DIR holds the fixed Capital_Annual_*.csv (5fa8272d).
Writes RESULTS_DIR/Annual_Fiscal_Sensitivity.csv."""
import csv
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from Fiscal_Overlay import VARIANTS, EXPERIMENTAL, simulate, fnum, load_unit_rows

RES, CAP = Path(sys.argv[1]), Path(sys.argv[2])
G = defaultdict(lambda: defaultdict(list))
for r in csv.DictReader(open(RES / "Fiscal_Inputs_GFS.csv", encoding="utf-8")):
    if r["scope"] in ("CENTRAL", "GENERAL_GOVERNMENT"):
        G[(r["mode"], r["condition"], r["path"], r["policy"])][r["scope"]].append(r)
out = []
CUM = ("balance", "net_financing", "net_redemption", "net_issuance", "asset_acquisition", "asset_drawdown", "unallocated_cash")


def emit(series, key, scope, variant, years, sim, gdp, bfix_fixed):
    cum = defaultdict(float)
    for i, s in enumerate(sim):
        for k in CUM:
            cum[k] += s[k]
        out.append(dict(series=series, mode=key[0], condition=key[1], path=key[2], policy=key[3], scope=scope, variant=variant,
                        experimental=int(variant in EXPERIMENTAL), **s, nominal_gdp_trn=gdp[i], fixed_balance=bfix_fixed[i],
                        debt_pct_nominal_gdp=100 * s["debt_close"] / gdp[i], net_debt_pct_nominal_gdp=100 * s["net_debt"] / gdp[i],
                        **{"cum_" + k: cum[k] for k in CUM}))


consts = {}
for key, sc in sorted(G.items()):
    u = load_unit_rows(sc)
    c, g = u["CENTRAL"], u["GENERAL_GOVERNMENT"]
    consts[key] = (c["r"], c["y"], c["cap"], g["dopen"][0], g["aopen"][0])
    for name, v in VARIANTS.items():
        for scope in v["scopes"]:
            d = c if scope == "CENTRAL" else g
            sim = simulate(d["years"], d["b"], d["dopen"], d["aopen"], d["dclose"], d["dopen"][0], d["aopen"][0],
                           c["r"], c["y"], c["cap"], name)
            emit("MAIN", key, scope, name, d["years"], sim, d["gdp"], d["b"])
# capital-recovery fixed series: general-government scope only (sector rows are not in the fixed capital CSVs)
for risk in ("BACKGROUND", "COMPOUND"):
    for cond in "AC":
        for r in csv.DictReader(open(CAP / f"Capital_Annual_{risk}_{cond}.csv", encoding="utf-8")):
            pass
        rows = defaultdict(list)
        for r in csv.DictReader(open(CAP / f"Capital_Annual_{risk}_{cond}.csv", encoding="utf-8")):
            if (cond, r["path"]) in {("C", "NEGATIVE_M05"), ("C", "BASE_1PCT"), ("A", "NEGATIVE_M05")}:
                rows[(r["path"], r["policy"])].append(r)
        for (path, policy), rs in sorted(rows.items()):
            rs.sort(key=lambda r: int(r["year"]))
            years = [int(r["year"]) for r in rs]
            ref = consts["COMMON_CELL", cond, path, policy]       # same C4.2 constants (rates, cap, GG opening stocks)
            r_, y_, cap, d0, a0 = ref
            b = [fnum(r["conditional_balance"]) for r in rs]
            dclose = [fnum(r["conditional_debt"]) for r in rs]
            dopen = [d0] + dclose[:-1]
            aopen = [a0] * len(rs)
            gdp = [fnum(r["nominal_gdp_trn"]) for r in rs]
            for name in ("A_DEFICIT_ONLY", "B_REDEEM_ALL", "C_ASSETS_ALL", "D_SPLIT_50"):
                sim = simulate(years, b, dopen, aopen, dclose, d0, a0, r_, y_, cap, name)
                emit("CAPITAL_" + risk, ("COMMON_05", cond, path, policy), "GG", name, years, sim, gdp, b)
cols = list(out[0])
with open(RES / "Annual_Fiscal_Sensitivity.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    for r in out:
        w.writerow({k: (f"{v:.9f}" if isinstance(v, float) else v) for k, v in r.items()})
print(len(out), "rows")
