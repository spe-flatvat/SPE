"""Collect the native diagnostic replays, keeping fixed economics and observed postings distinct."""
import argparse
import hashlib
from pathlib import Path

import pandas as pd

CASES = {"ROW_SQ": "TIME_SQ", "ROW_F": "TIME_F", "ROW_N3": "TIME_N3", "ROW_BOTH": "TIME_BOTH"}
TOL = 1e-8


def run(runs, fixed, out):
    out.mkdir(parents=True, exist_ok=True)
    baseline = pd.read_csv(fixed / "Live_Annual.csv", float_precision="round_trip")
    prior_branch = pd.read_csv(fixed / "Branches_2041.csv", float_precision="round_trip").set_index("case")
    checks, byte_checks, frames, ann, branches = [], [], [], [], []

    def read(case, book):
        return pd.read_csv(runs / case / (book + ".csv"), float_precision="round_trip", low_memory=False)

    def check(case, name, discrepancies, tolerance=TOL):
        x = pd.Series(discrepancies, dtype=float).abs()
        checks.append((case, name, len(x), x.max(), tolerance, bool(len(x) and x.le(tolerance).all())))

    for case, comparator in CASES.items():
        annual = read(case, "Kernel_ON_Annual").set_index("year")
        assert annual.index.tolist() == list(range(2026, 2056))
        base = baseline[baseline.case.eq(comparator)].set_index("year")
        subset = [k for k in base if k in annual]
        for k in subset:
            fixed_values = base[k].dropna()
            check(case, "fixed replay " + k, annual.loc[fixed_values.index, k] - fixed_values, 0.)
        out_annual = annual[subset].copy()
        scopes = read(case, "Native_Government_Scopes")
        out_annual["uncovered_need"] = scopes.groupby("year").funding_uncovered.sum()
        credit = read(case, "Credit_Annual").set_index("year")
        for k in ("arrears_nfc_close", "principal_nfc", "approved_nfc", "executed_nfc", "signed_liquidity_at_screen"):
            out_annual[k] = credit[k]
        check(case, "fixed fiscal uncovered", (out_annual.uncovered_need - base.uncovered_need).dropna(), 0.)
        for k in ("arrears_nfc_close", "principal_nfc", "approved_nfc", "executed_nfc"):
            check(case, "fixed credit " + k, (out_annual[k] - base[k]).dropna(), 0.)
        ann.append(out_annual.assign(case=case, fixed_case=comparator, experiment="OBSERVATION_ONLY").reset_index())

        t = read(case, "Intraperiod_Accepted").set_index("year")
        assert t.index.tolist() == list(range(2027, 2056))
        ledger = read(case, "ledger")
        servicing = read(case, "row_servicing")
        cash = read(case, "Cash_Annual").set_index("year")
        journal = read(case, "accounting_journal")
        bs = read(case, "Balance_Sheets")
        check(case, "no BOP funding", cash.bop_ca_financed, 0.)
        check(case, "ROW bilateral roll", servicing.residual)
        check(case, "current invoice overpayment", (ledger.paid - ledger.accrued).clip(lower=0))
        check(case, "no unauthorized setoff", read(case, "trade_offset").symmetric_setoff, 0.)
        check(case, "nonnegative ROW deposits", (-t.row_closing_model_deposit).clip(lower=0))
        check(case, "NFC principal bounded by due", (t.principal_paid_nfc - t.contract_total_due_nfc).clip(lower=0))
        check(case, "NFC principal bounded by funds", (t.principal_paid_nfc - t.repayment_funds_nfc).clip(lower=0))
        row_only = servicing[servicing.debtor.eq("ROW")]
        vintage = row_only[row_only.item.eq("exports")].groupby("year")
        old_export = vintage.old_repaid.sum().reindex(t.index, fill_value=0.)
        out_t = t[[k for k in t if k.startswith("row_") or k in (
            "opening_nfc_deposit", "closing_nfc_deposit", "trial_operating_cash_at_accepted_point",
            "principal_paid_nfc", "repayment_funds_nfc", "contract_total_due_nfc", "closing_overdue_nfc",
            "contemporaneous_investment", "credit_requested", "credit_approved", "credit_executed")]].copy()
        check(case, "old ROW cash equals servicing", t.row_old_all_cash_disbursed
              - row_only.groupby("year").old_repaid.sum().reindex(t.index, fill_value=0.))
        check(case, "old export recovery holder split", t.row_old_export_cash_received_by_nfc
              + t.row_old_export_cash_received_by_fin + t.row_old_export_cash_received_by_other - old_export)
        for k in ("unpaid_open", "new_unpaid", "unpaid_close"):
            out_t["row_export_" + k] = vintage[k].sum().reindex(t.index, fill_value=0.)
        row_j = journal[journal.sector.eq("ROW")].set_index("year").loc[t.index]
        nfc_j = journal[journal.sector.eq("NFC")].set_index("year").loc[t.index]
        check(case, "ROW deposit roll", t.row_closing_model_deposit - t.row_opening_model_deposit
              - row_j.cash_net - row_j.repayment_net - row_j.financing_net)
        check(case, "NFC deposit roll", t.closing_nfc_deposit - t.opening_nfc_deposit
              - nfc_j.cash_net - nfc_j.repayment_net - nfc_j.financing_net)
        out_t = out_t.join(row_j[["financing_net", "repayment_net"]].add_prefix("row_journal_"))
        out_t = out_t.join(nfc_j[["cash_net", "repayment_net", "financing_net"]].add_prefix("nfc_journal_"))
        row_bs = bs[bs.sector.eq("ROW")].pivot(index="year", columns="instrument",
                                               values=["close_asset", "close_liability"])
        row_bs.columns = ["row_" + inst + "_" + measure for measure, inst in row_bs.columns]
        out_t = out_t.join(row_bs)
        all_bs = bs[bs.instrument.isin(["DEP", "LOAN", "BOND", "FUND"])].groupby(
            ["year", "instrument"])[["close_asset", "close_liability"]].sum()
        check(case, "balance sheet counterpart", all_bs.close_asset - all_bs.close_liability)
        out_t["row_current_cash_unpaid_exports"] = out_t.row_current_export_invoice - out_t.row_current_export_cash
        out_t["row_linked_setoff_shadow_upper"] = out_t[
            ["row_current_cash_unpaid_exports", "row_linked_import_cash"]].min(axis=1)
        anchor_ledger = ledger[ledger.year.eq(2026)]
        anchor_dep = bs[bs.year.eq(2026) & bs.sector.eq("ROW") & bs.instrument.eq("DEP")].iloc[0]
        anchor_exports = anchor_ledger[(anchor_ledger.payer == "ROW") & (anchor_ledger.item == "exports")]
        anchor_imports = anchor_ledger[(anchor_ledger.payee == "ROW")
                                       & (anchor_ledger.item == "import_content_of_exports")]
        anchor_vintage = row_only.loc[row_only.year.eq(2026) & row_only.item.eq("exports"),
                                      ["unpaid_open", "new_unpaid", "old_repaid", "unpaid_close"]].sum()
        check(case, "no opening vintage recovery at fixed anchor", [anchor_vintage.old_repaid], 0.)
        anchor_data = {
            "row_opening_model_deposit": anchor_dep.open_asset,
            "row_closing_model_deposit": anchor_dep.close_asset,
            "row_current_cash_net": anchor_ledger.loc[anchor_ledger.payee.eq("ROW"), "paid"].sum()
                                    - anchor_ledger.loc[anchor_ledger.payer.eq("ROW"), "paid"].sum(),
            "row_current_export_invoice": anchor_exports.accrued.sum(),
            "row_current_export_cash": anchor_exports.paid.sum(),
            "row_linked_import_invoice": anchor_imports.accrued.sum(),
            "row_linked_import_cash": anchor_imports.paid.sum(),
            "row_bop_auto_funding": cash.at[2026, "bop_ca_financed"],
            **{"row_export_" + k: anchor_vintage[k] for k in ("unpaid_open", "new_unpaid", "unpaid_close")},
            **row_bs.loc[2026].to_dict(),
        }
        anchor_data["row_current_cash_unpaid_exports"] = (anchor_data["row_current_export_invoice"]
                                                         - anchor_data["row_current_export_cash"])
        anchor_data["row_linked_setoff_shadow_upper"] = min(anchor_data["row_current_cash_unpaid_exports"],
                                                         anchor_data["row_linked_import_cash"])
        out_t["source_stage"] = "ACCEPTED_NATIVE_EVALUATION"
        anchor_frame = pd.DataFrame([{**anchor_data, "source_stage": "FIXED_ANCHOR_LEDGER"}],
                                    index=pd.Index([2026], name="year"))
        out_t = pd.concat([anchor_frame, out_t]).rename_axis("year")
        frames.append(out_t.assign(case=case, fixed_case=comparator, experiment="OBSERVATION_ONLY").reset_index())
        hit = read(case, "Debt_Solver_2041").query("committed == True")
        assert len(hit) == 1 and hit.iloc[0].active == prior_branch.at[comparator, "active"]
        for residual in ("residual", "cash_residual", "expenditure_residual"):
            check(case, "2041 " + residual, hit[residual])
        branches.append(hit.assign(case=case, fixed_case=comparator,
                                   experiment="OBSERVATION_ONLY", seed=1.0))

    def hashes(case):
        return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (runs / case).glob("*.csv")}

    on = hashes("ROW_BOTH")
    for case in ("ROW_BOTH_OFF", "ROW_BOTH_REPEAT"):
        other = hashes(case)
        assert set(on) == set(other)
        exclude = {"Intraperiod_Accepted.csv", "Intraperiod_NFC_Cash.csv"} if case.endswith("OFF") else set()
        for p in sorted(set(on) - exclude):
            byte_checks.append((case, p, on[p], other[p], on[p] == other[p]))
    check_table = pd.DataFrame(checks, columns=["case", "check", "observations", "max_abs", "tolerance", "pass"])
    byte_table = pd.DataFrame(byte_checks, columns=["case", "file", "reference_sha256", "comparison_sha256", "match"])
    check_table.to_csv(out / "Native_Checks.csv", index=False)
    byte_table.to_csv(out / "Native_Byte_Identity.csv", index=False)
    assert check_table["pass"].all(), check_table[~check_table["pass"]].to_string(index=False)
    assert byte_table["match"].all(), byte_table[~byte_table["match"]].to_string(index=False)
    for name, tables in (("Native_Annual", ann), ("Native_ROW_NFC", frames), ("Native_Branches_2041", branches)):
        pd.concat(tables, ignore_index=True).to_csv(out / (name + ".csv"), index=False)
    print(check_table.groupby("case")["pass"].agg(["count", "sum"]))
    print(byte_table.groupby("case")["match"].agg(["count", "sum"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("runs", "fixed", "out"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    run(args.runs, args.fixed, args.out)
