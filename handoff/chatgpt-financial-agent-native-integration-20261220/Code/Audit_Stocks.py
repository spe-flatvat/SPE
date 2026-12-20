"""Reconcile the latest JOINT stocks with same-run financial transactions."""
import argparse
from pathlib import Path

import pandas as pd


TOL = 1e-8


def audit(run):
    stocks = pd.read_csv(run / "Balance_Sheets.csv")
    movements = pd.read_csv(run / "Financial_Movements.csv")
    rows = []
    prior = {}
    for year, part in stocks.groupby("year"):
        current = movements[movements.year == year].set_index("sector")
        for instrument, side, transaction in (
            ("LOAN", "asset", current.loan_draw.sum() - current.loan_repay.sum()),
            ("BOND", "asset", current.bond_issue.sum() - current.nonfin_bond_purchase.sum()),
            ("DEP", "liability", None),
        ):
            matched = part[part.instrument == instrument].set_index("sector")
            fin = matched.loc["FIN"]
            counterpart = matched.drop("FIN")
            if instrument == "DEP":
                transaction = counterpart.flow.sum()
            opposite = "liability" if side == "asset" else "asset"
            open_other = counterpart[f"open_{opposite}"].sum()
            close_other = counterpart[f"close_{opposite}"].sum()
            if instrument == "BOND":
                open_other -= counterpart.open_asset.sum()
                close_other -= counterpart.close_asset.sum()
            opening = fin[f"open_{side}"]
            closing = fin[f"close_{side}"]
            # The paired holdings ledger supplies deposit valuation; FIN's
            # derived holdings have no separate valuation entry.
            revaluation = counterpart.revaluation.sum() if instrument == "DEP" else fin.revaluation
            residual = closing - opening - transaction - revaluation
            continuity = opening - prior[instrument] if instrument in prior else None
            errors = [opening - open_other, closing - close_other, residual]
            if continuity is not None:
                errors.append(continuity)
            rows.append(dict(year=year, instrument=instrument, side=side,
                             opening=opening, transaction=transaction, revaluation=revaluation,
                             closing=closing, opening_counterparty_residual=errors[0],
                             closing_counterparty_residual=errors[1], stock_flow_residual=residual,
                             previous_close_residual=continuity,
                             status="PASS" if max(map(abs, errors)) <= TOL else "UNRECONCILED"))
            prior[instrument] = closing
        rows.append(dict(year=year, instrument="SETTLEMENT_RESERVES", side="asset",
                         status="UNIDENTIFIED_IN_JOINT_LEDGER"))
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = audit(args.run)
    result.to_csv(args.output, index=False)
    print(result.groupby(["instrument", "status"]).size().to_string())
    if (result.status == "UNRECONCILED").any():
        raise SystemExit(1)


if __name__ == "__main__":
    main()
