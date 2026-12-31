"""Replay targeted checks using the fixed F raw cases and the v7 FX smoke runs."""
import argparse
from dataclasses import dataclass
import importlib
import os
from pathlib import Path
import sys

import pandas as pd

TOL = 1e-8


def check(rows, case, name, residual, limit=TOL):
    rows.append(dict(case=case, check=name, residual=float(residual),
                     tolerance=limit, result="PASS" if abs(residual) <= limit else "FAIL"))


def read(run, name):
    return pd.read_csv(run / f"{name}.csv")


def check_f(rows, root):
    facts = []
    for tag in ("ZERO", "M05"):
        case = f"X_{tag}_F_LEDGER"
        run = root / case
        ledger = read(run, "F_Rebate_Annual").set_index("year")
        detail = read(run, "F_Defer_Ledger")
        market = read(run, "Government_Market").set_index("year")
        roll = read(run, "Debt_Roll_Annual")
        roll = roll[roll.holder.eq("TOTAL")].set_index("year")
        legs = detail.groupby("year")[["executed_repayment", "executed_rebate"]].sum()
        last_source = detail.groupby("source_year").tail(1)
        max_abs = lambda values: values.abs().max()
        for leg in ("repayment", "rebate"):
            check(rows, case, f"posted_vs_memo_{leg}",
                  max_abs(ledger[f"{leg}_cash_paid" if leg == "rebate" else "repayment_paid"] - legs[f"executed_{leg}"]))
            check(rows, case, f"closing_memo_{leg}",
                  last_source[f"unexecuted_{leg}"].sum() - ledger[f"deferred_{leg}_balance"].iloc[-1])
        check(rows, case, "planned_50_50", max_abs(ledger.planned_rebate - ledger.planned_repayment))
        check(rows, case, "posted_within_opening_free",
              ((ledger.repayment_paid + ledger.rebate_cash_paid - ledger.free_cash).clip(lower=0)).max())
        check(rows, case, "rebate_arrears", max_abs(ledger.rebate_arrears_close))
        check(rows, case, "debt_extra_covers_f", (ledger.repayment_paid - roll.extra_redemption).clip(lower=0).max())
        check(rows, case, "debt_roll", max_abs(roll.identity_residual))
        for year in (2045, 2046, 2047, 2055):
            facts.append(dict(case=case, year=year, **ledger.loc[year, [
                "free_cash", "planned_repayment", "planned_rebate", "repayment_paid",
                "rebate_cash_paid", "deferred_repayment_balance", "deferred_rebate_balance"
            ]].to_dict(), cash_open=market.at[year, "government_cash_open"],
                cash_close=market.at[year, "government_cash_close"],
                ordinary_issue=roll.at[year, "new_financing_issue"],
                refunding_issue=roll.at[year, "refunding_issue"],
                debt_book_close=roll.at[year, "close"]))
    return pd.DataFrame(facts)


def check_fx(rows, root, stage):
    for flag in ("OFF", "ON"):
        case = f"X_FX_{flag}_N3"
        result = read(root/case, "ROW_Funding")
        check(rows, case, "cash_roll", result.row_fx_cash_gap.abs().max())
        check(rows, case, "periods", int(result.year.tolist() != [2027, 2028, 2029]), 0)
        check(rows, case, "bounded_conversion", (result.fx_converted - result.fx_capacity).clip(lower=0).max())
    off = read(root/"X_FX_OFF_N3", "Kernel_ON_Annual")
    on = read(root/"X_FX_ON_N3", "Kernel_ON_Annual")
    pd.testing.assert_frame_equal(on, off)
    check(rows, "FX_SMOKE", "annual_unchanged_with_zero_conversion", 0, 0)

    # Directly exercise positive flows absent from the early-year model runs.
    sys.path.insert(0, str(stage))
    os.environ.update(SPE_RESEARCH_ROW_FX_STOCK="600", SPE_RESEARCH_FX="0.63",
                      SPE_RESEARCH_IMPORT_FX="0.75", SPE_RESEARCH_FX_RECYCLE="ON")
    recovery = importlib.import_module("Research_Recovery")
    closure = importlib.import_module("Research_Closure")
    recovery.BANK[2027] = dict(equity=200, k_min=.08, assets=500, free_liq=80, liq_min=.1)
    claim = dict(payer="ROW", payee="NFC", item="exports", year=2027, out=100.)
    opening = dict(arrears=[claim.copy()], research_row_fx_cash=12.)
    closing = dict(arrears=[claim.copy()])
    done, demand, cap = recovery.convert(2028, opening, closing, stock=0.)
    check(rows, "FX_SYNTHETIC", "eligible_export_share", demand - 63.)
    check(rows, "FX_SYNTHETIC", "opening_stock_cap", cap - 12.)
    check(rows, "FX_SYNTHETIC", "invoice_reduction", closing["arrears"][0]["out"] + done[0][-1] - 100.)

    @dataclass
    class Bond:
        currency: str = "FX"
        holder: str = "FIN"
        origin: int = 2028
        face: float = 12.

    bonds, deposits, financing = [Bond()], {"ROW": 20.}, {"ROW": 0.}
    cohorts = [dict(currency="FX", holder="FIN", origin=2028, closing=12.,
                    principal_due=0., principal_paid=0.)]
    result = {"ledger": [(2028, "NFC", "ROW", "import_content", "JPY", 8.)]}
    q, _ = closure.import_settlement(result, deposits, financing, bonds, cohorts, 600.)
    for name, value in (("import_share", q-6), ("row_yen_debit", deposits["ROW"]-14),
                        ("bond_face_reduction", bonds[0].face-6),
                        ("cohort_principal", cohorts[0]["principal_paid"]-6)):
        check(rows, "FX_SYNTHETIC", name, value)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("f_raw", "fx_raw", "fx_stage", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    rows = []
    check_f(rows, args.f_raw).to_csv(args.output/"F_Trace.csv", index=False)
    check_fx(rows, args.fx_raw, args.fx_stage)
    result = pd.DataFrame(rows)
    result.to_csv(args.output/"Checks.csv", index=False)
    print(result.groupby(["case", "result"]).size())
    raise SystemExit(not result.result.eq("PASS").all())
