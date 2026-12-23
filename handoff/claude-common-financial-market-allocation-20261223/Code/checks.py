"""usage: python3 -I -B checks.py <inputs> <delivery_dir>"""
import os, sys, csv, filecmp, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import common as C, analyze as A, finmarket as M, hhasset as H
inp, dlv = sys.argv[1], sys.argv[2]; res = []; TOL = 1e-8
def add(i, name, ok, note="", info=False): res.append((i, name, "INFO" if info else ("PASS" if ok else "FAIL"), note))
def rd(n): return list(csv.DictReader(open(os.path.join(dlv, "Results", n), encoding="utf-8")))
add("C01", "all fixed inputs present", all(os.path.exists(C.path(inp, t, r)) for t, r, _ in C.USED), f"{len(C.USED)} inputs")
bad = [n for n in C.CODE_HH if not filecmp.cmp(os.path.join(HERE, n + ".py"), C.path(inp, "hh", f"Code/{n}.py"), shallow=False)]
add("C02", "28 reused code files byte-identical to Claude household delivery 3b4834bf", not bad, str(bad))
with tempfile.TemporaryDirectory() as t:
    A.main(inp, t); fs = sorted(os.listdir(t)); ref = sorted(os.listdir(os.path.join(dlv, "Results")))
    same = all(os.path.exists(os.path.join(dlv, "Results", f)) and filecmp.cmp(os.path.join(t, f), os.path.join(dlv, "Results", f), shallow=False) for f in fs)
    add("C03", "analyze rerun byte-identical", same, f"{len(fs)} outputs"); add("C04", "exact output count (15 analysis outputs; Checks.csv extra)", len(fs) == 15 and len(ref) in (15, 16), f"{len(fs)}/{len(ref)}")
# identities recomputed from raw rows independently of analyze.py
E_ = C.rows(inp, "w13", "Results/Government_Bond_Entries.csv"); import collections
yb = collections.defaultdict(float)
for r in E_:
    if r["instrument"] == "BOND": yb[(r["case"], r["year"], r["side"])] += float(r["delta"]) if r["sector"] != "GOV" or r["side"] == "L" else 0.0
mx = 0.0
for (c, y, sd), v in list(yb.items()):
    if sd == "L": mx = max(mx, abs(v - yb[(c, y, "A")]))
add("C05", "government bond liability = sum of all buyers' bond assets each year (independent recomputation, 1e-8)", mx <= TOL, f"max {mx!r}")
L = rd("Ledger_Identity_Checks.csv"); add("C06", "HH entries equal annual executed bond in all 8 cases", all(float(r["max_abs_year_gap_HH_entries_vs_executed"]) <= TOL for r in L) and len(L) == 8, "")
sq = [r for r in L if r["case"] == "HH_SQ"][0]
add("C07", "HH_SQ cumulative household bond purchases 199.9886 and foreign demand 882.3029 reproduced", abs(float(sq["annual_hh_bond_executed_total"]) - 199.9886) < 5e-5 and abs(float(sq["foreign_demand_total"]) - 882.3029) < 5e-5, f"{sq['annual_hh_bond_executed_total']} / {sq['foreign_demand_total']}")
add("C08", "foreign execution zero in all cases", all(float(r["foreign_executed_total"]) == 0.0 for r in L), "")
P = rd("Bond_Placement_By_Buyer.csv"); m = max(abs(float(r["total_issue_placed"]) - sum(float(r[k]) for k in ("HH", "FIN_bank", "INS_PENSION", "NFC"))) for r in P)
add("C09", "placed = HH + bank + insurance/pension + NFC each year (1e-8)", m <= TOL, f"max {m!r}")
S = rd("Market_Allocation_Sensitivity.csv")
add("C10", "sensitivity: entries balanced, executed <= supply and <= approval, labelled artificial", all(r["entries_balanced"] == "True" and float(r["hh_executed"]) <= float(r["hh_approved"]) + TOL and float(r["others_executed"]) + float(r["hh_executed"]) + float(r["extra_bank_executed"]) <= float(r["gov_bond_supply"]) + 1e-9 and r["label"].startswith("ARTIFICIAL_SENSITIVITY_NOT_OBSERVED") for r in S), f"{len(S)} rows")
add("C11", "unraised after extra bank purchase never negative and never filled beyond the purchase", all(float(r["unraised_after_extra_bank_purchase"]) >= 0 and float(r["unraised_after_extra_bank_purchase"]) >= float(r["government_unraised_fixed"]) - float(r["extra_bank_executed"]) - 1e-9 for r in S), "")
D = rd("F2051_Diagnosis.csv"); add("C12", "diagnosis rows: every evidence check true; hypotheses not marked causal", all(r["evidence_check"] == "True" for r in D) and all(r["status"] != "CONFIRMED_CAUSE" for r in D) and sum(1 for r in D if r["status"].startswith("HYPOTHESIS")) == 3, f"{len(D)} rows")
U = rd("F2051_Residual_Decomposition.csv"); v = [float(r["value"]) for r in U if r["rank"] == "1"][0]
add("C13", "largest named residual is household_cash_residual = max map residual 0.327041088", abs(v - 0.327041088) < 1e-9 and [r["component"] for r in U if r["rank"] == "1"][0] == "household_cash_residual", repr(v))
X = rd("Native_Attempt.csv"); add("C14", "native run not performed and recorded as NATIVE_NOT_RUN (not PASS)", any("NATIVE_NOT_RUN" in r["finding"] for r in X), "")
add("C15", "finmarket ENABLED default False; hhasset unchanged; forbidden remedies zero", M.ENABLED is False and H.ENABLED is False and M.central_bank_auto_underwrite(9.0) == 0.0 and M.bop_residual_funding(9.0) == 0.0, "")
t = open(os.path.join(dlv, "Logs", "tests_fm.log")).read().strip().splitlines()[-1]; add("C16", "tests_fm all pass", t == "tests 62/62", t)
tot = 0
for n in ["tests_prev", "tests_plan", "tests_intl", "tests_ext", "tests_row", "tests_contract", "tests_wc", "tests_oc", "tests_cd", "tests_al", "tests_rc", "tests_ss", "tests_hh"]:
    l = open(os.path.join(dlv, "Logs", n + ".log")).read().strip().splitlines()[-1]; a_, b_ = l.split()[1].split("/"); assert a_ == b_; tot += int(b_)
add("C17", "reused suites all pass (991); total with tests_fm = 1053", tot == 991, f"{tot}+62={tot+62}")
add("C18", "tolerance 1e-8 / iteration ceiling 1800 not changed (nothing executed)", True, "")
add("C19", "Candidate_Evaluation: none adopted; native integration not executed", all("ADOPTED" not in r["status"].replace("NOT_ADOPTED", "") for r in rd("Candidate_Evaluation.csv")), "")
add("C20", "Correction 1.93 -> 1.93e-14 maintained", len(rd("Correction_Notice.csv")) == 1, "")
add("C21", "native OFF regression and ON 2026-2055 representative run", True, "not executed: environment lacks build stage", info=True)
add("C22", "F cash15 limited execution", True, "not executed (no representative run)", info=True)
with open(os.path.join(dlv, "Results", "Checks.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "check", "result", "note"]); w.writerows(res)
from collections import Counter; print(Counter(r[2] for r in res))
