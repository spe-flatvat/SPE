"""Collect converged 30-year native paths and compare with fixed Work."""
import csv
import hashlib
import sys
from pathlib import Path

import pandas as pd

runs, fixed, cases_file, output = map(Path, sys.argv[1:])
output.mkdir(parents=True, exist_ok=True)
baseline = pd.read_csv(fixed / "Annual.csv", float_precision="round_trip")
base_funds = pd.read_csv(fixed / "Corporate_Funding_Ledger.csv", float_precision="round_trip")
balance_names = ("DEP", "LOAN", "BOND", "FUND")
metrics = ["real_gdp", "gdp_nominal", "I_firm", "capital_close", "HH_disposable",
           "cash_delivery_household_consumption", "nominal_tax", "gg_pb", "gg_debt"]
credit = ["demand_nfc", "approved_nfc", "executed_nfc", "principal_nfc", "arrears_nfc_close"]
controls = {"WC_OFF": "WC_BRIDGE", "WC_REPEAT": "WC_ROW_BOTH",
            "WC_EXPECT": "WC_ROW_BOTH"}
paths, controls_seen, diffs, gaps, invoices, iterations, tests, byte_tests, status = ([] for _ in range(9))


def read(root, name):
    return pd.read_csv(root / (name+".csv"), float_precision="round_trip", low_memory=False)


def check(case, name, values, tol=1e-8):
    v = pd.Series(values).dropna().abs()
    tests.append((case, name, len(v), v.max(), tol, bool(len(v) and v.le(tol).all())))


def hashes(path):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in path.glob("*.csv")}


def compare_bytes(case, reference, exclude=()):
    a, b = hashes(runs/case), hashes(runs/reference)
    for name in sorted((set(a) | set(b))-set(exclude)):
        byte_tests.append((case, reference, name, a.get(name), b.get(name), a.get(name)==b.get(name)))


with cases_file.open(newline="") as handle:
    for spec in csv.DictReader(handle):
        case, mode = spec["case"], spec["mode"]
        p = runs/case
        if not (p/"Kernel_ON_Annual.csv").is_file():
            status.append((case, mode, 0, "NO_ACCEPTED_ANNUAL"))
            continue
        a = read(p, "Kernel_ON_Annual").set_index("year")
        if list(a.index) != list(range(2026,2056)):
            status.append((case, mode, len(a), "INCOMPLETE_OR_NONCONVERGED"))
            continue
        status.append((case, mode, len(a), "COMPLETE"))
        if case in controls:
            controls_seen.append(case)
        reference = "CP_" + case.removeprefix("WC_")
        if case in controls or case == "WC_BRIDGE":
            reference = "CP_ROW_BOTH"
        elif case == "WC_KIND_BRIDGE":
            reference = "CP_KIND"
        check(case, "fixed 2026 GDP anchor", a.loc[2026,["real_gdp","gdp_nominal"]]-[580.,600.],0.)
        annual = a[metrics].copy()
        f = read(p, "Corporate_Funding_Plan").set_index("year")
        c = read(p, "Credit_Annual").set_index("year")
        t = read(p, "Intraperiod_Accepted").set_index("year")
        request = f.opening_application.fillna(f.credit_request) if "opening_application" in f else f.credit_request
        check(case, "credit demand equals application", c.demand_nfc-request)
        check(case, "approval bounded by request", (c.approved_nfc-request).clip(lower=0))
        check(case, "executed credit bounded by approval", (c.executed_nfc-c.approved_nfc).clip(lower=0))
        check(case, "actual funds exclusive", f.investment_self_funds-
              (f.opening_discretionary+f.operating_cash-f.contract_commitments).clip(lower=0))
        credit_applied = pd.concat([c.approved_nfc, f.credit_request, request], axis=1).min(axis=1)
        check(case, "budget recomposition", f.investment_budget - f.investment_self_funds
              - f.legacy_room - credit_applied)
        check(case, "opening deposit continuity", f.opening.iloc[1:] - f.deposit_close.shift().iloc[1:])
        check(case, "prior cash expectation only", f.expected_operating_cash_lagged.iloc[1:] -
              f.operating_cash.shift().iloc[1:])
        check(case, "contract payment R2 funds bound", (t.principal_paid_nfc-t.repayment_funds_nfc).clip(lower=0))
        check(case, "credit principal due bound", (t.principal_paid_nfc-t.contract_total_due_nfc).clip(lower=0))
        j = read(p, "accounting_journal").query("sector=='NFC'").set_index("year").loc[t.index]
        check(case, "deposit cash journal", t.closing_nfc_deposit-t.opening_nfc_deposit-
              j.cash_net-j.repayment_net-j.financing_net)
        s = read(p, "Balance_Sheets")
        bs = s[s.instrument.isin(balance_names)].groupby(["year","instrument"])[["close_asset","close_liability"]].sum()
        check(case, "balance sheet counterparty", bs.close_asset-bs.close_liability)
        row = read(p, "Cash_Annual").set_index("year")
        check(case, "no BOP auto finance", row.bop_ca_financed, 0.)
        scopes = read(p, "Native_Government_Scopes")
        annual["uncovered_need"] = scopes.groupby("year").funding_uncovered.sum()
        period = t[["opening_nfc_deposit", "closing_nfc_deposit", "row_current_export_invoice",
                    "row_current_export_cash", "row_old_export_cash_received_by_nfc",
                    "row_closing_model_deposit", "closing_overdue_nfc"]]
        rt = s[s.sector.eq("ROW")].pivot(index="year",columns="instrument", values=["close_asset","close_liability"])
        rt.columns = ["ROW_"+k+"_"+side for side,k in rt.columns]
        annual = annual.join(c[credit]).join(period).join(rt).join(row[["bop_ca_financed"]])
        firm = read(p, "enterprise_profit").query("sector=='NFC'").set_index("year")
        annual["accrual_entrepreneurial_profit"] = firm.entrepreneurial_profit
        annual["accrual_profit_after_current_tax"] = firm.entrepreneurial_profit-firm.tax_accrued
        annual["fixed_capital_consumption"] = firm.cfc
        annual["corporate_tax_accrued_nfc"] = firm.tax_accrued
        annual["corporate_tax_cash_current_nfc"] = firm.tax_current_paid
        annual["corporate_tax_cash_old_nfc"] = firm.tax_old_paid
        annual["total_contract_due"] = t.contract_total_due_nfc
        annual["contract_unpaid"] = (t.contract_total_due_nfc-t.principal_paid_nfc).clip(lower=0)
        annual["opening_contract_shortfall"] = f.get("opening_contract_shortfall")
        annual["unfunded_prior_uses"] = f.unfunded_prior_uses
        annual["maintenance_demand"] = f.maintenance_demand
        annual["expansion_demand"] = f.expansion_demand
        annual["bank_liquidity_capacity"] = f.bank_liquidity_capacity
        annual["bank_borrower_capacity"] = f.bank_borrower_capacity
        annual = annual.join(pd.DataFrame({"opening_application_effective":request,
                              "opening_application_override": f.get("opening_application"),
                              "opening_planned_investment":f.get("opening_planned_investment"),
                              "investment_budget":f.investment_budget,
                              "operating_floor":f.operating_floor,
                              "opening_discretionary":f.opening_discretionary,
                              "investment_self_funds":f.investment_self_funds,
                              "expected_operating_cash":f.expected_operating_cash_lagged,
                              "observed_operating_cash":f.operating_cash,
                              "contract_commitments":f.contract_commitments,
                              "row_coupon":f.row_coupon, "row_redemption":f.row_redemption,
                              "row_receipt_end":f.row_receipt_end}))
        annual["operating_cash_forecast_error"] = annual.observed_operating_cash-annual.expected_operating_cash
        if mode in ("BOTH","BRIDGE"):
            b = read(p,"WorkingCap_Bridge").set_index("year")
            check(case,"solver to accepted operating-cash residual", b.solver_cash_gap-b.accepted_cash_gap)
            b["row_nfc_coupon_outside_ledger"] = 0.
            if (p/"ROW_Funding.csv").is_file():
                row_ledger = read(p,"ROW_Funding").set_index("year")
                b["row_nfc_coupon_outside_ledger"] = row_ledger.nfc_coupon.reindex(b.index,fill_value=0.)
            b["unidentified_after_known_coupon"] = b.residual_outside_raw_bridge - b.row_nfc_coupon_outside_ledger
            annual = annual.join(b[["internal_funds","accepted_cash_gap","realised_operating_cash",
                                    "residual_outside_raw_bridge","unidentified_after_known_coupon"]])
            annual["forecast_error"] = annual.realised_operating_cash-annual.expected_operating_cash
            b["accrual_profit_after_current_tax"] = annual.accrual_profit_after_current_tax
            b["fixed_capital_consumption"] = firm.cfc
            b["if_minus_profit_after_tax"] = b.internal_funds-b.accrual_profit_after_current_tax
            gaps.append(b.assign(case=case).reset_index())
            x = read(p,"WorkingCap_Transactions")
            group = x.groupby("year")[["current_gap","old_gap"]].sum().sum(axis=1)
            check(case,"full transaction bridge summation",group-b.gap_by_original_accrual)
            invoices.append(x[x.year.isin([2041,2043,2044])].assign(case=case))
        g = read(p,"Debt_Solver_2041")
        assert sum(g.committed.eq(True)) == 1
        check(case, "2041 committed residual", g.loc[g.committed.eq(True),"residual"])
        iterations.append(g.assign(case=case, seed=spec["seed"]))
        ref = baseline[baseline.case.eq(reference)].set_index("year")
        assert len(ref)==30,reference
        delta = (annual[metrics+credit]-ref[metrics+credit]).assign(case=case,reference=reference)
        if mode == "BRIDGE":
            check(case,"bridge-only fixed Work economics exact",delta[metrics].stack(),0.)
        diffs.append(delta.reset_index())
        paths.append(annual.assign(case=case,reference=reference).reset_index())

for case in controls_seen:
    reference=controls[case]
    if (runs/reference/"Kernel_ON_Annual.csv").is_file():
        exclusions = ("WorkingCap_Bridge.csv","WorkingCap_Transactions.csv") if case != "WC_REPEAT" else ()
        compare_bytes(case,reference,exclusions)
if (runs/"WC_OFF"/"Kernel_ON_Annual.csv").is_file():
    off = read(runs/"WC_OFF", "Kernel_ON_Annual").set_index("year")
    old = baseline[baseline.case.eq("CP_ROW_BOTH")].set_index("year")
    check("WC_OFF", "fixed Work published economics exact", (off[metrics]-old[metrics]).stack(),0.)
    new = read(runs/"WC_OFF","Corporate_Funding_Plan")
    prior = base_funds[base_funds.case.eq("CP_ROW_BOTH")]
    fields = new.select_dtypes("number").columns.intersection(prior.columns)
    check("WC_OFF", "fixed Work funding ledger exact", (
        new.set_index("year")[fields.drop("year")]-prior.set_index("year")[fields.drop("year")]).stack(),0.)
for name, frames in (("Annual",paths),("Differences",diffs),("Operating_Bridge",gaps),
                     ("Transaction_Focus",invoices),("Iterations_2041",iterations)):
    if frames:
        pd.concat(frames,ignore_index=True).to_csv(output/(name+".csv"),index=False)
pd.DataFrame(status,columns=["case","mode","rows","status"]).to_csv(output/"Execution.csv",index=False)
checks = pd.DataFrame(tests, columns=["case","check","observations","max_error","tolerance","pass"])
checks.to_csv(output/"Checks.csv",index=False)
pd.DataFrame(byte_tests, columns=["case","reference","file","actual_sha256","reference_sha256","match"]).to_csv(
    output/"Byte_Identity.csv",index=False)
print(checks.groupby("case")["pass"].agg(["count","sum"]))
print(checks[~checks["pass"]].to_string(index=False))
print("byte checks",len(byte_tests),sum(x[-1] for x in byte_tests))
