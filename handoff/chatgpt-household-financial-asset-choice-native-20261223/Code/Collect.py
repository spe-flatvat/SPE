"""Validate committed years and assemble the annual policy table."""
import argparse
import ast
import hashlib
from pathlib import Path

import pandas as pd

TOL = 1e-8
REFERENCES = dict(HH_SQ="SSQ", HH_F="SF", HH_N3="SN3", HH_BOTH="SBOTH",
                  HH_RSQ="SRSQ", HH_RF="SRF", HH_RN3="SRN3", HH_RBOTH="SRBOTH")
OUTCOMES = ("real_gdp", "gdp_nominal", "gg_pb", "gg_debt", "HH_saving", "AP_HH",
            "AP_ROW", "AR_ROW", "I_firm", "cash_delivery_gdp_expenditure", "HH_os")


def read(directory, name):
    return pd.read_csv(directory / (name + ".csv"), float_precision="round_trip", low_memory=False)


def hashes(directory):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.glob("*.csv")}


def identity(actual, expected, label):
    left, right = hashes(actual), hashes(expected)
    if not left or not right:
        raise ValueError((label, "missing raw outputs"))
    names = left.keys() | right.keys()
    return [dict(check=label, file=name, actual=left.get(name), reference=right.get(name),
                 match=left.get(name) == right.get(name)) for name in sorted(names)]


def main():
    parser = argparse.ArgumentParser()
    for name in ("runs", "fixed_runs", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--representative", action="store_true")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    pairs = identity(args.runs/"HH_OFF", args.fixed_runs/"SSQ", "OFF_FIXED")
    pairs += identity(args.runs/"HH_SQ_REPEAT", args.runs/"HH_SQ", "ON_REPEAT")
    identities = pd.DataFrame(pairs)
    identities.to_csv(args.out/"Byte_Identity.csv", index=False)
    if not identities.match.all():
        raise ValueError("raw CSV identity failure")
    records, execution, checks, deltas, postings, pending = [], [], [], [], [], []
    cases = {"HH_SQ": "SSQ"} if args.representative else REFERENCES
    for case, reference in cases.items():
        p = args.runs/case
        if not (p/"HH_Asset_Annual.csv").exists():
            execution.append(dict(case=case, reference=reference, count=0, status="NO_COMMITTED_CSV"))
            continue
        hh = read(p, "HH_Asset_Annual").set_index("year")
        stock = read(p, "Balance_Sheets")
        budgets = read(p, "Cash_Annual").set_index("year")
        model = read(p, "Kernel_ON_Annual").set_index("year")
        credit = read(p, "Credit_Annual").set_index("year")
        market = read(p, "Government_Market").set_index("year")
        entries = read(p, "Government_Bond_Entries")
        annual = hh.join(model[list(OUTCOMES)]).join(
            credit[["approved_hh", "executed_hh", "approved_nfc", "executed_nfc", "arrears_hh_close"]])
        assert list(annual.index) == list(model.index) == list(range(2026, 2026+len(annual)))

        def check(name, values):
            values = pd.Series(values).dropna()
            maximum = values.abs().max()
            checks.append(dict(case=case, check=name, observations=len(values), max_residual=maximum,
                               passed=bool(len(values) and maximum <= TOL)))

        for instrument in ("DEP", "BOND", "FUND", "LOAN", "OTHER"):
            positions = stock[(stock.sector == "HH") & (stock.instrument == instrument)].set_index("year")
            for key in ("open_asset", "open_liability", "close_asset", "close_liability", "revaluation"):
                annual[f"hh_{instrument.lower()}_{key}"] = positions[key]
            check(f"{instrument}_asset_carry", positions.open_asset-positions.close_asset.shift())
            check(f"{instrument}_liability_carry", positions.open_liability-positions.close_liability.shift())
        for key in ("hh_equity", "hh_foreign_security"):
            annual[f"{key}_opening"] = None
            annual[f"{key}_closing"] = None
        annual["other_scope"] = "OTHER_COMPOSITE_EQUITY_FOREIGN_UNIDENTIFIED"
        annual["cash_receipts_scope"] = "CURRENT_PAID_LEDGER_HH"
        annual["hh_old_cash_receipts"] = read(p, "repayments").query("payee == 'HH'").groupby("year").paid.sum()
        annual["cash_non_living_outflow"] = annual.other_current_paid+annual.old_paid
        annual["row_deposits_close"] = budgets.dep_ROW
        annual["all_payables_close"] = budgets.payables_close
        annual["bop_auto_financing"] = budgets.bop_ca_financed
        annual["total_issue_placed"] = market.settled
        annual["government_unraised"] = market.unraised
        for name in ("ROW_Funding", "ROW_Capacity"):
            if (p/(name+".csv")).is_file():
                row = read(p, name).set_index("year")
                annual = annual.join(row.add_prefix(name.lower()+"_"))
        consolidated = stock[stock.instrument.isin(["DEP", "LOAN", "BOND", "FUND"])].groupby(
            ["year", "instrument"])[["close_asset", "close_liability"]].sum()
        check("assets_liabilities", consolidated.close_asset-consolidated.close_liability)
        check("deposit_to_balance_sheet", annual.deposit_close-annual.hh_dep_close_asset)
        journal = read(p, "accounting_journal").query("sector == 'HH'").set_index("year")
        annual["household_financing_net"] = journal.financing_net
        annual["household_old_cash_net"] = journal.repayment_net
        annual["household_operating_net"] = journal.cash_net
        check("household_cash_bridge", annual.deposit_close-annual.deposit_open-
              journal.cash_net-journal.repayment_net-journal.financing_net)
        check("deposit_nonnegative", annual.deposit_close.clip(upper=0))
        check("purchase_cash_conservation", hh.investable-hh.bond_executed-hh.investable_cash_retained)
        check("purchase_cap", (hh.bond_executed-hh[["bond_demand", "bond_supply", "bond_approval",
                                                    "investable"]].min(axis=1)).clip(lower=0))
        check("asset_demand_execution", hh.bond_demand-hh.bond_unmet-hh.bond_executed)
        check("unidentified_execution", hh.foreign_executed+hh.equity_executed)
        check("purchase_posted", hh.bond_executed-market.hh_actual.reindex(hh.index, fill_value=0.))
        postings.append(entries.assign(case=case))
        totals = entries.groupby(["year", "instrument", "side"]).delta.sum().unstack(fill_value=0.)
        check("placement_counterparty_balance", totals.A-totals.L)
        household_entries = entries[(entries.sector == "HH") & (entries.side == "A")]
        posted = household_entries.groupby(["year", "instrument"]).delta.sum().unstack(fill_value=0.)
        check("purchase_posted_asset", hh.bond_executed-posted["BOND"].reindex(hh.index, fill_value=0.))
        check("purchase_posted_cash", hh.bond_executed+posted["DEP"].reindex(hh.index, fill_value=0.))
        fixed_funding = args.fixed_runs/reference/"ROW_Funding.csv"
        if fixed_funding.exists() and (p/"ROW_Funding.csv").exists():
            current_row = read(p, "ROW_Funding").set_index("year")
            fixed_row = read(args.fixed_runs/reference, "ROW_Funding").set_index("year")
            same = current_row.index.intersection(fixed_row.index)
            check("fixed_row_contract", current_row.loc[same, "agreement"]-fixed_row.loc[same, "agreement"])
            check("row_cash_delivery", current_row.hh_cash_debit-current_row.row_cash_receipt)
            check("row_cash_to_enterprise", current_row.row_cash_receipt-current_row.nfc_cash_credit)
        check("issued_within_envelope", (market.settled-market.offer).clip(lower=0))
        check("no_boj_auto_underwriting", market.boj_underwriting)
        check("no_bop_auto_financing", budgets.bop_ca_financed)
        check("gdp_expenditure", model.gdp_nominal-model.cash_delivery_gdp_expenditure)
        last = int(hh.index.max())
        iterations = read(p, "Iterations")
        failed = iterations[iterations.year > last]
        stop = failed.iloc[-1] if len(failed) else None
        if stop is not None:
            pending.append(stop.to_frame().T.assign(case=case))
        execution.append(dict(case=case, reference=reference, count=len(annual), last=last,
                              status="COMPLETE" if last == 2055 else "LIMITED_STOP",
                              stopped_year=None if stop is None else int(stop.year),
                              last_iteration=None if stop is None else int(stop.iteration),
                              branch=None if stop is None else stop.branch,
                              max_map_residual=None if stop is None else max(map(abs, ast.literal_eval(stop.residual_vector))),
                              finance_residual=None if stop is None else stop.cash_fiscal_delta,
                              last_committed_credit_binding=None if stop is None else credit.iloc[-1].binding))
        records.append(annual.reset_index().assign(case=case, fixed_case=reference))
        base = read(args.fixed_runs/reference, "Kernel_ON_Annual").set_index("year")
        compare = annual[list(OUTCOMES)].subtract(base[list(OUTCOMES)], fill_value=None).dropna(how="all")
        deltas.append(compare.reset_index().assign(case=case, fixed_case=reference))
    pd.DataFrame(execution).to_csv(args.out/"Execution.csv", index=False)
    verified = pd.DataFrame(checks)
    verified.to_csv(args.out/"Checks.csv", index=False)
    if records:
        pd.concat(records, ignore_index=True).to_csv(args.out/"Annual.csv", index=False)
        pd.concat(deltas, ignore_index=True).to_csv(args.out/"Annual_Differences.csv", index=False)
        pd.concat(postings, ignore_index=True).to_csv(args.out/"Government_Bond_Entries.csv", index=False)
    if pending:
        pd.concat(pending, ignore_index=True).to_csv(args.out/"Unaccepted_Final_Trial.csv", index=False)
    if not records or not verified.passed.all():
        raise ValueError("annual verification failure")
    representative = records[0]
    if len(representative) != 30 or representative.bond_executed.sum() <= TOL:
        raise ValueError("representative gate: needs 30 accepted years and positive domestic execution")


if __name__ == "__main__":
    main()
