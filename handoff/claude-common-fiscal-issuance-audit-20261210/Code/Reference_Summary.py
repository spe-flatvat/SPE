"""Per-fiscal-year reference table (plan vs settlement vs authorization) built only from Sources/Primary_Source_Table.csv. Missing items are 'N/A'.
Usage: python3 -I Reference_Summary.py Sources/Primary_Source_Table.csv Results/Reference_Fiscal_Summary.csv"""
import csv
import sys

src = {r["id"]: float(r["value"]) for r in csv.DictReader(open(sys.argv[1], encoding="utf-8"))}
g = lambda k: src.get(k, "N/A")
NA = "N/A"


def ratio(n, d):
    return NA if NA in (n, d) else round(100 * n / d, 4)


rows = []
for fy in (2019, 2020, 2021, 2022, 2024, 2025, 2026):
    gdp = g(f"N{fy}_nominal_gdp")
    init = {2020: g("P20_INITIAL_new_financing_bonds"), 2021: g("P21_INITIAL_new_financing_bonds"), 2022: g("P22_INITIAL_new_financing_bonds"), 2026: g("R2026_new_init")}.get(fy, NA)
    final_plan = {2020: g("P20_AFTER_3RD_SUPP_new_financing_bonds"), 2021: g("P21_AFTER_SUPP_new_financing_bonds"), 2025: g("R2025_new_supp"), 2026: g("R2026_new_supp1")}.get(fy, NA)
    settled = {2019: g("A2019_new_financing_bonds"), 2020: g("S2020_new_financing_bonds_proceeds"), 2021: g("S2021_new_financing_bonds_proceeds"),
               2024: g("S2024_new_financing_bonds_proceeds"), 2025: g("S2025_new_financing_bonds_proceeds")}.get(fy, NA)
    refund = {2019: g("A2019_refunding_bonds"), 2020: g("A2020_refunding_bonds"), 2021: g("A2021_refunding_bonds"), 2022: g("P22_INITIAL_refunding_bonds"), 2026: g("R2026_refund_init")}.get(fy, NA)
    gross = {2019: g("A2019_total_issuance"), 2020: g("A2020_total_issuance"), 2021: g("A2021_total_issuance"), 2022: g("P22_INITIAL_total_issuance"), 2026: g("R2026_gross_init")}.get(fy, NA)
    stock = {2019: g("B2019_ordinary_jgb_outstanding"), 2020: g("B2020_ordinary_jgb_outstanding"), 2021: g("B2021_ordinary_jgb_outstanding"),
             2022: g("B2022_ordinary_jgb_outstanding"), 2024: g("R2024_stock_actual"), 2025: g("R2025_stock_actual")}.get(fy, NA)
    unused = NA if NA in (final_plan, settled) else round(final_plan - settled, 4)
    rows.append(dict(fiscal_year=fy, nominal_gdp_trn=gdp, new_bonds_initial_plan=init, new_bonds_final_plan_or_authorization=final_plan, new_bonds_settled=settled,
                     final_plan_minus_settled=unused, new_bonds_settled_pct_gdp=ratio(settled, gdp), new_bonds_final_plan_pct_gdp=ratio(final_plan, gdp),
                     model_cap_over_settled=(NA if settled == NA else round(29.584 / settled, 4)), refunding_bonds=refund, gross_issuance=gross, ordinary_jgb_stock_end_fy=stock,
                     general_account_outlay_settled=g(f"G{fy}_general_account_expenditure_settled"), tax_revenue_settled=g(f"G{fy}_tax_revenue_settled"),
                     interest_transfer_settled=g(f"D{fy}_interest_transfer_settled"), status_note={2019: "settled", 2020: "settled (demand-collapse episode)", 2021: "settled new bonds; refunding/gross/stock are after-supp plan/projection per source note",
                                                                                                   2022: "initial plan only; settlement not retrieved", 2024: "settled; nominal GDP not retrieved",
                                                                                                   2025: "settled (FY2025 = 令和7年度); stock from repo RP-022; nominal GDP not retrieved",
                                                                                                   2026: "plan/authorization only (budget enacted 2026-04-07; first supplementary 2026-06-05)"}[fy]))
with open(sys.argv[2], "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print({k: r[k] for k in ("fiscal_year", "new_bonds_settled", "new_bonds_settled_pct_gdp", "model_cap_over_settled", "final_plan_minus_settled")})
