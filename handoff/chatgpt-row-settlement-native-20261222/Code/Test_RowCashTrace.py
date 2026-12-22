"""Exercise the production FCE route on a controlled 30-year settlement ledger."""
import csv
import os
import sys
from pathlib import Path

from Finance import own_cash_settler
from RowCashTrace import summary

TOL = 1e-8


def close(actual, expected):
    if abs(actual - expected) > TOL:
        raise AssertionError((actual, expected))


def run(observe):
    os.environ["SPE_NATIVE_ROW"] = "E1"
    os.environ["SPE_ROW_CASH_TRACE"] = "1" if observe else "0"
    settle = own_cash_settler()
    state = {"dep": {"HH": 10., "ROW": 0., "NFC": 0., "FIN": 0.},
             "arrears": [{"year": 2025, "payer": "ROW", "payee": "NFC",
                          "item": "exports", "out": 20., "amount": 20.}]}
    traces = []
    for year in range(2026, 2056):
        # 3 units of a known old invoice are already held by FIN in this fixture.
        opts = {"repay": True, "row_assignments": [
            {"origin": 2025, "item": "exports", "owner": "FIN", "balance": 3.}
        ] if year == 2026 else []}
        claims = [("HH", "ROW", "consumption_incl_vat_import_content", 10.),
                  ("ROW", "NFC", "exports", 12.), ("NFC", "ROW", "import_content_of_exports", 4.)]
        closing, result = settle(state, year, claims, {}, opts)
        close(sum(state["dep"].values()), sum(closing["dep"].values()))
        assert min(closing["dep"].values()) >= -TOL
        if observe:
            row = summary(result, state, closing)
            close(row["row_bop_auto_funding"], 0.)
            close(row["row_closing_model_deposit"], row["row_opening_model_deposit"]
                  + row["row_current_cash_net"] - row["row_old_all_cash_disbursed"])
            close(row["row_old_all_cash_disbursed"],
                  sum(line[-1] for line in result["repayments"] if line[1] == "ROW"))
            if year == 2026:
                close(row["row_current_export_cash"], 0.)
                close(row["row_old_export_cash_received_by_fin"], 3.)
                close(closing["dep"]["FIN"], 3.)
                close(row["row_old_export_cash_received_by_nfc"], 11.)
            traces.append({"year": year, "classification": "CONTROLLED_SETTLEMENT_FIXTURE", **row})
            del result["row_recovery_cash"]
        snapshots.append((closing, result))
        state = closing
    return traces


snapshots = []
run(False)
control = snapshots.copy()
snapshots.clear()
rows = run(True)
assert snapshots == control
with Path(sys.argv[1]).open("w", newline="") as output:
    writer = csv.DictWriter(output, fieldnames=rows[0])
    writer.writeheader()
    writer.writerows(rows)
print("PASS 30 synthetic FCE years: identical original outputs, finite cash, actual holder, old priority, BOP zero")
