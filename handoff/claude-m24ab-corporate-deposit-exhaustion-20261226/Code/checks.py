"""M24ab self-checks (not an independent audit).  checks.py RUNS   (from the delivery root, after analyze.py).  Python -I -B."""
import csv, glob, hashlib, math, os, sys
import pandas as pd

R = sys.argv[1]
CASES = list(csv.DictReader(open("Config/Cases.csv", encoding="utf-8")))
END = {v["case"]: int(v["end"]) for v in CASES}
VAR = {v["case"]: v["variant"] for v in CASES}
JOB = {l.split()[0]: l.split()[1:] for l in open("Config/Jobs.txt") if l.strip()}
rd = lambda c, f: pd.read_csv(f"{R}/X_{c}/{f}.csv", low_memory=False)
dat = lambda n: pd.read_csv(f"Data/{n}_M24ab.csv")
out = []


def add(name, ok, detail):
    out.append(dict(check=name, result="PASS" if ok else "FAIL", detail=detail))


h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
for new, old in (("ABREG", "MQ"), ("ABREGF", "MF"), ("ABREGN", "MN"), ("ABREG2", "MQ"), ("ABREG2F", "MF")):
    files = sorted(f for f in os.listdir(f"{R}/X_{old}") if f.endswith(".csv"))
    diff = [f for f in files if not os.path.exists(f"{R}/X_{new}/{f}") or h(f"{R}/X_{old}/{f}") != h(f"{R}/X_{new}/{f}")]
    add(f"C01_off_regression_{new}_vs_{old}", not diff, f"{len(files)} CSV compared, {len(diff)} differ")

n = dat("NFC_Cash_Flows")
add("C02_nfc_cash_flows_explain_deposit_change", n.residual.abs().max() < 1e-6, f"max residual {n.residual.abs().max():.2e}, {n.case.nunique()} cases")
gap = n.sort_values(["case", "year"]).groupby("case").apply(lambda g: (g.dep_open - g.dep_close.shift(1)).abs().max(), include_groups=False).max()
add("C03_nfc_deposit_continuity", gap < 1e-6, f"max gap {gap:.2e}")
a = dat("NFC_Accrual_Decomposition")
add("C04_accrual_decomposition_identity", a.identity_gap.abs().max() < 1e-6, f"max gap {a.identity_gap.abs().max():.2e}")
low = min(rd(c, "Balance_Sheets").query("instrument == 'DEP' and year <= @END[@c]").close_asset.min() for c in END)
add("C05_no_negative_deposit", low > -1e-6, f"min {low:.2e}")

worst = {}
for c, e in END.items():
    L = rd(c, "ledger"); P = rd(c, "repayments"); B = rd(c, "Balance_Sheets")
    d = B[(B.sector == "CLR") & (B.instrument == "DEP")].set_index("year").close_asset
    flow = (L[L.payee == "CLR"].groupby("year").paid.sum().add(P[P.payee == "CLR"].groupby("year").paid.sum(), fill_value=0)
            .sub(L[L.payer == "CLR"].groupby("year").paid.sum(), fill_value=0).sub(P[P.payer == "CLR"].groupby("year").paid.sum(), fill_value=0))
    worst[c] = max(abs(d[y] - d[y - 1] - flow.get(y, 0.0)) for y in range(2028, e + 1) if y in d.index)
add("C06_clearing_deposit_continuity", max(worst.values()) < 1e-6, f"max gap {max(worst.values()):.2e}")

gap = cont = 0.0
for c, e in END.items():
    x = rd(c, "Credit_Annual").set_index("year").loc[2027:e]
    gap = max(gap, (x.equity_close - x.equity_open - x.retention_for_equity - x.net_interest_new + x.provision).abs().max())
    cont = max(cont, (x.equity_open - x.equity_close.shift(1)).abs().max())
add("C07_bank_capital_roll_and_continuity", gap < 1e-8 and cont < 1e-8, f"roll {gap:.2e}; continuity {cont:.2e}")

l = dat("Lineage_ROW_Annual"); k = l[l.lineage_release.notna() & (l.year >= 2027)]
ex1 = (k.lineage_release - k.lineage_clearing_to_row).max(); ex2 = (k.lineage_release - k.lineage_domestic_origin_in).max()
add("C08_lineage_release_within_domestic_origin_cash", ex1 < 1e-8 and ex2 < 1e-8 and k.lineage_release.min() > -1e-12,
    f"{k.case.nunique()} cases; max excess over clearing-to-ROW {ex1:.2e}, over domestic-origin receipts {ex2:.2e}")
r = max(rd(c, "ROW_Capacity").query("year <= @END[@c]").cash_reconciliation_residual.abs().max() for c in END)
add("C09_row_cash_reconciliation", r < 1e-8, f"max {r:.2e}")

t = dat("Claim_Transition")
roll = (t.open + t.new_unpaid - t.repaid - t.close).abs().max()
add("C10_claim_roll_and_no_overpayment", roll < 1e-8 and t.close.min() > -1e-8, f"roll gap {roll:.2e}; min balance {t.close.min():.2e}")
over = dup = 0.0
for c, e in END.items():
    if VAR[c] not in ("KC", "MCG"):
        continue
    P = rd(c, "repayments"); P = P[P.year <= e]
    got = P[P.payee == "CLR"].groupby(["year", "origin_year"]).paid.sum()
    gave = P[P.payer == "CLR"].groupby(["year", "origin_year"]).paid.sum()
    over = max(over, (gave - got.reindex(gave.index).fillna(0.0)).max())
    dup += float(P[P.payer == "CLR"].duplicated(["year", "payee", "item", "origin_year"]).sum())
add("C11_later_recovery_only_from_same_year_collections_no_duplicate", over < 1e-8 and dup == 0, f"max excess {over:.2e}; duplicates {int(dup)}")

o = dat("Clearing_Open_Items")
x = o[o.variant.isin(["Mf", "Df"])]
add("C12_no_promise_without_payer_with_final_removal", x.promised_without_payer.max() < 1e-6, f"max {x.promised_without_payer.max():.2e} (MFf, MNf, DQf)")
x = o[~o.variant.isin(["Mf", "Df"])]; bad = x[x.promised_without_payer > 1e-6]
add("C13_no_promise_without_payer_other_cases", bad.empty, "; ".join(f"{r.case} {r.promised_without_payer:.2f}" for r in bad.itertuples()) or "none")

leak = [c for c, j in JOB.items() if j[0] == "SQ" and any(s.startswith(("SPE_F_", "SPE_N3_", "SPE_SS_COPAY")) for s in j[1:])]
add("C14_no_policy_setting_in_SQ_jobs", not leak, ",".join(leak) or "none")
ab = lambda j: sorted(s for s in j[1:] if not s.startswith(("SPE_ROW_CLR_LINEAGE_DIAG", "SPE_SOLVER_GUARD", "SPE_CLR_CLAIMS", "SPE_BANK_RECV", "SPE_CLR_FINAL")))
bad = [c for p, q in (("Q", "MQ"), ("F", "MF"), ("N", "MN")) for c in ("K" + p, "KC" + p, "KE" + p) if ab(JOB[c]) != ab(JOB[q]) or JOB[c][0] != JOB[q][0]]
add("C15_candidates_differ_from_baseline_only_by_common_switches", not bad, ",".join(bad) or "none")

hits = {}
for c in END:
    logs = glob.glob(f"{R}/X_{c}/job/staged/*/Execution.log")
    hits[c] = sum(open(f, errors="replace").read().count("SOLVER_GUARD") for f in logs) if logs else None
g = {c: v for c, v in hits.items() if JOB[c] and any(s == "SPE_SOLVER_GUARD=FEASIBLE" for s in JOB[c]) and VAR[c] != "MCG"}
add("C16_guard_never_acted_in_K_KC_KE_runs", all(v == 0 for v in g.values()), "; ".join(f"{c}:{v}" for c, v in g.items()))
it = max(int(rd(c, "Cash_Annual").query("year <= @END[@c]").iterations.max()) for c in END)
add("C17_completed_runs_within_iteration_ceiling", it <= 1800, f"max iterations {it}")
add("C18_candidate_and_sensitivity_runs_reach_2055", all(e == 2055 for c, e in END.items() if VAR[c] != "MCG"), "M, K, KC, KE, sensitivities")
add("C19_baseline_plus_original_creditor_claims_30_years", False,
    "still not converged: guard reaches SQ 2053, stops at 2054 (negative import tax in a later re-solve, no feasible trial yet); F, N3 not rerun with guard")

w = csv.writer(open("Results/Checks.csv", "w", newline=""), lineterminator="\n"); w.writerow(["check", "result", "detail"])
for x in out:
    w.writerow(x.values()); print(x["result"], x["check"], x["detail"])
