"""Independent check of the 185 M24d observations against the originals, by the location written in each row (not by re-running Work's extract.py).
Usage: verify_m24d.py M24D_DIR OUT_CSV.  Needs openpyxl and pdftotext."""
import csv, re, subprocess, sys, openpyxl
src, out = sys.argv[1:3]; W = {}; P = {}
def cell(f, sheet, a):
    if f not in W: W[f] = openpyxl.load_workbook(f"{src}/Original/{f}", data_only=True, read_only=(f == "io2020.xlsx"))
    ws = W[f]
    if f == "io2020.xlsx":
        if "G" not in P: P["G"] = {i: r for i, r in enumerate(ws.active.iter_rows(min_row=1, max_col=16, values_only=True), 1)}
        r = P["G"][int(a[1:])]; return r[15], (r[0], r[1])
    return ws[sheet][a].value, None
def text(f):
    if f not in P: P[f] = (open(f"{src}/Original/{f}", encoding="utf-8").read() if f.endswith("html") else subprocess.run(["pdftotext", "-layout", f"{src}/Original/{f}", "-"], capture_output=True, text=True).stdout)
    return P[f]
res = []
for n in range(1, 7):
    for i, r in enumerate(csv.DictReader(open(f"{src}/Data/N{n}.csv", encoding="utf-8")), 2):
        f, loc, v = r["original"], r["location"], r["value"]
        if f.endswith("xlsx"):
            m = re.match(r"(.*)!([A-Z]+\d+)(?:; row_code=(\w+); demand_code=(\w+))?$", loc); x, k = cell(f, m[1], m[2])
            ok = abs(float(x) - float(v)) < 1e-9 and (k is None or k == (m[3], m[4])); how = "cell"
        elif v == "": ok = "…" in text(f); how = "source marks undisclosed"
        else:
            s = f"{float(v):.1f}%" if r["unit"] == "percent" else f"{int(float(v)):,}"
            ok = re.search(r"(?<![\d,])" + re.escape(s) + r"(?![\d,])", text(f)) is not None; how = "printed figure present in the document"
        res.append([f"N{n}", i, r["period"], r["scope"], r["metric"], v, r["unit"], f, loc, how, "PASS" if ok else "FAIL"])
with open(out, "w", newline="", encoding="utf-8") as h:
    w = csv.writer(h, lineterminator="\n"); w.writerow("lane,csv_line,period,scope,metric,value,unit,original,location,method,status".split(",")); w.writerows(res)
from collections import Counter
print(len(res), Counter((r[9], r[10]) for r in res))
