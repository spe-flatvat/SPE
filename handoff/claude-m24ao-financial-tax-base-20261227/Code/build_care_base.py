"""M24ao: add the long-term care / welfare / childcare class to the M24e common-base table, from the same M24d original.
usage: python3 -I -B build_care_base.py <io2020.xlsx> <M24e table> <out table>"""
import csv, math, sys, openpyxl
src, base, out = sys.argv[1:4]
ws = openpyxl.load_workbook(src, read_only=True, data_only=True).active
R = [r for r in ws.iter_rows(min_row=3, max_col=16, values_only=True)]
hh, hr = {}, {}
for i, r in enumerate(R, 3):
    if r[1] == "721100": hh[r[0]] = hh.get(r[0], 0.0) + float(r[15] or 0); hr.setdefault(r[0], i)
CARE = ("6431021", "6431031", "6431041", "6431051", "6441011", "6441021")   # social welfare, childcare, long-term care
def exempt(row): return row in ("5311011", "5311012", "6311011", "6311021") or row[:4] in ("5312", "5521", "5531", "6411", "6431", "6441", "6111")
def parts(col):
    tax = math.fsum(float(r[15] or 0) for r in R if r[1] == col and r[0][:2] < "70" and not exempt(r[0]))
    return tax, [float(r[3]) for r in R if r[1] == col and r[0] == "9700000"][0]
def theta(col):
    t, o = parts(col); return t / o
num = math.fsum(hh[k] for k in CARE)
th = math.fsum(hh[k] * theta(k[:6]) for k in CARE) / num                       # weighted by household purchases
ltc = [parts(c) for c in ("644101", "644102")]
th_ltc = math.fsum(a for a, _ in ltc) / math.fsum(b for _, b in ltc)           # long-term care columns, weighted by output
rows = list(csv.DictReader(open(base, encoding="utf-8")))
cols = list(rows[0])
rows.append(dict(zip(cols, ["CARE", round(num / 1000, 7), "io2020.xlsx Sheet1!" + "+".join("P%d" % hr[k] for k in CARE), rows[0]["denominator_trn"],
    rows[0]["denominator_source"], "CY2020", "trn_nominal", "STAT_CLASS_CANDIDATE", "BY_STATISTICAL_CLASS", round(th, 8),
    "columns 643102-643105, 644101, 644102; taxable intermediate purchases/output, weighted by household purchases; no capital goods",
    "household-paid social welfare, childcare and long-term care; non-taxable in current law (social welfare and LTC insurance services); some items inside the class may be taxable; no contract-level tax status"])))
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, cols, lineterminator="\n"); w.writeheader(); w.writerows(rows)
print("household care share", num / 1000, "theta_household", th, "theta_ltc_insurance", th_ltc)
