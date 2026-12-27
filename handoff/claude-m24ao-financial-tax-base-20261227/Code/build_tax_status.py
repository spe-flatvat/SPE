"""M24ao: status of the residual tax-base items (B12-7 / M24al ledger) and the static diagnostics that are NOT in the model.
usage: python3 -I -B build_tax_status.py <delivery dir>"""
import csv, sys
from pathlib import Path
out = Path(sys.argv[1]) / "Data"
C = ["item", "policy", "status", "amount_trn", "amount_meaning", "basis", "reason_or_limit"]
R = [
 ("education paid by households", "F", "CONNECTED_EARLIER", 3.9137, "CY2020 base", "IO2020 (M24e); F text 4.1", ""),
 ("rent paid by households (not imputed)", "F", "CONNECTED_EARLIER", 14.8984, "CY2020 base", "IO2020 (M24e); F text 4.1", ""),
 ("social welfare, childcare, long-term care paid by households", "F", "CONNECTED_M24ao", 3.1006, "CY2020 base", "IO2020 rows 6431/6441; F text 4.1 (formerly non-taxable transactions)", "class may hold items already taxable; no contract-level status"),
 ("long-term care insurance in-kind purchases", "F", "CONNECTED_M24ao", "", "model flow (about 12.3 trn in 2035)", "native ledger SS_LTC to NFC; F text 4.1", "no price pass-through, as for insured medical purchases"),
 ("insured medical purchases", "F", "CONNECTED_EARLIER", "", "model flow", "medical overlay (on in the current line)", ""),
 ("medical co-payments of households", "N3", "RESIDUAL", 7.722, "CY2020 base still inside the standard part", "IO2020 (M24e crosswalk)", "non-taxable in current law; taxed at the N3 standard rate today; N3 text does not say whether exemptions remain"),
 ("imputed rent", "SQ/F/N3", "EXCLUDED", "", "no transaction", "no cash transaction", ""),
 ("financial transactions", "F", "EXCLUDED_BY_TEXT", 12.5898, "CY2020 base", "F text 4.1 excludes financial transactions", ""),
 ("land lease paid by households", "F", "STATIC_DIAGNOSTIC_ONLY", 0.2605, "FY2024 SNA household rent of land paid", "SNA household account AF15", "about 0.012 trn a year at 5 percent if tax is inside the amount; not in the model"),
 ("land lease paid by businesses", "F", "STATIC_DIAGNOSTIC_ONLY", "", "creditable intermediate purchase", "input tax credit", "net revenue about zero when fully creditable"),
 ("sale of land and existing buildings", "F", "LIMITED_STOP", "", "", "asset transfer; total transaction value is not net transfer", "no agreed base; F text leaves land and building detail to later design"),
 ("exemption threshold 2.4 million yen", "F", "LIMITED_STOP", "", "", "F text 4.4", "no sales distribution data held"),
 ("existing income tax replaced by N3 lines", "N3", "CONNECTED_EARLIER", "", "", "M24ag/ah; replaced amount equals the identified existing tax (check C33)", "no second levy on the identified base"),
 ("corporate tax 20 percent", "N3", "SENSITIVITY_RUN", "", "two declared readings", "DIRECT20 and STAT_RATIO", "conversion basis from statutory to effective rate not settled"),
 ("corporate preferential 16 percent", "N3", "LIMITED_STOP", "", "", "N3 text 4.3", "dividend and investment ratios have no defined denominator and no firm data"),
 ("inheritance and gift tax 40 percent", "N3", "STATIC_DIAGNOSTIC_ONLY", round(21.6335 * .4 - 3.0053, 4), "trn a year, observed taxable filers only, before basic deduction", "National Tax Agency FY2023 base 21.6335 and tax 3.0053", "base after abolishing deductions undefined; gift base not held; asset transfer, not sales or GDP; not in the model"),
]
with open(out / "Tax_Base_Status.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(C); w.writerows(R)
print(len(R))
