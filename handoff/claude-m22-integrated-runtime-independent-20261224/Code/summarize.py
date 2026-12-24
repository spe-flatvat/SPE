"""usage: python3 -I -B summarize.py <runtime_root> <run_dir_A> <run_dir_B> <out_dir>
Compares raw CSV bytes with the fixed CM_ON receipt (Byte_Identity.csv ON_REPEAT, 85 rows) and with available fixed originals; compares run A and run B byte-wise.
Does not store hashes or content of generated CSV; only names, sizes, flags and numeric differences."""
import csv, hashlib, os, re, sys
rt, A, B, out = sys.argv[1:5]
R = os.path.join(rt, "source/handoff/chatgpt-common-financial-market-native-20261223/Results")
exp = {r["file"]: r["expected"] for r in csv.DictReader(open(os.path.join(R, "Byte_Identity.csv"), newline="")) if r["check"] == "ON_REPEAT"}
assert len(exp) == 85
h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
num = re.compile(r"-?\d+\.?\d*(?:[eE][-+]?\d+)?")
rows = []; nrows = []
for n in sorted(exp):
    pa = os.path.join(A, n); pb = os.path.join(B, n); fx = os.path.join(R, "CM_ON_" + n)
    have = os.path.isfile(pa); ha = h(pa) if have else None
    orig = open(fx, "rb").read() if os.path.isfile(fx) else None
    size_ok = None if orig is None or not have else (len(orig) == os.path.getsize(pa))
    rows.append((n, os.path.getsize(pa) if have else "", "" if orig is None else len(orig), "YES" if have and ha == exp[n] else "NO", "" if size_ok is None else ("YES" if size_ok else "NO"), "YES" if have and os.path.isfile(pb) and h(pb) == ha else "NO"))
    if orig is not None and have:
        a = orig.decode("utf-8"); b = open(pa, encoding="utf-8").read(); ta, tb = num.findall(a), num.findall(b)
        st = re.sub(num, "#", a) == re.sub(num, "#", b); mx = max([abs(float(x) - float(y)) / (1 + abs(float(x))) for x, y in zip(ta, tb)] or [0.0]) if len(ta) == len(tb) else None
        nrows.append((n, len(ta), len(tb), st, mx))
with open(os.path.join(out, "Byte_Comparison.csv"), "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["file", "actual_bytes", "fixed_original_bytes", "sha256_matches_fixed_expected", "size_matches_fixed_original", "run_A_equals_run_B_bytes"]); w.writerows(rows)
with open(os.path.join(out, "Numeric_Agreement.csv"), "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["file", "numeric_tokens_fixed", "numeric_tokens_actual", "text_structure_identical_after_masking_numbers", "max_relative_difference"]); w.writerows(nrows)
print(sum(r[3] == "YES" for r in rows), len(rows), sum(r[5] == "YES" for r in rows), len(nrows))
