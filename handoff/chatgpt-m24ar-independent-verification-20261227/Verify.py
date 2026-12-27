"""Independently reconcile reproduced M24ar case CSVs and fixed references."""
import ast
import csv
import hashlib
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

fixed, runs, out = map(Path, sys.argv[1:4])
out.mkdir(exist_ok=True, parents=True)
years = list(range(2027, 2056))
reference = pd.read_csv(fixed / "Data/Annual_Comparison.csv").set_index(["run", "year"])
expected = defaultdict(dict)
for row in csv.DictReader((fixed / "Results/Raw_Run_Hashes.csv").open()):
    expected[row["tag"]][row["file"]] = (int(row["bytes"]), row["sha256"])

for case in sorted(runs.glob("X_*")):
    tag = case.name[2:]
    if len(sys.argv) > 4 and tag not in sys.argv[4:]:
        continue
    result = {"case": tag, "checks": {}, "hashes": [], "metrics": {}, "iterations": []}
    prior_ap = fixed.parent / "claude-m24ap-social-insurance-comparison-20261227/Results/Raw_Run_Hashes.csv"
    if "_P_" not in tag and "_M_" in tag and prior_ap.exists():
        with prior_ap.open() as handle:
            expected_off = {row["file"]: (int(row["bytes"]), row["sha256"])
                            for row in csv.DictReader(handle) if row["tag"] == tag}
    else:
        expected_off = {}
    checks = result["checks"]

    def read(name):
        return pd.read_csv(case / (name + ".csv"), low_memory=False)

    def yearly(name):
        return read(name).set_index("year").loc[years]

    def check(name, values, limit):
        series = pd.Series(values, dtype=float)
        missing = int((~series.map(math.isfinite)).sum())
        maximum = float(series.abs().max()) if len(series) > missing else None
        checks[name] = dict(maximum=maximum, limit=limit, missing=missing,
                            checked=len(series), status="PASS" if len(series) and not missing
                            and maximum <= limit else "FAIL")

    def upper(name, values, limit):
        check(name, pd.Series(values).clip(lower=0), limit)

    try:
        actual = {p.name: (p.stat().st_size, hashlib.file_digest(p.open("rb"), "sha256").hexdigest())
                  for p in case.glob("*.csv")}
        for name in sorted(actual.keys() | expected[tag].keys()):
            a, e = actual.get(name), expected[tag].get(name)
            status = ("MATCH" if a == e else "DIFFERENT") if a and e else (
                "NO_REFERENCE" if a else "MISSING")
            result["hashes"].append(dict(file=name, actual=a, expected=e, status=status))
        if expected_off:
            result["M24ap_OFF_hashes"] = []
            for filename, old in sorted(expected_off.items()):
                new = actual.get(filename)
                status = "EXACT" if old == new else "MISSING" if new is None else "DIFFERENT"
                if status == "DIFFERENT" and filename == "Policy_Tax.csv":
                    import io

                    with (case / filename).open(newline="") as handle:
                        rows = list(csv.reader(handle))
                    extra = {"care_inkind_base", "care_output_vat", "care_input_credit"}
                    drop = {n for n, name in enumerate(rows[0]) if name in extra}
                    if drop and all(float(row[n] or 0) == 0 for row in rows[1:] for n in drop):
                        buf = io.StringIO()
                        csv.writer(buf, lineterminator="\n").writerows(
                            [value for n, value in enumerate(row) if n not in drop] for row in rows)
                        normalized = buf.getvalue().encode()
                        if old == (len(normalized), hashlib.sha256(normalized).hexdigest()):
                            status = "MATCH_WITH_ZERO_COLUMNS_REMOVED"
                result["M24ap_OFF_hashes"].append(
                    dict(file=filename, actual=new, expected=old, status=status))
        k = read("Kernel_ON_Annual").set_index("year")
        result["last_year"] = int(k.index.max())
        if not set(years).issubset(k.index):
            raise ValueError("Missing fiscal years")
        k = k.loc[years]
        v, credit, cash = (yearly(name) for name in
                          ("Volume_Measure_Annual", "Credit_Annual", "Cash_Annual"))
        gov = read("Native_Government_Cash")
        check("GDP nominal vs expenditure GDP",
              k.gdp_nominal - k.get("cash_delivery_gdp_expenditure", k.gdp_expenditure_side)
              .fillna(k.gdp_expenditure_side), 1e-8)
        check("GDP volume times deflator vs nominal",
              v.real_gdp_current * v.gdp_deflator_current - v.gdp_nominal, 1e-8)
        check("Consumption volume times price vs nominal",
              v.market_volume_constant_price * v.market_price_index - v.market_consumption_nominal, 1e-8)
        check("Government pool and SS cash movement", gov.deposits_close - gov.account_open
              - gov.current_receipts + gov.current_disbursements - gov.old_cash_net - gov.financing_net, 1e-8)
        debt = read("Debt_Roll_Annual")
        positions = read("Balance_Sheets")
        entries = read("ledger")
        fiscal = read("Fiscal_Source_Components").groupby("year").sum(numeric_only=True).loc[years]
        receipts = defaultdict(list)
        for row in entries.itertuples():
            if row.year in years and not row.item.startswith(
                    ("capex_purchase", "consumption_incl_vat", "patient_charge_within_consumption")):
                if row.payee == "HH":
                    receipts[row.year].append(row.paid)
                if row.payer == "HH":
                    receipts[row.year].append(-row.paid)
        coupon = read("ROW_Funding").groupby("year").hh_coupon.sum()
        hh = pd.Series({y: math.fsum(receipts[y]) + coupon.get(y, 0) for y in years})
        check("HH settled nonpurchase cash vs consumption input", hh - k.HH_native_cash_current, 1e-6)
        upper("NFC principal beyond credit repayment funds",
              credit.principal_nfc - credit.repayment_funds_nfc, 1e-8)
        upper("NFC principal beyond opening arrears and scheduled principal",
              credit.principal_nfc - credit.opening_due_nfc - credit.scheduled_nfc, 1e-8)
        if (case / "principal_sequence.csv").exists():
            seq = yearly("principal_sequence")
            upper("NFC principal exceeds settled funding",
                  seq.principal_paid - seq.deposit_after_settlement.clip(lower=0), 1e-6)
            upper("NFC principal final cash deficit", -seq.closing_deposit, 1e-6)
            check("NFC principal cash subtraction", seq.deposit_after_settlement - seq.principal_paid
                  - seq.closing_deposit, 1e-8)
        if (case / "F_Defer_Ledger.csv").exists() and tag.endswith("_F"):
            rebate = read("F_Rebate_Annual").set_index("year").loc[2027:2055]
            result["F_budget"] = dict(planned=float(rebate.planned_rebate.sum() + rebate.planned_repayment.sum()),
                executed=float(rebate.rebate_booked.sum() + rebate.repayment_paid.sum()),
                unexecuted_2055=float(rebate.deferred_balance.iloc[-1]),
                rebate_arrears_max=float(rebate.rebate_arrears_close.abs().max()))
            check("F rebate arrears", rebate.rebate_arrears_close, 1e-8)
        for sector in ("nfc", "hh"):
            opening = credit["loans_open_" + sector]
            closing = credit[f"loans_{sector}_close"]
            check("Opening loan continuity " + sector, opening.iloc[1:].to_numpy()
                  - closing.iloc[:-1].to_numpy(), 1e-6)
            cashflow = (credit["executed_" + sector] - credit["principal_" + sector]
                        + credit["legacy_loan_net_" + sector])
            check("Credit stock minus signed flows " + sector, closing - opening - cashflow, 1e-6)
        for sector in ("HH", "NFC"):
            loans = positions[positions.sector.eq(sector) & positions.instrument.eq("LOAN")]
            liabilities = loans.set_index("year").close_liability.reindex(years)
            check("Credit loan vs balance sheet " + sector,
                  credit[f"loans_{sector.lower()}_close"] - liabilities, 1e-8)
        if (case / "Common_Base_Annual.csv").is_file():
            base = read("Common_Base_Annual")
            copay = base[base.cls.eq("MEDCOPAY") & base.year.isin(years)]
            if len(copay) and tag.split("_")[3] in {"SQ", "N3"} and "_M_" not in tag:
                for field in ("output_tax", "input_credit", "net_payable"):
                    check("Medical copay VAT " + field, copay[field], 1e-12)
        if (case / "SS_Burden_Annual.csv").is_file():
            share = read("SS_Burden_Annual")
            result["observed_patient_shares"] = sorted(share.patient_share.dropna().unique().tolist())
        total = debt[debt.holder == "TOTAL"].set_index("year").loc[years]
        holders = debt[debt.holder != "TOTAL"].groupby("year").close.sum()
        check("Reported bond holder total vs holder sum", total.close - holders.reindex(years), 1e-6)
        ss_bonds = positions[(positions.sector == "SS") & (positions.instrument == "BOND")]
        ss_bonds = ss_bonds.set_index("year").close_liability.reindex(years)
        check("Consolidated public debt vs GOV and SS bond liabilities",
              k.gg_debt - total.gov_liability_close - ss_bonds, 1e-6)
        check("Bond holder roll from signed transactions", debt.close - debt.open
              + debt.maturity_redemption - debt.refunding_issue - debt.new_financing_issue
              - debt.secondary_trade + debt.extra_redemption, 1e-6)
        journal = read("accounting_journal")
        unpaid = read("unpaid_lines")
        repayments = read("repayments")
        for sector, group in journal.groupby("sector"):
            deposit = "dep_" + sector
            if deposit in cash:
                flows = group.set_index("year")[["cash_net", "repayment_net", "financing_net"]].sum(axis=1)
                check("Deposit roll " + sector, (cash[deposit].diff() - flows).loc[2028:2055], 1e-6)
        for col in cash.columns:
            if not col.startswith("pay_") or col == "pay_ROW":
                continue
            sector = col[4:]
            due = unpaid[unpaid.payer.eq(sector)].groupby("year").unpaid.sum().reindex(years, fill_value=0)
            recovered = repayments[repayments.payer.eq(sector)].groupby("year").paid.sum().reindex(years, fill_value=0)
            check("Unpaid stock roll " + sector, (cash[col].fillna(0).diff() - due + recovered).iloc[1:], 1e-6)
        public_ss = read("Public_SS_Annual").dropna(subset=["deposit_open"])
        check("Social fund cash", public_ss.deposit_close - public_ss.deposit_open
              - public_ss.financing_existing - public_ss.cash_received + public_ss.cash_paid, 1e-8)
        check("Social fund unpaid", public_ss.unpaid_close - public_ss.unpaid_open
              - public_ss.new_unpaid + public_ss.old_repaid, 1e-8)
        balance = positions.groupby(["year", "instrument"])[["close_asset", "close_liability"]].sum()
        opening_balance = positions.groupby(["year", "instrument"])[["open_asset", "open_liability"]].sum()
        for instrument, block in balance.groupby(level="instrument"):
            signed = block.close_asset - block.close_liability
            starting = opening_balance.loc[block.index]
            drift = signed.to_numpy() - (starting.open_asset - starting.open_liability).to_numpy()
            result.setdefault("balance_sheet_net_by_instrument", {})[instrument] = {
                "closing_net_max": float(signed.abs().max()), "opening_to_closing_net_change_max": float(abs(drift).max())
            }
        for instrument in ("LOAN", "BOND"):
            instrument_rows = positions[positions.instrument.eq(instrument)]
            if len(instrument_rows):
                grouped = instrument_rows.groupby("year")[["close_asset", "close_liability"]].sum()
                check(f"{instrument} system asset/liability gap drift",
                      (grouped.close_asset - grouped.close_liability).diff().dropna(), 1e-6)
        ltc = entries[(entries.payer.eq("SS_LTC") | entries.payee.eq("SS_LTC"))
                      & entries.year.isin([2026, 2027])]
        result["ltc_cash_2026_27"] = {
            str(year): {"paid_receipts": float(group[group.payee.eq("SS_LTC")].paid.sum()),
                        "paid_outlays": float(group[group.payer.eq("SS_LTC")].paid.sum())}
            for year, group in ltc.groupby("year")}
        gov_market = yearly("Government_Market")
        check("Government bond funding need", gov_market.net_need - gov_market.settled - gov_market.unraised, 1e-8)
        upper("Government bond bid above approved cash", gov_market.hh_actual - gov_market.hh_approved, 1e-8)
        guard_by_year = defaultdict(set)
        rejected_wedge = 0
        for execution in case.glob("job/staged/*/Execution.log"):
            execution_text = execution.read_text(errors="replace")
            for year, index in re.findall(r"SOLVER_GUARD year (\d+) iteration (\d+):", execution_text):
                guard_by_year[int(year)].add(int(index))
            rejected_wedge += len(re.findall(r"REJECTED (?:W=|joint start)", execution_text))
        result["wedge_rejection_log_lines"] = rejected_wedge
        i = read("Iterations")
        phase = i.phase.notna() if "phase" in i else pd.Series(False, index=i.index)
        if phase.any():
            check("Wedge global row numbering", i.loc[phase, "iteration"] - (i.index[phase] + 1), 0)
        for year, group in i.groupby("year"):
            phases = phase.loc[group.index]
            ids = group.loc[~phases, "iteration"]
            ordinary = int(ids.max()) if len(ids) else 0
            result["iterations"].append(dict(year=int(year), C13=int(group.iteration.max()),
                                             C13Y=ordinary + int(phases.sum()),
                                             plain_logged=len(ids), plain_index_max=ordinary,
                                             plain_sequence_gaps=ordinary - len(ids),
                                             logged_guard_rejections=len(guard_by_year[int(year)]),
                                             guard_index_mismatch=len(set(range(1, ordinary + 1))
                                                                      .symmetric_difference(
                                                                          set(ids) | guard_by_year[int(year)])),
                                             wedge_logged=int(phases.sum())))
        if not any(row["guard_index_mismatch"] for row in result["iterations"]):
            result["ordinary_evaluations_reconciled_with_guard_log"] = True
        else:
            result["ordinary_evaluations_reconciled_with_guard_log"] = False
        for label in ("C13", "C13Y"):
            upper(label, [row[label] for row in result["iterations"]], 1800)
        final = i[~phase].groupby("year").tail(1)
        check("Accepted annual original residual vector",
              [max(map(abs, ast.literal_eval(vector))) for vector in final.residual_vector], 1e-8)
        check("Accepted annual expenditure residual", final.expenditure_residual, 1e-8)
        check("Accepted annual price residual", final.price_identity_residual, 1e-12)
        check("Accepted annual cash delta", final.cash_fiscal_delta, 1e-8)
        if phase.any():
            endpoints = i[phase & i.phase.eq("ENDPOINT") & i.wedge.eq(0)]
            result["zero_endpoint_eligible"] = int(sum(
                max(abs(value) for value in ast.literal_eval(row.residual_vector)) <= 1e-8
                and abs(row.wedge_residual) <= 1e-8 for row in endpoints.itertuples()))
        pool = gov[gov.account == "GOV_CENTRAL_LOCAL_POOL"].set_index("year")
        ss = gov[gov.account == "SOCIAL_SECURITY"].set_index("year")
        tax = fiscal[["income_tax", "corporate_tax", "consumption_tax", "other_tax"]].sum(axis=1)
        vals = dict(real_gdp=v.real_gdp_constant_price, nominal_gdp=v.gdp_nominal,
                    consumption_volume=v.market_volume_constant_price,
                    consumption_nominal=v.market_consumption_nominal,
                    household_accrual_income=k.HH_disposable, household_consumption_cash_income=hh,
                    firm_investment_nominal=k.I_firm, tax_total=tax,
                    social_contributions=fiscal.social_contributions, government_debt=k.gg_debt,
                    government_unpaid=pool.payables_close, social_funds_unpaid=ss.payables_close,
                    credit_new_nfc=credit.executed_nfc,
                    negative_funding_cases=cash.negative_funding_cases)
        if tag in reference.index.get_level_values("run"):
            target = reference.loc[tag].reindex(years)
            for metric, values in vals.items():
                values = values.reindex(years)
                diff = (values - target[metric]).abs()
                # Fixed aggregate CSV has ten significant figures. This allowance
                # is only for published values, never for accounting identities.
                bound = target[metric].abs().clip(lower=1) * 5.1e-10
                result["metrics"][metric] = dict(max_abs=float(diff.max()),
                    max_allowed=float(bound.max()), max_difference_year=int(diff.idxmax()) if diff.notna().any() else None,
                    missing=int(diff.isna().sum()),
                    outside_rounding=int((diff > bound).sum()))
        for label, series in (("first_zero_investment", k.I_firm),
                              ("first_zero_nfc_credit", credit.executed_nfc)):
            hit = series[series.abs() <= 1e-8]
            result[label] = int(hit.index[0]) if len(hit) else None
        path = pd.DataFrame(dict(real_gdp=v.real_gdp_constant_price, firm_investment=k.I_firm,
            credit_demand=credit.demand_nfc, new_credit=credit.executed_nfc,
            principal_arrears=credit.arrears_nfc_close, bank_equity=credit.equity_close,
            credit_liquidity_cap=credit.cap_liquidity, credit_capital_cap=credit.cap_capital,
            bank_screen_reason=credit.bank_nfc_screen_reason, debt_room=credit.signed_debt_room,
            debt_stock_at_screen=credit.debt_nfc_at_screen, debt_limit=credit.debt_nfc_limit,
            operating_cash_at_screen=credit.signed_operating_cash))
        positive = credit.loc[credit.executed_nfc > 1e-8]
        result["terminal_zero_nfc_credit_start"] = (
            int(positive.index[-1]) + 1 if len(positive) and positive.index[-1] < 2055 else None)
        result["first_principal_arrears"] = next(
            (int(year) for year, amount in credit.arrears_nfc_close.items() if amount > 1e-8), None)
        zero = result["first_zero_investment"]
        if zero is not None:
            result["investment_stop_window"] = path.loc[zero - 2:zero + 2].to_dict(orient="index")
        result["largest_gdp_drop"] = dict(year=int(v.real_gdp_constant_price.pct_change().idxmin()),
                                         rate=float(v.real_gdp_constant_price.pct_change().min()))
    except (ValueError, FileNotFoundError, KeyError, AttributeError) as error:
        result["incomplete_verification"] = str(error)
    tmp = out / (tag + ".tmp")
    tmp.write_text(json.dumps(result, indent=2) + "\n")
    tmp.replace(out / (tag + ".json"))
