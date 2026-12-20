"""Preserve exact series files and derive diagnostic differences."""
import csv
import itertools
import shutil
import sys
from pathlib import Path

import pandas as pd

from Check_Series import check


ARTIFACTS = (
    "Kernel_ON_Annual", "Kernel_ON_Fiscal", "Fiscal_Source_Components",
    "Cash_Annual", "Government_Market", "Government_Cash_Attribution",
    "Trade_Invoices", "Trade_Credit_Roll", "Tax_Sources", "Transactions",
    "ledger", "repayments", "Bilateral_Arrears", "Claim_Roll", "Balance_Sheets",
    "BOJ_Annual", "Bank_Reserve_Entries", "enterprise_profit", "Public_SS_Annual",
)


def collect(run, output, name):
    target = output / name
    target.mkdir(exist_ok=True)
    for item in ARTIFACTS:
        original = run / f"{item}.csv"
        if original.exists():
            shutil.copyfile(original, target / original.name)
    # Preserve all source residual vectors with CSV fields kept as written.
    with (run/"Iterations.csv").open(newline="") as stream:
        rows = csv.reader(stream)
        header = next(rows)
        for chunk, row in enumerate(iter(lambda:list(itertools.islice(rows,1000)),[]),start=1):
            with (target/f"Iterations_{chunk:03}.csv").open("w",newline="") as dest:
                writer = csv.writer(dest,lineterminator="\n")
                writer.writerow(header)
                writer.writerows(row)
    check(run, target, name)
    invoices = pd.read_csv(run/"Trade_Invoices.csv")
    if "identified_unfulfilled" in invoices:
        parts = ["order","cash","credit","identified_unfulfilled","unidentified_deferral","supply_short"]
        by_sector = invoices.groupby(["year","payer","payee"])[parts].sum()
        by_sector.to_csv(target/"Fulfilment_By_Sector.csv")


def compare(run, comparator, output):
    current = pd.read_csv(run/"Kernel_ON_Annual.csv").set_index("year")
    previous = pd.read_csv(comparator).set_index("year")
    columns = ("gdp_nominal","real_gdp","capacity","formation_real","nominal_tax",
               "gg_pb","gg_debt","cash_delivery_household_consumption")
    keys = [key for key in columns if key in current and key in previous]
    diff = current[keys]-previous[keys]
    diff.to_csv(output/"SQ_minus_Previous_Closure.csv")
    print("First changed year by measure")
    for key in keys:
        years = diff.index[diff[key].abs() > 1e-8]
        print(key,years[0] if len(years) else "unchanged within 1e-8")


if __name__ == "__main__":
    run, output = map(Path,sys.argv[1:3])
    collect(run,output,sys.argv[3])
    if len(sys.argv) > 4:
        compare(run,Path(sys.argv[4]),output)
