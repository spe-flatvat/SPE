"""Read fixed case originals and optional new executions, write annual and case audits."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

baseline, raw_root, output, government_sensitivity = map(Path, sys.argv[1:])
tolerance = 1e-6
years = pd.Index(range(2027, 2056), name="year")
rows, checks = [], []


def audit(arm, case, raw):
    def read(name):
        return pd.read_csv(raw / (name + ".csv"), low_memory=False)

    def annual(name):
        return read(name).set_index("year").loc[years]

    def check(name, residual, threshold=tolerance, absolute=True):
        error = np.atleast_1d(np.asarray(residual, dtype=float))
        if absolute:
            error = abs(error)
        valid = np.isfinite(error)
        checks.append(dict(arm=arm, case=case, test=name, rows=len(error),
                           failed=int((~valid | (error > threshold)).sum()),
                           maximum=float(error[valid].max()) if valid.any() else np.nan))

    raw_kernel = read("Kernel_ON_Annual")
    check("raw_year_set", int(sorted(raw_kernel.year.unique()) != list(range(2026, 2056))))
    k = annual("Kernel_ON_Annual")
    v = annual("Volume_Measure_Annual")
    g = annual("Government_Market")
    c = annual("Credit_Annual")
    f = annual("ROW_Funding")
    external = annual("External_Finance_Annual")
    hh = annual("HH_Asset_Annual")
    d = pd.DataFrame(index=years)
    for key, table, column in (
        ("gdp", v, "real_gdp_constant_price"), ("capacity", k, "capacity"),
        ("market_volume", v, "market_volume_constant_price"),
        ("market_nominal", v, "market_consumption_nominal"),
        ("market_price", v, "market_price_index"),
        ("household_demand", v, "desired_nominal"),
        ("household_financed", v, "financed_nominal"),
        ("household_unmet", v, "unmet_nominal"),
        ("household_unpaid_orders", v, "unpaid_household_orders"),
        ("household_cash_current", k, "HH_native_cash_current"),
        ("household_accrual_income", hh, "accrual_disposable_income"),
        ("bank_dividend_declared", c, "dividends_declared"),
        ("bank_dividend_paid", c, "dividends_paid"),
        ("household_cash_receipts", hh, "cash_receipts"),
        ("household_accrual_consumption", hh, "accrual_consumption"),
        ("household_cash_living", hh, "cash_living"),
        ("household_foreign_acquisition", hh, "foreign_executed"),
        ("household_cash_old", k, "HH_native_cash_old"),
        ("firm_formation", k, "capital_firm_real"),
        ("government_demand", k, "G_total_expenditure"),
        ("government_debt", k, "gg_debt"), ("government_unpaid", k, "AP_GOV"),
        ("bank_bond_purchase", g, "fin_actual"),
        ("government_issuance", g, "settled"),
        ("bank_equity", c, "equity_close"), ("bank_bonds_open", c, "bonds_open"),
        ("bank_reserves", c, "reserves_close"), ("bank_credit", c, "approved_total"),
        ("cb_draw", c, "cb_draw"), ("cb_private_need", c, "cb_need_private"),
        ("row_issue", f, "issue"), ("row_cash_to_exporter", f, "nfc_cash_credit"),
        ("row_hh_bid", f, "hh_bid"), ("row_hh_quota", f, "hh_quota_bid"),
        ("row_nfc_bid", f, "nfc_bid"), ("row_fin_bid", f, "fin_bid"),
        ("row_nfc_quota", f, "nfc_quota_bid"), ("row_fin_quota", f, "fin_quota_bid"),
        ("export_claim", external, "closing_export_claim"),
    ):
        if column in table:
            d[key] = table[column]
    fiscal = read("Kernel_ON_Fiscal")
    group = fiscal[fiscal.scope.eq("GENERAL_GOVERNMENT")].set_index("year") if "scope" in fiscal else pd.DataFrame()
    if "interest_paid" in group:
        d["government_interest"] = group.interest_paid
    debt = read("Debt_Roll_Annual").query("holder == 'TOTAL'").set_index("year")
    for column in ("new_financing_issue", "refunding_issue", "extra_redemption", "gross_issue", "net_issue"):
        d["debt_" + column] = debt[column]
    d["debt_plus_unpaid"] = d.government_debt + d.government_unpaid
    books = read("Sector_Book")
    bonds = books.query("sector == 'BANK' and instrument == 'BOND'").set_index("year").asset
    d["bank_gov_bonds_open"] = bonds.shift().reindex(years)
    d["irr_indicator"] = (d.bank_gov_bonds_open * .04).div(d.bank_equity.where(d.bank_equity > 0))
    check("gdp_capacity_upper", d.gdp - d.capacity, absolute=False)
    check("bank_equity_nonnegative", -d.bank_equity, absolute=False)
    check("no_direct_underwriting", g.boj_underwriting)
    check("row_holder_total", f.hh_issue + f.nfc_issue + f.fin_issue - f.issue)
    check("row_identified_request", f.issue - f.request, absolute=False)
    check("row_household_deposit_debit", f.hh_cash_debit - f.hh_issue)
    check("row_exporter_cash_settlement", f.nfc_cash_credit - (f.issue - f.nfc_issue))
    check("row_debit_within_open_hh_deposits", f.hh_cash_debit - hh.deposit_open, absolute=False)
    journal = read("External_Finance_Journal")
    check("export_claim_journal_rollforward", journal.residual)
    d["export_old_cash_recovery"] = external.export_old_recovery
    d["export_new_unpaid"] = external.export_new_unpaid
    d["export_transferred_claims_face"] = external.export_assigned_face
    row_bonds = read("ROW_Bonds")
    face_delta = (row_bonds.closing - row_bonds.opening - row_bonds.issue
                  + row_bonds.principal_paid - row_bonds.valuation).groupby(row_bonds.year).sum()
    reinvestment = f.get("reinvested", pd.Series(0., index=years)).fillna(0)
    check("row_bond_face_rollforward", face_delta.reindex(years, fill_value=0) - reinvestment)
    d["row_reinvested_noncash"] = reinvestment
    held = row_bonds.query("holder == 'HH'").groupby("year")[["issue", "principal_paid"]].sum()
    d["row_hh_principal_paid"] = held.principal_paid.reindex(years, fill_value=0)
    d["row_hh_net_bond_transaction"] = f.hh_issue - d.row_hh_principal_paid
    d["row_hh_opening_deposit"] = hh.deposit_open
    d["row_bank_assigned_claim_cash"] = annual("External_Annual").bank_acquired

    for holder in ("hh", "nfc", "fin"):
        check("row_" + holder + "_cash_cap", f[holder + "_issue"] - f[holder + "_free"], absolute=False)

    if "fa_limit" in f and f.fa_limit.notna().any():
        active = f[f.fa_limit.notna()]
        check("row_bid_cap", active.hh_bid + active.nfc_bid + active.fin_bid - active.fa_limit,
              absolute=False)
        prior_gdp = read("Volume_Measure_Annual").set_index("year").gdp_nominal.shift()
        later = active.loc[2028:]
        check("row_existing_2_3pct_limit", later.fa_limit - .023 * prior_gdp.loc[later.index], 1e-4)
        original_others = active.nfc_quota_bid + active.fin_quota_bid
        allowed = (active.fa_limit - active.hh_bid).clip(lower=0)
        scale = allowed.div(original_others.where(original_others > 0)).clip(upper=1).fillna(1)
        for holder in ("nfc", "fin"):
            check("row_proportional_displacement_" + holder,
                  active[holder + "_bid"] - scale * active[holder + "_quota_bid"])
        share = .5 if arm == "FINAL50" else 1.
        want = pd.concat([active.hh_demand_prior, active.hh_free, active.fa_limit], axis=1).min(axis=1)
        expected = active.hh_quota_bid + share * (want - active.hh_quota_bid).clip(lower=0)
        check("row_household_bid_rule", active.hh_bid - expected)

    if "cb_draw" in c and c.cb_draw.fillna(0).gt(tolerance).any():
        check("cb_draw_collateral_cap", c.cb_draw - c.cb_collateral_capacity, absolute=False)
        if "cb_collateral_eligible_face" in c:
            d["collateral_excluded"] = c.cb_bond_disposals_excluded
            d["collateral_eligible"] = c.cb_collateral_eligible_face
            d["collateral_pledged"] = c.cb_collateral_pledged_face
            d["collateral_unpledged"] = c.cb_collateral_unpledged_face
            check("pledged_within_retained_opening", c.cb_collateral_pledged_face - c.cb_collateral_eligible_face, absolute=False)
            check("pledged_within_closing", c.cb_collateral_pledged_face - bonds.loc[years], absolute=False)
            check("pledge_matches_draw", c.cb_collateral_pledged_face * .93 - c.cb_draw)
            check("private_scope", c.cb_need_for_government)
        check("cb_draw_ceiling", c.cb_draw - c.cb_ceiling, absolute=False)
        check("cb_collateral_coverage_headroom",
              c.cb_collateral_cover - (c.cb_collateral_capacity - c.cb_draw))
        d["cb_implied_pledged_face"] = c.cb_draw / .93
        d["cb_implied_unencumbered_face"] = c.cb_bank_bonds_open - d.cb_implied_pledged_face
        d["cb_loan_repaid"] = c.cb_repaid
        d["cb_interest_paid"] = c.cb_interest
        check("cb_loan_rollforward", c.cb_loan_open + c.cb_draw - c.cb_repaid - c.cb_loan_close)
        check("cb_repayment_next_year", (c.cb_repaid - c.cb_draw.shift()).iloc[1:])
        check("cb_interest", c.cb_interest - .0175 * c.cb_repaid)
        check("cb_solvent_draw", c.cb_draw.where(c.cb_solvent.ne(1), 0), absolute=False)
        books = read("Sector_Book").query("instrument == 'BOJLOAN'")
        assets = books.query("sector == 'BOJ'").set_index("year").asset.loc[years]
        debts = books.query("sector == 'BANK'").set_index("year").liability.loc[years]
        check("cb_pair_ledger", assets - debts)
        check("cb_pair_stock", assets - c.cb_loan_close)
    if arm in ("FINAL50", "FINAL100") and "cb_draw" in c:
        check("cb_private_draw_cap", c.cb_draw - c.cb_need_private, absolute=False)
    if arm != "B0":
        e = read("enterprise_profit").query("sector == 'NFC'").set_index("year")
        l = read("ledger").query("payer == 'NFC' and item == 'profit_linked_dividend'")
        booked = l.groupby("year")[["accrued", "paid"]].sum().reindex(years, fill_value=0)
        if arm != "B0":
            d["nfc_dividend_declared"] = e.dividend_declared
            d["nfc_dividend_paid"] = e.explicit_dividend_paid
            check("dividend_booked_declared", booked.accrued - e.dividend_declared.loc[years])
            check("dividend_cash_booked", booked.paid - e.explicit_dividend_paid.loc[years])
            close = e.explicit_dividend_close.reindex(range(2026, 2056)).fillna(0)
            check("dividend_arrears_rollforward", close.diff().loc[years]
                  - (booked.accrued - booked.paid - e.explicit_dividend_old_paid.loc[years]))
    if case.endswith("_F"):
        r = read("F_Rebate_Annual").set_index("year").loc[2027:2055]
        for col in ("planned_rebate", "planned_repayment", "rebate_cash_paid", "repayment_paid",
                    "free_cash", "deferred_balance", "repayment_due"):
            d["f_" + col] = r[col]
        check("f_planned_split_50_50", r.planned_rebate - r.planned_repayment)
        check("f_payment_free_cash_bound", r.rebate_cash_paid + r.repayment_paid - r.free_cash,
              absolute=False)
        check("f_deferred_closure",
              r.deferred_balance.diff().fillna(r.deferred_balance.iloc[0])
              - (r.planned_rebate + r.planned_repayment - r.rebate_cash_paid - r.repayment_paid))
    d["arm"], d["case"] = arm, case
    rows.append(d.reset_index())


for raw in sorted(raw_root.glob("FINAL*")):
    arm, case = raw.name.split("_", 1)
    audit(arm, case, raw)
for case in sorted({row["case"].iloc[0] for row in rows}):
    audit("B0", case, baseline / case)
for case in ("GM_CP_P_SQ", "GM_CP_P_F", "GM_CP_P_N3"):
    audit("GovernmentSensitivity", case, government_sensitivity / ("ABC_" + case))
    
annual = pd.concat(rows, ignore_index=True)
annual.to_csv(output / "Annual_Comparison.csv", index=False)
pd.DataFrame(checks).to_csv(output / "Self_Checks.csv", index=False)
left = annual[annual.arm == "FINAL50"].set_index(["case", "year"]).drop(columns="arm")
right = annual[annual.arm == "B0"].set_index(["case", "year"]).drop(columns="arm")
delta = left - right.reindex(left.index)
# Exact symmetric two-factor decomposition of nominal spending when quantity times index
# matches the ledger definition. Keep the residual to expose a convention mismatch.
delta["nominal_quantity_component"] = delta.market_volume * (left.market_price + right.market_price.reindex(left.index)) / 2
delta["nominal_price_component"] = delta.market_price * (left.market_volume + right.market_volume.reindex(left.index)) / 2
delta["nominal_decomposition_residual"] = (
    delta.market_nominal - delta.nominal_quantity_component - delta.nominal_price_component
)
delta.to_csv(output / "Consumption_Annual_Delta.csv")
totals = delta.groupby("case").sum(min_count=1).add_suffix("_sum")
final = delta.xs(2055, level="year").add_suffix("_2055")
totals.join(final).to_csv(output / "Consumption_Case_Delta.csv")
