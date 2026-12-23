"""Compare final iterations at the two previously unaccepted model years."""
import ast
import csv
import sys
from pathlib import Path

import pandas as pd


def main():
    current, prior, output = map(Path, sys.argv[1:])
    with output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["case", "version", "examined_year", "last_committed_year", "year_accepted",
                         "final_iteration", "branch", "max_map_residual", "finance_residual",
                         "household_cash_residual", "government_market_residual", "external_controls_residual",
                         "nfc_room", "constraint_reference_year", "credit_binding", "government_unraised"])
        for new, fixed, year in (("HH_RSQ", "SRSQ", 2048), ("HH_RBOTH", "SRBOTH", 2054)):
            for tag, parent, version in ((new, current, "ON"), (fixed, prior, "FIXED_WORK")):
                folder = parent/tag
                a = pd.read_csv(folder/"Kernel_ON_Annual.csv")
                credit = pd.read_csv(folder/"Credit_Annual.csv").set_index("year")
                gov = pd.read_csv(folder/"Government_Market.csv").set_index("year")
                t = pd.read_csv(folder/"Iterations.csv")
                last = int(a.year.max())
                found = t[t.year == year]
                values = [new, version, year, last, bool(a.year.eq(year).any())]
                if not found.empty:
                    r = found.iloc[-1]
                    values += [int(r.iteration), r.branch, max(map(abs, ast.literal_eval(r.residual_vector))),
                               r.cash_fiscal_delta, r.household_cash_residual,
                               r.government_market_residual, r.external_controls_residual, r.nfc_room]
                else:
                    values += [None]*8
                reference_year = min(last, year)
                writer.writerow(values + [reference_year, credit.at[reference_year, "binding"],
                                          gov.at[reference_year, "unraised"]])


if __name__ == "__main__":
    main()
