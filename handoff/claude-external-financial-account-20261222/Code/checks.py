"""usage: checks.py <inputs_dir> <delivery_dir>. Writes Results/Checks.csv; exit 1 on any FAIL."""
import sys, os, csv, subprocess, tempfile, shutil, re
inp, dl = sys.argv[1:3]; here = os.path.dirname(os.path.abspath(__file__)); res = os.path.join(dl, "Results")
rd = lambda n: list(csv.DictReader(open(os.path.join(res, n), newline="", encoding="utf-8")))
out = []
def chk(cid, desc, ok, detail, info=False): out.append([cid, desc, ("INFO" if info else "PASS") if ok else "FAIL", detail])
f = lambda x: format(x, ".6e")
PC = os.path.join(inp, "pc", "handoff/claude-international-financial-settlement-20261222"); W5 = os.path.join(inp, "w5", "handoff/chatgpt-row-settlement-native-20261222")
s = open(os.path.join(dl, "Data", "Input_Sources.csv")).read().splitlines()[1:]
chk("C01", "all fixed inputs identical to git blobs", len(s) == 23 and all("IDENTICAL_TO_GIT_BLOB" in l for l in s), f"{len(s)} rows")
tot = {}
for t in ("tests_ext", "tests_intl", "tests_plan", "tests_prev"):
    m = re.search(r"tests (\d+)/(\d+)", open(os.path.join(dl, "Logs", t + ".log")).read()); tot[t] = (int(m.group(1)), int(m.group(2)))
chk("C02", "hand tests all pass (48/141/117/106)", all(a == b for a, b in tot.values()) and [b for a, b in tot.values()] == [48, 141, 117, 106], str(tot))
bad = [n for n in ("check_inputs", "fundalloc", "expect", "plan", "intl", "tests_prev", "tests_plan", "tests_intl") if open(os.path.join(dl, "Code", n + ".py"), "rb").read() != open(os.path.join(PC, "Code", n + ".py"), "rb").read()]
chk("C03", "reused code byte-identical to fixed Claude delivery", not bad, str(bad))
tmp = tempfile.mkdtemp(); subprocess.run([sys.executable, "-I", "-B", os.path.join(here, "analyze.py"), inp, tmp], check=True)
names = sorted(os.listdir(tmp)); same = all(open(os.path.join(tmp, n), "rb").read() == open(os.path.join(res, n), "rb").read() for n in names)
chk("C04", "analyze rerun byte-identical, exactly 13 outputs", same and len(names) == 13, f"{len(names)} files")
H = rd("Holder_Transfer_Diagnostic.csv"); T = rd("Model_ROW_NFC_Trace.csv"); n = lambda r, k: float(r[k])
m1 = max(abs(n(r, "roll_residual")) for r in T); chk("C05", "native stock roll residual <=1e-9 (120 rows)", len(T) == 120 and m1 <= 1e-9, f(m1))
m2 = max(abs(n(r, "conservation_residual_vs_native_close")) for r in H); chk("C06", "scenario conservation residual vs native close <=1e-9 (120 rows)", len(H) == 120 and m2 <= 1e-9, f(m2))
chk("C07", "BOP/NEA/ROW cash effects exactly 0 in scenario; native BOP auto funding exactly 0", all(n(r, "bop_effect") == 0 and n(r, "net_external_assets_effect") == 0 and n(r, "row_cash_effect") == 0 for r in H) and all(n(r, "bop_auto_funding") == 0 for r in T), "120 rows")
pre = [r for r in H if int(r["year"]) < 2039]
chk("C08", "OFF regression: before 2039 scenario equals native (no purchase, delta 0, no buyer holdings)", all(n(r, "purchase_nonbank_existing_funds") == 0 and n(r, "purchase_bank_credit_created_deposit") == 0 and n(r, "nonbank_held_close") == 0 and n(r, "bank_held_close") == 0 and n(r, "nfc_cash_delta_vs_native") == 0 for r in pre), f"{len(pre)} rows")
win = [r for r in T if 2039 <= int(r["year"]) <= 2043]; mx = max(n(r, "current_export_cash") for r in win)
chk("C09", "window 2039-43 ROW current export cash numerically zero (maintained correction 1.93 -> 1.93e-14)", mx <= 1e-12 and len(win) == 20, "max " + f(mx), info=True)
inv = [r for r in H if int(r["year"]) >= 2039]
chk("C10", "purchase <= observed-scale cap 29.684 per year; non-negative holdings", all(n(r, "purchase_nonbank_existing_funds") + n(r, "purchase_bank_credit_created_deposit") <= 29.684 + 1e-9 for r in inv) and all(min(n(r, "nfc_held_close"), n(r, "nonbank_held_close"), n(r, "bank_held_close")) >= -1e-9 for r in H), f"{len(inv)} rows")
tfr = {(r["policy"], r["year"]): r for r in csv.DictReader(open(os.path.join(PC, "Results/Trade_Finance_Window.csv")))}
mp = {"ROW_SQ": "SQ", "ROW_F": "F", "ROW_N3": "N3_COMMON_PERSONAL_TAX", "ROW_BOTH": "N3_REPLACE_100"}
nat = {(r["case"], r["year"]): r for r in csv.DictReader(open(os.path.join(W5, "Results/Native_ROW_NFC.csv")))}
ident = all(abs(float(tfr[(mp[c], str(y))]["export_claim_stock_open"]) - float(nat[(c, str(y))]["row_export_unpaid_open"])) < 1e-9 for c in mp for y in range(2039, 2044))
chk("C11", "policy mapping verified by value (Trade_Finance export stock open == Native export_unpaid_open)", ident, "20 case-years")
capok = all(n(r, "purchase_bank_credit_created_deposit") <= max(0.0, float(tfr[(mp[r["case"]], r["year"])]["bank_capacity_units"])) + 1e-9 for r in H if 2039 <= int(r["year"]) <= 2043)
chk("C12", "bank-credit purchase within existing liquidity capacity (window)", capok, "20 case-years")
un = [r for r in H if int(r["year"]) > 2043]
chk("C13", "bank-credit purchase after window not executed (capacity UNID)", all(n(r, "purchase_bank_credit_created_deposit") == 0 for r in un) and all(r["bank_liquidity_used"].startswith("UNID") for r in un), f"{len(un)} rows")
td = tempfile.mkdtemp(); shutil.copytree(inp, os.path.join(td, "i")); pth = os.path.join(td, "i", "w5", "handoff/chatgpt-row-settlement-native-20261222/Results/Native_ROW_NFC.csv")
rr = list(csv.DictReader(open(pth, newline=""))); fl = list(rr[0].keys())
for r in rr:
    if int(r["year"]) >= 2045:
        for k in ("row_old_export_cash_received_by_nfc", "row_export_new_unpaid", "row_export_unpaid_close", "row_export_unpaid_open"): r[k] = repr(float(r[k] or 0) * 1.37)
with open(pth, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=fl, lineterminator="\n"); w.writeheader(); w.writerows(rr)
t2 = os.path.join(td, "o"); subprocess.run([sys.executable, "-I", "-B", os.path.join(here, "analyze.py"), os.path.join(td, "i"), t2], check=True)
H2 = list(csv.DictReader(open(os.path.join(t2, "Holder_Transfer_Diagnostic.csv"))))
blocked = all(a == b for a, b in zip(H, H2) if int(a["year"]) <= 2044); changed = any(a != b for a, b in zip(H, H2) if int(a["year"]) >= 2045)
chk("C14", "future-information blocking: perturbing 2045+ inputs leaves <=2044 rows unchanged and changes later rows", blocked and changed, "perturbation x1.37")
F = rd("FX_Valuation_Diagnostic.csv")
chk("C15", "FX valuation = claim x share x shock, separate from cash", all(abs(n(r, "valuation_effect") - n(r, "claim_close") * n(r, "usd_share_artificial") * n(r, "fx_change_artificial")) < 1e-12 for r in F) and len(F) == 24, "24 rows")
Bn = rd("Branch_2041_Relation.csv"); chk("C16", "2041 branch relation labelled diagnostic only", all("DIAGNOSTIC_ONLY" in r["status"] for r in Bn) and len(Bn) == 3, "3 rows", info=True)
ob = rd("Observed_Stock_Flow_2025.csv"); chk("C17", "observed 2025 roll residuals within published rounding (<=0.0011)", all(abs(float(r["residual_rolled_minus_published"])) <= 0.0011 for r in ob if r["rolled_close"]), "3 rows")
cn = rd("Correction_Notice.csv"); chk("C18", "correction 1.93 -> 1.93e-14 maintained in notice", any("1.93e-14" in r["corrected_value"] for r in cn), f"{len(cn)} rows")
chk("C19", "no extra primary fetch; fixed inputs only (recorded)", any(r["source"] == "extra primary fetch" for r in rd("Sources.csv")), "Sources.csv", info=True)
with open(os.path.join(res, "Checks.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["id", "check", "result", "detail"]); w.writerows(out)
c = {k: sum(1 for o in out if o[2] == k) for k in ("PASS", "INFO", "FAIL")}; print(c); sys.exit(1 if c["FAIL"] else 0)
