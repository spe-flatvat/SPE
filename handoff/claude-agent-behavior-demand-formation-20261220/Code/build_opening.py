"""Build the 2026 opening balance sheet from BOJ flow-of-funds 2026-03 end stocks (Work extraction sjlong.csv), cell-traceable.
HH/NFC instrument stocks are observations (same time/definition); GOV/SS keep the M21 fixed fiscal openings (BOJ does not separate SS funds by instrument).
Conversion: 2026-03 end stock is used as the 2026 opening (no rescaling); unit JPY_100_MILLION -> trillion (/1e4)."""
import sys, pandas as pd, csv
def build(extracted_dir, foundation_opening_csv, out_csv, log_csv):
    d = pd.read_csv(f"{extracted_dir}/sjlong.csv"); d = d[(d.period == "2026/1Q") & (d.account_kind == "STOCK")]
    def g(sheet, cell, expect):
        r = d[(d.sheet.astype(str) == str(sheet)) & (d.cell == cell)].iloc[0]; assert expect in r["item"], (cell, r["item"])
        return float(r.value) / 1e4, f"sjlong.xlsx:{sheet}!{cell}"
    rows, log = [], []
    def add(sec, ins, side, v, ref, status, note=""): rows.append((sec, ins, side, v, status, ref, note)); log.append(dict(sector=sec, instrument=ins, side=side, value_trn=v, source=ref, status=status))
    hh_tot, r1 = g(35, "N38", "金融資産残高合計"); hh_dep, r2 = g(35, "N39", "現金・預金"); hh_fund, r3 = g(35, "N53", "保険・年金・定型保証"); hh_liab, r4 = g(35, "N59", "金融負債残高合計")
    add("HH", "DEP", "A", hh_dep, r2, "OBSERVED_PRIMARY"); add("HH", "LOAN", "L", hh_liab, r4, "OBSERVED_PRIMARY", "total HH financial liabilities booked as LOAN (loans 380.3 + other liabilities)")
    add("HH", "FUND", "A", hh_fund, r3, "OBSERVED_PRIMARY"); add("HH", "OTHER", "A", hh_tot - hh_dep - hh_fund, r1, "DERIVED_CLASSIFICATION", "equities, trusts, bonds, foreign securities: unmodelled, no revaluation")
    n_tot, r5 = g(33, "N6", "金融資産残高合計"); n_dep, r6 = g(33, "N7", "現金・預金"); n_loan, r7 = g(33, "N25", "貸出")
    add("NFC", "DEP", "A", n_dep, r6, "OBSERVED_PRIMARY"); add("NFC", "LOAN", "L", n_loan, r7, "OBSERVED_PRIMARY"); add("NFC", "OTHER", "A", n_tot - n_dep, r5, "DERIVED_CLASSIFICATION", "trade credit, equities, FDI etc.; unmodelled")
    for r in csv.DictReader(open(foundation_opening_csv, encoding="utf-8")):
        if r["sector"] in ("GOV", "SS"): add(r["sector"], r["instrument"], r["side"], float(r["value_trn"]), "B12-12 fixed fiscal opening", "MODEL_FIXED", "BOJ does not give SS-fund instrument stocks in the retrieved extraction")
    w = csv.writer(open(out_csv, "w", newline="", encoding="utf-8")); w.writerow(["sector", "instrument", "side", "value_trn", "status", "source_id", "note"]); w.writerows(rows)
    pd.DataFrame(log).to_csv(log_csv, index=False)
if __name__ == "__main__": build(*sys.argv[1:5])
