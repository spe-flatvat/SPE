"""Recompute ROW and NFC diagnostics from pinned accepted-path outputs."""
import argparse
from pathlib import Path

import pandas as pd

KEY = ["case", "year"]
TOL = 1e-8
PRIMARY_CASES = {"TIME_SQ", "TIME_F", "TIME_N3", "TIME_BOTH"}


def run(work, claude, out):
    out.mkdir(parents=True, exist_ok=True)
    source = pd.read_csv(work / "NFC_Cash_Sources.csv")
    assert not source.duplicated(KEY + ["settlement_row"]).any()
    assert source.paid.between(-TOL, source.accrued + TOL).all()
    timing = pd.read_csv(work / "Accepted_Timing.csv").set_index(KEY)
    assert len(timing) == 30 and timing.index.is_unique
    invoice = pd.read_csv(claude / "Export_Settlement_Trace.csv").set_index(KEY)
    assert invoice.index.is_unique and set(invoice.index) == set(timing.index)

    def aggregate(payer, payee, item, field):
        rows = source[source.payer.eq(payer) & source.payee.eq(payee)]
        if item is not None:
            rows = rows[rows.item.eq(item)]
        return rows.groupby(KEY)[field].sum().reindex(timing.index, fill_value=0.)

    export = aggregate("ROW", "NFC", "exports", "accrued")
    export_cash = aggregate("ROW", "NFC", "exports", "paid")
    import_accrued = aggregate("NFC", "ROW", "import_content_of_exports", "accrued")
    import_cash = aggregate("NFC", "ROW", "import_content_of_exports", "paid")
    all_import_cash = aggregate("NFC", "ROW", None, "paid")
    unpaid = export - export_cash
    deposit_residual = (
        timing.closing_nfc_deposit - timing.opening_nfc_deposit
        - timing.nfc_ledger_cash_net - timing.nfc_ledger_repayment_net
        - timing.nfc_ledger_financing_net
    )
    r2 = (
        timing.r2_deposit_at_evaluation + timing.r2_add_back_principal
        - timing.r2_excluded_gross_loan_draw
    ).clip(lower=0)
    checks = {
        "Claude export invoice": export - invoice.export_accrued,
        "Claude export cash": export_cash - invoice.export_cash_paid,
        "Claude linked import cash": import_cash - invoice.nfc_to_row_import_content_of_exports_paid,
        "linked import cash within invoice": (import_cash - import_accrued).clip(lower=0),
        "NFC deposit roll": deposit_residual,
        "R2 funding identity": r2 - timing.repayment_funds_nfc,
        "current invoice net ledger": timing.nfc_invoice_receipts - timing.nfc_invoice_disbursements - timing.nfc_ledger_cash_net,
    }
    assert invoice.terms.eq("UNIDENTIFIED").all() and invoice.cap.eq(0).all()
    assert invoice.seller_consents.eq(False).all()
    check = pd.DataFrame(
        [(name, len(values), values.abs().max(), TOL) for name, values in checks.items()],
        columns=["check", "observations", "max_abs_residual", "tolerance"],
    )
    check["pass"] = check.max_abs_residual.le(TOL)
    if not check["pass"].all():
        raise ValueError(check.to_string(index=False))
    check.to_csv(out / "Checks.csv", index=False)
    result = pd.DataFrame(
        dict(export_invoice=export, current_export_cash=export_cash, gross_current_export_gap=unpaid,
             linked_import_invoice=import_accrued, linked_import_cash=import_cash,
             linked_import_unpaid=import_accrued - import_cash,
             all_current_cash_from_nfc_to_row=all_import_cash,
             potential_linked_gross_match=pd.concat([unpaid, import_cash], axis=1).min(axis=1),
             executed_setoff=0., potential_reduction_in_row_receipts=import_cash,
             credit_cap=invoice.cap, terms=invoice.terms, seller_consents=invoice.seller_consents,
             old_export_cash_to_actual_holder=float("nan"), cash_source="FIXED_ACCEPTED_CURRENT_INVOICES")
    )
    result.join(timing[[
        "opening_nfc_deposit", "closing_nfc_deposit", "trial_operating_cash_at_accepted_point",
        "nfc_ledger_cash_net", "nfc_ledger_repayment_net", "nfc_ledger_financing_net",
        "repayment_funds_nfc", "principal_paid_nfc", "closing_overdue_nfc",
        "credit_requested", "credit_approved", "credit_executed",
    ]]).to_csv(out / "Settlement_Window.csv")
    result.groupby(level="case")[["export_invoice", "current_export_cash", "gross_current_export_gap",
                                  "linked_import_cash", "potential_linked_gross_match"]].sum().to_csv(
        out / "Window_Sums.csv")
    annual = pd.read_csv(work / "Live_Annual.csv")
    assert not annual.duplicated(KEY).any() and len(annual) == 180
    comparison = pd.read_csv(work / "Annual.csv")
    row_columns = [c for c in comparison if c.startswith("ROW_")]
    baseline = comparison[["series", "year", *row_columns]].rename(columns={"series": "fixed_comparator"})
    main = annual.case.isin(PRIMARY_CASES)
    annual = pd.concat([annual[main].merge(baseline, validate="one_to_one"),
                        annual[~main]], ignore_index=True)
    annual["run_type"] = "FIXED_PRIOR_NATIVE_PATH_REUSED"
    annual.sort_values(KEY).to_csv(out / "Fixed_Annual.csv", index=False)
    pd.read_csv(work / "Branches_2041.csv").assign(
        run_type="FIXED_PRIOR_NATIVE_BRANCH_REUSED"
    ).to_csv(out / "Fixed_Branches_2041.csv", index=False)
    print(f"{len(checks) * len(timing)} numeric assertions; {len(annual)} reused annual rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("work", "claude", "out"):
        parser.add_argument(arg, type=Path)
    paths = parser.parse_args()
    run(paths.work, paths.claude, paths.out)
