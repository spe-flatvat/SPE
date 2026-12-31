"""Read accepted SPE outputs, verify reused originals, and summarize calibration cases."""

import argparse
import hashlib
import importlib.util
from pathlib import Path

import pandas as pd


FILES = (
    "Kernel_ON_Annual", "Volume_Measure_Annual", "Credit_Annual",
    "External_Finance_Annual", "Price_Volume_Annual", "Government_Market",
    "Iterations", "Opening_Counterpart_Checks", "Opening_BS_Native",
    "Claim_Roll", "enterprise_profit", "ledger",
)


def digest(path):
    data = path.read_bytes()
    return len(data), hashlib.sha256(data).hexdigest()


def rows_for(runtime, run):
    return runtime / "runs" / ("X_" + run)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prior_delivery", type=Path)
    parser.add_argument("prior_runtime_root", type=Path)
    parser.add_argument("runtime", type=Path)
    parser.add_argument("delivery", type=Path)
    parser.add_argument("--import-runtime", type=Path)
    parser.add_argument("--prior-checkpoint-data", type=Path)
    args = parser.parse_args()
    out = args.delivery / "data"
    out.mkdir(exist_ok=True)

    spec = importlib.util.spec_from_file_location(
        "prior_analysis", args.prior_delivery / "code/Analyze.py"
    )
    prior = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prior)
    index = pd.read_csv(args.prior_delivery / "data/Raw_Index.csv")
    index = index.set_index(["runtime", "path_under_runtime_root"], verify_integrity=True)
    all_cases = [
        (args.prior_runtime_root / "finalrun", f"NEW50_{policy}", policy, 2075, True)
        for policy in ("SQ", "F", "N3")
    ]
    all_cases.append((args.prior_runtime_root / "n3sens", "INV_ONLY_N3", "N3", 2075, True))
    all_cases += [
        (args.runtime, case, policy, end, False)
        for case, policy, end in [
            ("PRICE_ONLY_N3", "N3", 2075), ("EXPORT_ONLY_N3", "N3", 2075),
            ("PRICE_TRADE_RETRY_N3", "N3", 2075),
            *((f"PRICE_TRADE_{p}", p, 2075) for p in ("SQ", "F", "N3")),
            *((f"PRICE_TRADE30_{p}", p, 2056) for p in ("SQ", "F", "N3")),
        ]
    ]
    if args.import_runtime:
        all_cases += [
            (args.import_runtime, case, policy, end, False)
            for case, policy, end in [
                ("TRADE_ONLY_N3", "N3", 2075), ("IMPORT_OFF_SQ", "SQ", 2030),
                ("INTEGRATED_RETRY_N3", "N3", 2075),
                *((f"INTEGRATED_{p}", p, 2075) for p in ("SQ", "F", "N3")),
                *((f"INTEGRATED30_{p}", p, 2056) for p in ("SQ", "F", "N3")),
            ]
        ]
    annual, checks, original_checks, raw_index = {}, [], [], []
    checkpoint = args.prior_checkpoint_data
    if checkpoint:
        prior_status = pd.read_csv(checkpoint / "Checks.csv").set_index("case")
        prior_audit = pd.read_csv(checkpoint / "Reused_Originals.csv")
        original_checks = list(prior_audit.itertuples(index=False, name=None))
    for runtime, case, policy, end, reused in all_cases:
        if reused and checkpoint:
            previous = pd.read_csv(checkpoint / f"Annual_{policy}.csv")
            annual[case] = previous.loc[previous.case.eq(case)].set_index("year")
            checks.append({"case": case, **prior_status.loc[case].to_dict()})
            continue
        run = rows_for(runtime, case)
        if not all((run / (file + ".csv")).is_file() for file in FILES):
            checks.append({"case": case, "expected_end": end, "status": "NO_COMPLETE_TABLES"})
            continue
        if reused:
            for table in FILES:
                path = run / (table + ".csv")
                rel = path.relative_to(runtime).as_posix()
                expected = index.loc[(runtime.name, rel)]
                size, sha = digest(path)
                if (size, sha) != (expected.bytes, expected.sha256):
                    raise ValueError(f"Original index mismatch: {path}")
                original_checks.append((runtime.name, rel, size, sha))
        data, kernel, volume, credit = prior.load(run)
        if list(data.index) != list(range(2027, int(data.index.max()) + 1)):
            raise ValueError(f"Accepted years missing or duplicated: {case}")

        external = prior.read(run, "External_Finance_Annual")
        for column in ("current_export_cash", "export_new_unpaid", "export_old_recovery",
                       "opening_export_claim", "closing_export_claim"):
            data[column] = external[column]
        profit = prior.read(run, "enterprise_profit")
        profit = profit.loc[profit.sector.eq("NFC")]
        for column in ("entrepreneurial_profit", "property_cash_received", "property_cash_paid",
                       "tax_current_paid", "deposits_open", "deposits_close"):
            data[column] = profit[column]
        for column in ("private_wage", "private_employer", "comp_total", "os_nfc", "capital_open",
                       "depreciation_real", "EX_order_nominal", "F_IF", "D_nfc_cash_gap",
                       "D_nfc_operating_cash_raw", "NFC_CFC_cash"):
            data[column] = kernel[column]
        data["import_share"] = volume.import_share
        if "GROW_relative_price" in kernel:
            data["domestic_over_reference_price"] = kernel.GROW_relative_price
        data["exports_nominal"] = kernel.X
        data["imports_nominal"] = kernel.M
        data["imports_model_volume"] = kernel.M / kernel.defl
        data["underwriting_operating_cash"] = credit.signed_operating_cash
        data["screening_reason"] = credit.bank_nfc_screen_reason
        data["screening_debt"] = credit.debt_nfc_at_screen
        data["screening_limit"] = credit.debt_nfc_limit
        data["scheduled_principal"] = credit.scheduled_nfc
        data["loan_arrears"] = credit.arrears_nfc_close
        data["loan_balance_close"] = credit.loans_nfc_close
        data["other_accrual_cash_bridge"] = kernel.F_IF - kernel.os_nfc
        data["screening_cash_bridge_residual"] = (
            credit.signed_operating_cash - kernel.F_IF - kernel.D_nfc_cash_gap
        )
        if policy == "N3":
            ledger = prior.read(run, "ledger")
            channel_items = {
                "domestic_sales": ("payee", {
                    "capex_purchase", "consumption", "consumption_incl_vat",
                    "patient_charge_within_consumption", "gov_supplies_via_producer_aggregate",
                    "ss_inkind_market_purchases", "ss_inkind_nonmarket_provision_via_producer_aggregate",
                }),
                "payroll": ("payer", {"wage", "employer_contribution"}),
                "imported_export_inputs": ("payer", {"import_content_of_exports"}),
                "production_and_import_taxes": ("payer", {
                    "consumption_tax", "import_consumption_tax", "other_production_tax",
                }),
            }
            for channel, (side, items) in channel_items.items():
                lines = ledger.loc[ledger[side].eq("NFC") & ledger.item.isin(items)]
                book = lines.groupby("year")[["accrued", "paid"]].sum()
                for measure in ("accrued", "paid"):
                    data[f"ledger_{channel}_{measure}"] = book[measure].reindex(data.index, fill_value=0.0)
        data["case"], data["policy"] = case, policy
        annual[case] = data
        findings = prior.check(run, kernel, volume, credit)
        checks.append({"case": case, "expected_end": end, "accepted_end": int(data.index.max()),
                       "status": "END_REACHED" if data.index.max() == end else "STOPPED",
                       **findings})
        if not reused:
            for path in sorted(run.glob("*.csv")):
                size, sha = digest(path)
                raw_index.append((runtime.name, case, path.relative_to(runtime).as_posix(), size, sha))

    combined = pd.concat(annual.values()).reset_index()
    annual_columns = [
        "case", "policy", "year", "nominal_gdp", "real_gdp", "price_level", "household_income",
        "market_consumption", "household_saving", "exports_real", "imports_model_volume",
        "import_share", "operating_surplus", "firm_investment", "replacement_real",
        "expansion_real", "total_formation", "depreciation_real", "capital_open", "capital_close",
        "capacity", "utilization_pct", "desired_real", "realised_real", "desired_over_capacity",
        "government_orders", "gov_unexecuted", "government_unpaid", "export_claim",
        "credit_demand", "credit_approval", "credit_execution", "screening_reason",
        "nfc_operating_cash", "private_wage", "private_employer",
    ]
    for policy, rows in combined.groupby("policy"):
        rows[annual_columns].to_csv(out / f"Annual_{policy}.csv", index=False, float_format="%.12g")
    n3_columns = [
        "case", "year", "real_gdp", "price_level", "EX_order_nominal", "exports_nominal",
        "imports_nominal", "current_export_cash", "export_old_recovery", "export_new_unpaid",
        "private_wage", "private_employer", "NFC_CFC_cash", "os_nfc", "entrepreneurial_profit",
        "tax_current_paid", "property_cash_paid", "deposits_open", "deposits_close",
        "F_IF", "other_accrual_cash_bridge", "D_nfc_cash_gap", "underwriting_operating_cash",
        "screening_cash_bridge_residual", "screening_reason", "screening_debt", "screening_limit",
        "credit_demand", "credit_approval", "credit_execution", "scheduled_principal",
        "principal_paid", "firm_investment", "capital_open", "capital_close", "capacity",
        "ledger_domestic_sales_accrued", "ledger_domestic_sales_paid",
        "ledger_payroll_accrued", "ledger_payroll_paid",
        "ledger_imported_export_inputs_accrued", "ledger_imported_export_inputs_paid",
        "ledger_production_and_import_taxes_accrued", "ledger_production_and_import_taxes_paid",
    ]
    n3 = combined.loc[combined.policy.eq("N3"), n3_columns].copy()
    if checkpoint:
        previous = pd.read_csv(checkpoint / "N3_Credit_Transmission.csv")
        controls = ["NEW50_N3", "INV_ONLY_N3"]
        n3 = pd.concat([previous.loc[previous.case.isin(controls), n3_columns],
                        n3.loc[~n3.case.isin(controls)]], ignore_index=True)
    changes = ("underwriting_operating_cash", "os_nfc", "other_accrual_cash_bridge",
               "D_nfc_cash_gap", "screening_cash_bridge_residual")
    for field in changes:
        n3["change_" + field] = n3.groupby("case")[field].diff()
    n3.to_csv(out / "N3_Credit_Transmission.csv", index=False, float_format="%.12g")
    pd.DataFrame(checks).to_csv(out / "Checks.csv", index=False)
    pd.DataFrame(original_checks, columns=["runtime", "path", "bytes", "sha256"]).to_csv(
        out / "Reused_Originals.csv", index=False
    )
    pd.DataFrame(raw_index, columns=["runtime", "case", "path", "bytes", "sha256"]).to_csv(
        out / "Raw_Index.csv", index=False
    )

    factors = ["NEW50_N3", "PRICE_ONLY_N3", "EXPORT_ONLY_N3", "INV_ONLY_N3"]
    if not checkpoint and set(factors) <= annual.keys():
        key_years = [2057, 2058, 2059, 2060, 2075]
        n3.loc[n3.case.isin(factors) & n3.year.isin(key_years)].to_csv(
            out / "N3_Key_Years.csv", index=False, float_format="%.12g"
        )
        fields = [
            "real_gdp", "price_level", "exports_real", "exports_nominal", "current_export_cash",
            "export_old_recovery", "export_new_unpaid", "private_wage", "private_employer",
            "os_nfc", "entrepreneurial_profit", "F_IF", "D_nfc_cash_gap", "nfc_operating_cash",
            "credit_demand", "credit_approval", "credit_execution", "principal_paid",
            "firm_investment", "capital_close", "capacity",
        ]
        control, price, export, both = (annual[case][fields] for case in factors)
        effect = {
            "price_at_base_export": price - control,
            "export_at_base_price": export - control,
            "interaction": both - price - export + control,
            "combined": both - control,
        }
        pd.concat(effect, names=["effect", "year"]).reset_index().to_csv(
            out / "N3_Factorial.csv", index=False, float_format="%.12g"
        )

    period = []
    for runtime, family in [(args.runtime, "PRICE_TRADE"), (args.import_runtime, "INTEGRATED")]:
        if runtime is None:
            continue
        for policy in ("SQ", "F", "N3"):
            short, long = f"{family}30_{policy}", f"{family}_{policy}"
            if not {short, long} <= annual.keys():
                continue
            for table in FILES[:6]:
                a = prior.read(rows_for(runtime, short), table)
                b = prior.read(rows_for(runtime, long), table)
                status = "MATCH"
                try:
                    pd.testing.assert_frame_equal(a, b.loc[a.index], check_dtype=False, check_exact=True)
                except (AssertionError, KeyError):
                    status = "DIFFER"
                numeric_cells = int(a.select_dtypes("number").notna().sum().sum())
                period.append((family, policy, table, len(a), len(a.columns), numeric_cells, status))
    pd.DataFrame(period, columns=["family", "policy", "table", "rows", "columns", "numeric_cells", "status"]).to_csv(
        out / "Period_Checks.csv", index=False
    )

    retries = []
    for case in ("PRICE_TRADE", "INTEGRATED"):
        original, retry = f"{case}_N3", f"{case}_RETRY_N3"
        if not {original, retry} <= annual.keys():
            continue
        for field in ("real_gdp", "price_level", "credit_execution", "nfc_operating_cash",
                      "firm_investment", "capital_close"):
            a, b = annual[original][field].align(annual[retry][field], join="inner")
            retries.append((case, field, len(a), (a - b).abs().max()))
    if retries:
        pd.DataFrame(retries, columns=["family", "field", "rows", "max_abs_difference"]).to_csv(
            out / "Solver_Retry_Checks.csv", index=False
        )

    if not checkpoint and "IMPORT_OFF_SQ" in annual:
        control = rows_for(args.prior_runtime_root / "finalrun", "NEW50_SQ")
        off = rows_for(args.import_runtime, "IMPORT_OFF_SQ")
        results = []
        for table in FILES[:6]:
            a, b = prior.read(off, table), prior.read(control, table)
            status = "MATCH"
            try:
                pd.testing.assert_frame_equal(a, b.loc[a.index], check_dtype=False, check_exact=True)
            except (AssertionError, KeyError):
                status = "DIFFER"
            numeric_cells = int(a.select_dtypes("number").notna().sum().sum())
            results.append((table, len(a), len(a.columns), numeric_cells, status))
        pd.DataFrame(results, columns=["table", "rows", "columns", "numeric_cells", "status"]).to_csv(
            out / "Import_Off_Checks.csv", index=False
        )

    comparison_columns = [
        "real_gdp", "nominal_gdp", "price_level", "market_consumption", "exports_real",
        "imports_model_volume", "import_share", "firm_investment", "credit_demand",
        "credit_approval", "credit_execution", "capital_close", "capacity",
        "utilization_pct", "desired_over_capacity", "nfc_operating_cash",
    ]
    deltas = []
    comparisons = []
    for policy in ("SQ", "F", "N3"):
        comparisons += [
            (f"PRICE_TRADE_{policy}", f"NEW50_{policy}"),
            (f"INTEGRATED_{policy}", f"NEW50_{policy}"),
            (f"INTEGRATED_{policy}", f"PRICE_TRADE_{policy}"),
        ]
    comparisons.append(("TRADE_ONLY_N3", "NEW50_N3"))
    for case, control in comparisons:
        if case in annual and control in annual:
            treated, baseline = annual[case][comparison_columns].align(
                annual[control][comparison_columns], join="inner"
            )
            deltas.append((treated - baseline).assign(
                case=case, control=control, policy=annual[case].policy.iloc[0]
            ))
    if deltas:
        pd.concat(deltas).reset_index().to_csv(out / "Annual_Differences.csv", index=False, float_format="%.12g")

    fields = ["case", "policy", "year", "real_gdp", "price_level", "exports_real",
              "credit_demand", "credit_approval", "credit_execution", "firm_investment", "capacity"]
    points = combined.loc[combined.year.isin([2055, 2056, 2058, 2059, 2075]), fields]
    body = points.to_html(index=False, float_format=lambda value: f"{value:,.3f}", border=0)
    chart_fields = ["real_gdp", "price_level", "credit_execution", "firm_investment", "capacity"]
    chart = combined[["policy", "case", "year", *chart_fields]].to_json(orient="records")
    template = Path(__file__).with_name("Comparison.template.html").read_text(encoding="utf-8")
    (args.delivery / "Comparison.html").write_text(
        template.replace("__DATA__", chart).replace("__TABLE__", body), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
