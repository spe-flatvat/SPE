"""Collect new accepted paths and compare representative raw CSV bytes."""
import hashlib
from pathlib import Path
import sys

import pandas as pd

CASES = {
    "EF_SQ": ("ROW_SQ", 1.),
    "EF_F": ("ROW_F", 1.),
    "EF_N3": ("ROW_N3", 1.),
    "EF_BOTH": ("ROW_BOTH", 1.),
    "EF_BOTH_08": ("ROW_BOTH", .8),
    "EF_BOTH_09": ("ROW_BOTH", .9),
}
YEARS = list(range(2026, 2056))
NEW = {"External_Finance_Annual.csv", "External_Finance_Journal.csv"}
TOL = 1e-6


def read(folder, name):
    return pd.read_csv(folder / (name + ".csv"), float_precision="round_trip", low_memory=False)


def hashes(directory):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.glob("*.csv")}


def collect(runs, baseline_runs, fixed, out):
    fixed_annual = read(fixed, "Native_Annual")
    work_hashes = read(fixed, "Native_Byte_Identity").query("case == 'ROW_BOTH_REPEAT'")
    byte_checks = []
    reference = hashes(runs / "EF_BOTH")
    assert len(reference) > 2
    for case, folder, skip in (
        ("FIXED_REPLAY", baseline_runs / "ROW_BOTH", NEW),
        ("OFF", runs / "EF_BOTH_OFF", NEW),
        ("REPEAT", runs / "EF_BOTH_REPEAT", set()),
    ):
        other = hashes(folder)
        assert set(reference) - skip == set(other)
        for name in sorted(other):
            byte_checks.append((case, name, reference[name], other[name], reference[name] == other[name]))
    for line in work_hashes.itertuples(index=False):
        actual = reference[line.file]
        byte_checks.append(("FIXED_WORK_SHA256", line.file, line.reference_sha256, actual, actual == line.reference_sha256))
    byte_report = pd.DataFrame(byte_checks, columns=["check", "file", "reference_sha256", "actual_sha256", "match"])
    byte_report.to_csv(out / "Byte_Identity.csv", index=False)
    assert byte_report.match.all(), byte_report[~byte_report.match]

    annual, journal, branch, checks = [], [], [], []
    for case, (source_case, seed) in CASES.items():
        folder = runs / case
        trace = read(folder, "External_Finance_Annual")
        book = read(folder, "External_Finance_Journal")
        assert trace.year.tolist() == YEARS[1:]
        assert not book.duplicated(["year", "debtor", "holder", "vintage"]).any()
        assert book.residual.abs().le(TOL).all()
        assert book.fx_valuation.isna().all() and book.other_change.isna().all()
        scope = book.groupby(["year", "vintage", "holder"])[["opening", "closing"]].sum().unstack([1, 2], fill_value=0.)
        scope = scope.fillna(0.)
        continuous = (scope["opening"].iloc[1:].to_numpy() - scope["closing"].iloc[:-1].to_numpy())
        assert abs(continuous).max() <= TOL
        assert read(folder, "Cash_Annual").bop_ca_financed.eq(0.).all()
        checks.append(dict(case=case, vintage_rows=len(book), annual_roll_max_abs=book.residual.abs().max(),
                           continuity_max_abs=abs(continuous).max(), tolerance=TOL, status="PASS"))
        analysis = read(folder, "Kernel_ON_Annual").set_index("year")
        assert analysis.index.tolist() == YEARS
        prior = fixed_annual[fixed_annual.case.eq(source_case)].set_index("year")
        measures = [k for k in prior if k in analysis]
        if seed == 1.:
            for metric in measures:
                values = prior[metric].dropna()
                assert analysis.loc[values.index, metric].eq(values).all(), (case, metric)
        analysis = analysis[measures].join(trace.set_index("year"))
        native = read(folder, "Intraperiod_Accepted").set_index("year")
        native_columns = (
            "opening_nfc_deposit", "closing_nfc_deposit", "row_opening_model_deposit",
            "row_closing_model_deposit", "repayment_funds_nfc", "screen_reserve_proxy",
            "screen_bank_deposits", "screen_signed_liquidity", "closing_bank_deposits",
            "trial_operating_cash_at_accepted_point", "row_linked_import_cash", "row_bop_auto_funding",
        )
        analysis = analysis.join(native[list(native_columns)])
        cash = read(folder, "Cash_Annual").set_index("year")
        servicing = read(folder, "row_servicing").query("debtor == 'ROW' and item == 'exports'")
        close = servicing.groupby("year").unpaid_close.sum().reindex(YEARS, fill_value=0.)
        assert (analysis.closing_export_claim.dropna() - close.loc[YEARS[1:]]).abs().le(TOL).all()
        analysis.loc[2026, "closing_export_claim"] = close.loc[2026]
        for sector, column in (("HH","closing_hh_deposit"), ("NFC","closing_nfc_deposit"),
                               ("ROW","row_closing_model_deposit")):
            analysis.loc[2026, column] = cash.at[2026, "dep_" + sector]
        analysis.loc[2026, "row_bop_auto_funding"] = cash.at[2026, "bop_ca_financed"]
        credit = read(folder, "Credit_Annual").set_index("year")
        for k in ("demand_nfc", "principal_nfc", "arrears_nfc_close", "approved_nfc", "executed_nfc"):
            analysis[k] = credit[k]
        fiscal = read(folder, "Native_Government_Scopes")
        analysis["uncovered_need"] = fiscal.groupby("year").funding_uncovered.sum()
        hit = read(folder, "Debt_Solver_2041").query("committed == True")
        assert len(hit) == 1
        branch.append(hit.assign(case=case, seed=seed))
        annual.append(analysis.reset_index().assign(case=case, seed=seed, mode="OBSERVATION_ONLY"))
        journal.append(book.assign(case=case, seed=seed))
    comparison = pd.concat(annual, ignore_index=True).set_index(["case", "year"])
    differences = []
    for case in CASES:
        reference_case = "EF_BOTH" if case.endswith(("_08", "_09")) else "EF_SQ"
        current = comparison.loc[case].select_dtypes("number").drop(columns="seed")
        delta = current - comparison.loc[reference_case, current.columns]
        differences.append(delta.reset_index().assign(case=case, reference_case=reference_case))
    for name, frames in (("Annual", annual), ("Annual_Differences", differences), ("Export_Claim_Journal", journal), ("Branches_2041", branch)):
        pd.concat(frames, ignore_index=True).to_csv(out / (name + ".csv"), index=False)
    pd.DataFrame(checks).to_csv(out / "Checks.csv", index=False)


if __name__ == "__main__":
    collect(*map(Path, sys.argv[1:]))
