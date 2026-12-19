"""Compare delivered SQ runs and verify trajectory and ledger invariants."""
import argparse
from pathlib import Path

import pandas as pd


def annual(path):
    return pd.read_csv(path).set_index("year")


def main(a):
    output = a.output
    on = annual(output / "Kernel_ON_Annual.csv")
    off = annual(output / "Native_SQ_Annual.csv")
    b4 = annual(a.b4).query("mode == 'B4_integrated'")
    assert list(on.index) == list(off.index) == list(b4.index) == list(range(2026, 2056))
    columns = dict(real_gdp_trn="real_gdp", nominal_gdp_trn="gdp_nominal",
                   implicit_gdp_deflator="defl", b5_b10_capital_close="capital_close",
                   consumption_real_trn="HH_consumption")
    comparison = pd.DataFrame(index=on.index)
    for off_key, on_key in columns.items():
        comparison["OFF_" + off_key] = off[off_key]
        comparison["ON_" + off_key] = on[on_key] / on.defl if on_key == "HH_consumption" else on[on_key]
        comparison["ON_minus_OFF_" + off_key] = comparison["ON_" + off_key] - off[off_key]
    for label in ("OFF", "ON"):
        comparison[label + "_real_gdp_growth"] = comparison[label + "_real_gdp_trn"].pct_change()
    for key in ("HH_consumption", "NL_HH", "NL_NFC", "demand_gap_vs_fixed_gdp", "K_cand"):
        comparison["B4_" + key] = b4[key]
        comparison["ON_" + key] = on[key]
    off_fiscal = pd.read_csv(output / "Native_SQ_Fiscal.csv").query("scope == 'GENERAL_GOVERNMENT'").set_index("year")
    on_fiscal = pd.read_csv(output / "Kernel_ON_Fiscal.csv").query("scope == 'GENERAL_GOVERNMENT'").set_index("year")
    for key in ("tax", "pb", "debt_close"):
        comparison["OFF_" + key] = off_fiscal[key]
        comparison["ON_" + key] = on_fiscal[key]
        comparison["ON_minus_OFF_" + key] = on_fiscal[key] - off_fiscal[key]
    comparison.to_csv(output / "Comparison.csv")

    shock = annual(a.artificial / "Kernel_ON_Annual.csv")
    keys = ["HH_C_desired", "HH_consumption", "real_gdp", "comp_total", "HH_disposable",
            "F_delivered", "formation_real", "capital_open", "capital_close", "capacity", "nominal_tax"]
    changes = []
    for year in (2027, 2028):
        for key in keys:
            changes.append((year, key, on.loc[year, key], shock.loc[year, key], shock.loc[year, key] - on.loc[year, key]))
    pd.DataFrame(changes, columns=["year", "field", "baseline", "shock", "delta"]).to_csv(output / "Artificial_Transmission.csv", index=False)

    residuals = pd.read_csv(output / "Iterations.csv")
    final = residuals.groupby("year").tail(1)
    error = final.filter(regex="_residual$").abs().max().max()
    regression = pd.read_csv(output / "Native_Comparison.csv")
    checks = pd.read_csv(output / "Claude_Checks.csv")
    stocks = pd.read_csv(output / "Balance_Sheets.csv").sort_values("year")
    group = stocks.groupby(["sector", "instrument"])
    carry = max((stocks["open_" + side] - group["close_" + side].shift()).abs().max()
                for side in ("asset", "liability"))
    nl = on.filter(regex="^NL_")
    nw = on[nl.columns.str.replace("NL_", "dNW_")].set_axis(nl.columns, axis=1)
    items = []

    def check(name, actual, expected, passed):
        items.append((name, actual, expected, "PASS" if passed else "FAIL"))

    check("Native OFF fields/scopes", len(regression), 363, len(regression) == 363 and regression.passed.all() and (regression.max_abs_diff == 0).all())
    check("Claude checks under own tolerances", (checks.result == "PASS").sum(), 91,
          len(checks) == 91 and checks.result.eq("PASS").all())
    check("Claude new-path FULL independent strict regression", 0.00292, "≤1e-8 nominal trn", False)
    check("Final GDP/consumption/income/expenditure residual", error, "≤1e-8 trn", error <= 1e-8 and len(final) == 29)
    check("Balance carryover", carry, "≤1e-8 nominal trn", carry <= 1e-8)
    nl_residual = max((nl - nw).abs().max().max(), nl.sum(axis=1).abs().max())
    check("Net lending and net worth changes", nl_residual, "≤1e-8 nominal trn", nl_residual <= 1e-8)
    capital = (on.capital_open - on.depreciation_real + on.formation_real - on.capital_close).abs().max()
    check("Capital recurrence", capital, "≤1e-8 real trn", capital <= 1e-8)
    check("Artificial demand GDP response", shock.loc[2027, "real_gdp"] - on.loc[2027, "real_gdp"], "nonzero",
          abs(shock.loc[2027, "real_gdp"] - on.loc[2027, "real_gdp"]) > 1e-8)
    check("Artificial subsequent capital/capacity response", shock.loc[2028, "capacity"] - on.loc[2028, "capacity"], "nonzero",
          abs(shock.loc[2028, "capacity"] - on.loc[2028, "capacity"]) > 1e-8)
    files = ("Kernel_ON_Annual.csv", "Kernel_ON_Fiscal.csv", "Balance_Sheets.csv", "Transactions.csv", "Iterations.csv", "Unfunded.csv")
    same = sum((output / filename).read_bytes() == (a.repeat / filename).read_bytes() for filename in files)
    check("Repeat file bytes", same, len(files), same == len(files))
    table = pd.DataFrame(items, columns=["check", "value", "criterion", "result"])
    table.to_csv(output / "Verification.csv", index=False)
    print(table.to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("output", "artificial", "repeat", "b4"):
        parser.add_argument("--" + arg, required=True, type=Path)
    main(parser.parse_args())
