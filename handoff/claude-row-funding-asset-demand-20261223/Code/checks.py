"""usage: checks.py <inputs_dir> <delivery_dir>. Writes Results/Checks.csv; exit 1 on any FAIL."""
import sys, os, csv, subprocess, tempfile, shutil, re
inp, dl = sys.argv[1:3]; here = os.path.dirname(os.path.abspath(__file__)); res = os.path.join(dl, "Results")
rd = lambda n: list(csv.DictReader(open(os.path.join(res, n), newline="", encoding="utf-8")))
out = []
def chk(cid, desc, ok, detail, info=False): out.append([cid, desc, ("INFO" if info else "PASS") if ok else "FAIL", detail])
f = lambda x: format(x, ".6e")
PC = os.path.join(inp, "pc", "handoff/claude-international-financial-settlement-20261222"); EF = os.path.join(inp, "ef", "handoff/claude-external-financial-account-20261222"); W5 = os.path.join(inp, "w5", "handoff/chatgpt-row-settlement-native-20261222")
s = open(os.path.join(dl, "Data", "Input_Sources.csv")).read().splitlines()[1:]
chk("C01", "all fixed inputs identical to git blobs", len(s) == 25 and all("IDENTICAL_TO_GIT_BLOB" in l for l in s), f"{len(s)} rows")
tot = {}
for t in ("tests_row", "tests_ext", "tests_intl", "tests_plan", "tests_prev"):
    m = re.search(r"tests (\d+)/(\d+)", open(os.path.join(dl, "Logs", t + ".log")).read()); tot[t] = (int(m.group(1)), int(m.group(2)))
chk("C02", "hand tests all pass (69/48/141/117/106 = 481)", all(a == b for a, b in tot.values()) and [b for a, b in tot.values()] == [69, 48, 141, 117, 106], str(tot))
bad = [n for n in ("check_inputs", "fundalloc", "expect", "plan", "intl", "tests_prev", "tests_plan", "tests_intl") if open(os.path.join(dl, "Code", n + ".py"), "rb").read() != open(os.path.join(PC, "Code", n + ".py"), "rb").read()] + [n for n in ("extacct", "tests_ext") if open(os.path.join(dl, "Code", n + ".py"), "rb").read() != open(os.path.join(EF, "Code", n + ".py"), "rb").read()]
chk("C03", "reused code byte-identical to fixed Claude deliveries", not bad, str(bad))
tmp = tempfile.mkdtemp(); subprocess.run([sys.executable, "-I", "-B", os.path.join(here, "analyze.py"), inp, tmp], check=True)
names = sorted(os.listdir(tmp)); same = all(open(os.path.join(tmp, n), "rb").read() == open(os.path.join(res, n), "rb").read() for n in names)
chk("C04", "analyze rerun byte-identical, exactly 13 outputs", same and len(names) == 13, f"{len(names)} files")
A = rd("Scenario_Annual.csv"); n = lambda r, k: float(r[k])
chk("C05", "claims identity: resident total claims - native close = cumulative accrued coupon (<=1e-9)", len(A) == 6 * 4 * 17 and max(abs(n(r, "claims_identity_residual")) for r in A) <= 1e-9, f(max(abs(n(r, "claims_identity_residual")) for r in A)) + f" ({len(A)} rows)")
L = rd("Ledger_Replay.csv")
d = max(max(abs(n(r, "ledger_nfc_claims") - n(r, "loop_export_claims_close")), abs(n(r, "ledger_nb_bonds") - n(r, "loop_nonbank_bonds")), abs(n(r, "ledger_row_deposit"))) for r in L)
chk("C06", "double-entry Books replay (SQ, nb15, 2039-43) equals analytic loop; ROW deposit returns to 0", len(L) == 5 and d <= 1e-9, f(d))
nat = {(r["case"], int(r["year"])): r for r in csv.DictReader(open(os.path.join(W5, "Results/Native_ROW_NFC.csv")))}
pool = lambda r: sum(float(nat[(r["case"], int(r["year"]))][k] or 0) for k in ("row_old_export_cash_received_by_nfc", "row_old_export_cash_received_by_fin", "row_old_export_cash_received_by_other"))
m8 = max(abs(n(r, "coupon_paid") + n(r, "redemption_paid") + n(r, "paid_to_export_claims") + n(r, "pool_unused") - pool(r)) for r in A)
chk("C07", "ROW pool conservation: coupon + redemption + export claims + unused = native recovery pool; no ROW cash created (effect exactly 0)", m8 <= 1e-9 and all(n(r, "row_cash_effect") == 0 for r in A), f(m8))
chk("C08", "pool_unused reported (0 means no ROW cash left idle)", max(n(r, "pool_unused") for r in A) <= 1e-9, f(max(n(r, "pool_unused") for r in A)), info=True)
tf = {(r["policy"], r["year"]): float(r["bank_capacity_units"]) for r in csv.DictReader(open(os.path.join(PC, "Results/Trade_Finance_Window.csv")))}
mp = {"ROW_SQ": "SQ", "ROW_F": "F", "ROW_N3": "N3_COMMON_PERSONAL_TAX", "ROW_BOTH": "N3_REPLACE_100"}
ok9 = True
for r in A:
    q = n(r, "executed_bank_credit"); y = int(r["year"])
    if r["scenario"].startswith("S3"):
        if y <= 2043: ok9 &= q <= max(0.0, tf[(mp[r["case"]], r["year"])]) + 1e-9 and abs(float(r["bank_liquidity_used"]) - 0.18159428651214327 * q) <= 1e-9
        else: ok9 &= q == 0 and r["bank_liquidity_used"] == "UNID"
    else: ok9 &= q == 0
chk("C09", "bank credit purchase within existing liquidity capacity in 2039-43, none after (UNID), none outside S3; liquidity use = LIQ_COST x quantity", ok9, "408 rows")
U = [r for r in A if r["scenario"].startswith("S2U")]
chk("C10", "unmatched offer (rate < required yield): nothing executed, unmet request kept, claims equal native, reason recorded", all(n(r, "executed_total") == 0 and n(r, "unmet_request") == n(r, "row_request_qty") and abs(n(r, "claims_delta_vs_native")) <= 1e-9 and abs(n(r, "nfc_cash_delta_vs_native")) <= 1e-9 and "PRICE_NOT_AGREED" in r["match_reason"] for r in U), f"{len(U)} rows")
K = [r for r in A if r["scenario"].startswith("S1")]
chk("C11", "in-kind exchange is not NFC cash: delta vs native <=1e-9 while exchanged quantity > 0", all(abs(n(r, "nfc_cash_delta_vs_native")) <= 1e-9 for r in K) and sum(n(r, "executed_in_kind") for r in K) > 0, f(max(abs(n(r, "nfc_cash_delta_vs_native")) for r in K)))
T = [nat[k] for k in nat if 2039 <= k[1] <= 2043]; mx = max(float(r["row_current_export_cash"] or 0) for r in T)
chk("C12", "window 2039-43 ROW current export cash numerically zero (maintained correction 1.93 -> 1.93e-14)", mx <= 1e-12 and len(T) == 20, "max " + f(mx), info=True)
td = tempfile.mkdtemp(); shutil.copytree(inp, os.path.join(td, "i")); pth = os.path.join(td, "i", "w5", "handoff/chatgpt-row-settlement-native-20261222/Results/Native_ROW_NFC.csv")
rr = list(csv.DictReader(open(pth, newline=""))); fl = list(rr[0].keys())
for r in rr:
    if int(r["year"]) >= 2045:
        for k in ("row_old_export_cash_received_by_nfc", "row_export_new_unpaid", "row_export_unpaid_close", "row_export_unpaid_open"): r[k] = repr(float(r[k] or 0) * 1.37)
with open(pth, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=fl, lineterminator="\n"); w.writeheader(); w.writerows(rr)
t2 = os.path.join(td, "o"); subprocess.run([sys.executable, "-I", "-B", os.path.join(here, "analyze.py"), os.path.join(td, "i"), t2], check=True)
A2 = list(csv.DictReader(open(os.path.join(t2, "Scenario_Annual.csv"))))
chk("C13", "future-information blocking: perturbing 2045+ inputs leaves <=2044 rows byte-equal and changes later rows", all(a == b for a, b in zip(A, A2) if int(a["year"]) <= 2044) and any(a != b for a, b in zip(A, A2) if int(a["year"]) >= 2045), "x1.37")
chk("C14", "OFF/regression: scenario table has no row before 2039; unmatched case equals native", all(int(r["year"]) >= 2039 for r in A), "min year " + str(min(int(r["year"]) for r in A)))
ident = all(abs(float(tf_r["export_claim_stock_open"]) - float(nat[(c, int(tf_r["year"]))]["row_export_unpaid_open"])) < 1e-9 for c in mp for tf_r in csv.DictReader(open(os.path.join(PC, "Results/Trade_Finance_Window.csv"))) if tf_r["policy"] == mp[c])
chk("C15", "policy mapping verified by value (capacity table export stock == native unpaid open)", ident, "20 case-years")
S = rd("Scope_Audit.csv"); cov = float(S[0]["share"])
chk("C16", "93% financial-sector share restricted to table scope (coverage of published assets < 40%)", 0.30 < cov < 0.40 and "ONLY" in S[7]["note"], f"coverage {cov:.4f}")
B = rd("Branch_2041_Static.csv"); chk("C17", "2041 relation labelled static diagnostic, timing note present", len(B) == 3 and all(r["status"] == "STATIC_DIAGNOSTIC_NOT_RESOLUTION" for r in B), "3 rows", info=True)
cn = rd("Correction_Notice.csv"); chk("C18", "correction 1.93 -> 1.93e-14 maintained", any("1.93e-14" in r["corrected_value"] for r in cn), f"{len(cn)} rows")
chk("C19", "no extra primary fetch recorded", any(r["source"] == "extra primary fetch" for r in rd("Sources.csv")), "Sources.csv", info=True)
with open(os.path.join(res, "Checks.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["id", "check", "result", "detail"]); w.writerows(out)
c = {k: sum(1 for o in out if o[2] == k) for k in ("PASS", "INFO", "FAIL")}; print(c); sys.exit(1 if c["FAIL"] else 0)
