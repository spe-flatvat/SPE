"""Derive reference ratios from Sources/Primary_Source_Table.csv (arithmetic only).
Usage: python3 -I Reference_Ratios.py Sources/Primary_Source_Table.csv Results/Reference_Ratios.csv
Ratios are OBSERVED history used only as reference scalings for fiscal-frame sensitivities.
FY2020-21 values describe a DEMAND-COLLAPSE episode; they are not coefficients for supply-destruction crises and imply no causal estimate."""
import csv
import sys

src = {r["id"]: r for r in csv.DictReader(open(sys.argv[1], encoding="utf-8"))}
v = lambda k: float(src[k]["value"])
rows = []


def add(label, fy, basis, num_id, den_id, note):
    num, den = v(num_id), v(den_id)
    rows.append(dict(label=label, fiscal_year=fy, basis=basis, numerator_id=num_id, numerator_trn=num, denominator_id=den_id, denominator_trn=den,
                     ratio_pct_gdp=100 * num / den, note=note))


add("OBS_FY2019_ACTUAL", 2019, "new_financing_bonds_proceeds/nominal_GDP", "A2019_new_financing_bonds", "N2019_nominal_gdp", "pre-pandemic normal-time reference")
add("OBS_FY2020_ACTUAL", 2020, "new_financing_bonds_proceeds/nominal_GDP", "S2020_new_financing_bonds_proceeds", "N2020_nominal_gdp", "demand-collapse episode peak (3 supplementary budgets)")
add("OBS_FY2020_AUTH", 2020, "authorized_limit/nominal_GDP", "P20_AFTER_3RD_SUPP_new_financing_bonds", "N2020_nominal_gdp", "after-3rd-supp plan, authorization not settlement")
add("OBS_FY2021_ACTUAL", 2021, "new_financing_bonds_proceeds/nominal_GDP", "S2021_new_financing_bonds_proceeds", "N2021_nominal_gdp", "second pandemic year, settlement")
add("OBS_FY2021_AUTH", 2021, "after-supp plan/nominal_GDP", "P21_AFTER_SUPP_new_financing_bonds", "N2021_nominal_gdp", "authorization; settlement was lower (unused authorization)")
add("OBS_FY2022_INITIAL", 2022, "initial plan/nominal_GDP", "P22_INITIAL_new_financing_bonds", "N2022_nominal_gdp", "plan only (settlement not retrieved)")
rows.append(dict(label="MODEL_FY2026_CAP", fiscal_year=2026, basis="29.584/model nominal GDP 2026 (600)", numerator_id="R2026_new_init", numerator_trn=v("R2026_new_init"),
                 denominator_id="MODEL_NOMINAL_GDP_2026", denominator_trn=600.0, ratio_pct_gdp=100 * v("R2026_new_init") / 600.0,
                 note="model-internal GDP (600 trn) differs from the SNA vintage; ratio shown only for scale"))
rows.append(dict(label="OBS_FY2026_SUPP1_VS_INITIAL", fiscal_year=2026, basis="after-supp1 / initial new financing", numerator_id="R2026_new_supp1", numerator_trn=v("R2026_new_supp1"),
                 denominator_id="R2026_new_init", denominator_trn=v("R2026_new_init"), ratio_pct_gdp=100 * v("R2026_new_supp1") / v("R2026_new_init"),
                 note="value is a MULTIPLE in percent of initial amount (not % of GDP): FY2026 first supplementary raised the authorization by 10.5%"))
for fy in (2020, 2021):
    rows.append(dict(label=f"OBS_FY{fy}_ISSUED_OVER_AUTH", fiscal_year=fy, basis="settled new bonds / authorized limit", numerator_id=f"S{fy}_new_financing_bonds_proceeds",
                     numerator_trn=v(f"S{fy}_new_financing_bonds_proceeds"), denominator_id=f"S{fy}_special_limit",
                     denominator_trn=v(f"S{fy}_special_limit") + v(f"S{fy}_construction_limit"),
                     ratio_pct_gdp=100 * v(f"S{fy}_new_financing_bonds_proceeds") / (v(f"S{fy}_special_limit") + v(f"S{fy}_construction_limit")),
                     note="percent of authorization, not % of GDP"))
with open(sys.argv[2], "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows({k: (round(x, 6) if isinstance(x, float) else x) for k, x in r.items()} for r in rows)
for r in rows:
    print(r["label"], round(r["ratio_pct_gdp"], 3))
