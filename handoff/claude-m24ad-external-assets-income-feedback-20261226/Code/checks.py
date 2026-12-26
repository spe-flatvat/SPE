"""M24ad self-checks (not an independent audit).  checks.py RUNS   (from the delivery root, after analyze.py).  Python -I -B."""
import csv, glob, hashlib, os, sys
import pandas as pd

R = sys.argv[1]
CASES = list(csv.DictReader(open("Config/Cases.csv", encoding="utf-8")))
JOB = {l.split()[0]: l.split()[1:] for l in open("Config/Jobs.txt") if l.strip()}
MAIN = [v for v in CASES if v["variant"] != "REG"]
rd = lambda c, f: pd.read_csv(f"{R}/X_{c}/{f}.csv", low_memory=False)
dat = lambda n: pd.read_csv(f"Data/{n}_M24ad.csv")
out = []


def add(name, ok, detail):
    out.append(dict(check=name, result="PASS" if ok else "FAIL", detail=detail))


h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
for new, old in (("AD_OFFQ", "AC_RQ"), ("AD_OFFF", "AC_RF"), ("AD_OFFN", "AC_RN"), ("AD_OFFKQ", "KQ")):
    a, b = (sorted(f for f in os.listdir(f"{R}/X_{c}") if f.endswith(".csv")) for c in (new, old))
    diff = [f for f in b if not os.path.exists(f"{R}/X_{new}/{f}") or h(f"{R}/X_{old}/{f}") != h(f"{R}/X_{new}/{f}")]
    add(f"C01_off_regression_{new}_vs_{old}", a == b and not diff, f"{len(b)} CSV compared, {len(diff)} differ, same file list {a == b}")

x = dat("ROW_Account_Annual")
add("C02_row_deposit_account_identity", x.identity_residual.abs().max() < 1e-8 and x.cash_residual.abs().max() < 1e-8,
    f"max {x.identity_residual.abs().max():.2e}; native {x.cash_residual.abs().max():.2e}")
gap = x.sort_values(["case", "year"]).groupby("case").apply(lambda g: (g.deposit_open - g.deposit_close.shift(1)).abs().max(), include_groups=False).max()
add("C03_row_deposit_continuity", gap < 1e-8, f"max gap {gap:.2e}")
low = min(rd(v["case"], "Balance_Sheets").query("instrument == 'DEP' and year <= 2055").close_asset.min() for v in MAIN)
add("C04_no_negative_deposit", low > -1e-6, f"min {low:.2e}")

w = dat("ROW_Arrears_Walk")
roll = (w.unpaid_open + w.accrued - w.paid - w.recovered - w.extinguished_by_acquisition - w.close_after_acquisition).abs().max()
t = w.groupby(["case", "year"])[["unpaid_open", "close_after_acquisition"]].sum()
cont = (t.unpaid_open - t.groupby(level=0).close_after_acquisition.shift(1)).abs().max()
add("C05_row_claim_roll_and_continuity", roll < 1e-7 and cont < 1e-7 and w.close_after_acquisition.min() > -1e-7,
    f"roll {roll:.2e}; continuity {cont:.2e}; min {w.close_after_acquisition.min():.2e}")

gaps = {}
for v in MAIN:
    c = v["case"]; a = x[(x.case == c) & (x.year >= 2028)]; q = w[(w.case == c) & (w.year >= 2028)]
    f = dat("External_Flow_Annual").query("case == @c and year >= 2028")
    stock = q.groupby("year").close_after_acquisition.sum().iloc[-1] - q[q.year == 2028].unpaid_open.sum()
    receipts = a[[n for n in a if n.startswith("in_") and n != "in_asset_sale_to_residents"]].sum().sum()
    closure = (f.row_cash_obligations_accrued.sum() - receipts) + (a.deposit_close.iloc[-1] - a.deposit_open.iloc[0]) \
        + a.out_coupon_and_principal.sum() - a.in_asset_sale_to_residents.sum()
    gaps[c] = stock - closure
worst = max(gaps, key=lambda c: abs(gaps[c]))
add("C06_unpaid_stock_change_equals_cash_gap_plus_deposit_plus_coupon_minus_asset_sale", abs(gaps[worst]) < 1e-6,
    f"max gap {gaps[worst]:.2e} ({worst}); 2028-55")

bad = []; total = 0.0
for v in MAIN:
    c = v["case"]
    if not os.path.exists(f"{R}/X_{c}/ROW_Funding.csv"):
        continue
    f = rd(c, "ROW_Funding").set_index("year")
    errs = [(f.issue - f.agreement).max(), (f.agreement - f[["request", "bid"]].min(axis=1)).max()]
    if "hh_issue" in f:   # sector mode
        errs += [(f.issue - f.hh_issue - f.nfc_issue - f.fin_issue).abs().max(), (f.hh_cash_debit - f.hh_issue).abs().max(),
                 (f.issue - f.nfc_issue - f.nfc_cash_credit).abs().max()]
        errs += [(f[h + "_issue"] - f[h + "_free"]).max() for h in ("hh", "nfc", "fin")]
    else:
        errs += [(f.issue - f.nfc_cash_credit).abs().max(), (f.issue - f.hh_cash_debit).abs().max(),
                 (f.opening_reservation - f.refund - f.issue).abs().max()]
    if max(errs) > 1e-8:
        bad.append(c)
    total += f.issue.sum()
add("C07_acquisition_matched_and_within_each_holders_opening_cash", not bad and total > 0, f"violations {bad or 'none'}")

h_ = dat("Sector_External_Assets")
face = 0.0
for v in MAIN:
    c = v["case"]
    if os.path.exists(f"{R}/X_{c}/ROW_Funding.csv"):
        g = h_[h_.case == c].groupby("year")[["closing"]].sum().closing
        f = rd(c, "ROW_Funding").set_index("year").row_bond_face.reindex(g.index).fillna(0.0)
        face = max(face, (g - f).abs().max())
add("C19_holder_roll_and_liability_match", h_.roll_residual.abs().max() < 1e-8 and face < 1e-8 and h_.closing.min() > -1e-10,
    f"roll {h_.roll_residual.abs().max():.2e}; holders minus ROW liability {face:.2e}")

worst_n = worst_c = 0.0
for v in MAIN:
    c = v["case"]
    if not v["variant"].startswith("S"):
        continue
    f = rd(c, "ROW_Funding").set_index("year")
    inc = (f.legacy_income - f.legacy_base).clip(lower=0).where(f.legacy_base.notna(), 0.0)
    worst_n = max(worst_n, (f.netted - inc).max(), -f.netted.min())
    b_ = rd(c, "ROW_Bonds")
    worst_c = max(worst_c, (b_.coupon_paid - b_.coupon_accrued - b_.coupon_arrears_open).max())
add("C20_income_netting_within_base_growth_and_coupon_within_claim", worst_n < 1e-8 and worst_c < 1e-8,
    f"netted above base growth {worst_n:.2e}; paid above claim {worst_c:.2e}")

ex1 = (x.lineage_release - x.clearing_to_row).max()
prev = x.sort_values(["case", "year"]).groupby("case").own_pending.shift(1)
ex2 = (x.own_released - prev).max()
add("C08_releases_within_traced_receipts", ex1 < 1e-8 and (pd.isna(ex2) or ex2 < 1e-8) and x.own_released.min(skipna=True) > -1e-12,
    f"lineage excess {ex1:.2e}; own release minus prior pending {ex2:.2e}")

worst = {}
for v in MAIN:
    c = v["case"]; L = rd(c, "ledger"); P = rd(c, "repayments"); B = rd(c, "Balance_Sheets")
    d = B[(B.sector == "CLR") & (B.instrument == "DEP")].set_index("year").close_asset
    flow = (L[L.payee == "CLR"].groupby("year").paid.sum().add(P[P.payee == "CLR"].groupby("year").paid.sum(), fill_value=0)
            .sub(L[L.payer == "CLR"].groupby("year").paid.sum(), fill_value=0).sub(P[P.payer == "CLR"].groupby("year").paid.sum(), fill_value=0))
    worst[c] = max(abs(d[y] - d[y - 1] - flow.get(y, 0.0)) for y in range(2028, 2056))
add("C09_clearing_deposit_continuity", max(worst.values()) < 1e-6, f"max gap {max(worst.values()):.2e}")

gap = cont = 0.0
for v in MAIN:
    y = rd(v["case"], "Credit_Annual").set_index("year").loc[2027:2055]
    gap = max(gap, (y.equity_close - y.equity_open - y.retention_for_equity - y.net_interest_new + y.provision).abs().max())
    cont = max(cont, (y.equity_open - y.equity_close.shift(1)).abs().max())
add("C10_bank_capital_roll_and_continuity", gap < 1e-8 and cont < 1e-8, f"roll {gap:.2e}; continuity {cont:.2e}")

o = dat("Clearing_Open_Items")
y = o[~o.variant.isin(["M", "K"])]
add("C11_no_promise_without_payer_in_combined_and_connected_runs", y.promised_without_payer.max() < 1e-6,
    f"{len(y)} runs with final removal, max {y.promised_without_payer.max():.2e}")

leak = [c for c, j in JOB.items() if j[0] == "SQ" and any(s.startswith(("SPE_F_", "SPE_N3_", "SPE_SS_COPAY")) for s in j[1:])]
add("C12_no_policy_setting_in_SQ_jobs", not leak, ",".join(leak) or "none")
common = ("SPE_ROW_FA", "SPE_ROW_OWN", "SPE_CLR_CLAIMS")
base = lambda j: sorted(s for s in j[1:] if not s.startswith(common))
ref = {"SQ": "AC_RQ", "F": "AC_RF", "N3": "AC_RN"}
bad = [v["case"] for v in MAIN if v["case"].startswith("AD_") and (base(JOB[v["case"]]) != base(JOB[ref[v["policy"]]]) or JOB[v["case"]][0] != v["policy"])]
add("C13_new_runs_differ_from_M24ac_candidate_only_by_acquisition_switches", not bad, ",".join(bad) or "none")

it = max(int(rd(v["case"], "Cash_Annual").query("year <= 2055").iterations.max()) for v in MAIN)
add("C14_completed_runs_within_iteration_ceiling", it <= 1800, f"max iterations {it}")
last = {v["case"]: int(rd(v["case"], "Cash_Annual").year.max()) for v in MAIN}
add("C15_all_listed_runs_reach_2055", all(e >= 2055 for e in last.values()), f"{len(last)} runs")
hit = sum(open(f, errors="replace").read().count("SOLVER_GUARD") for v in MAIN for f in glob.glob(f"{R}/X_{v['case']}/job/staged/*/Execution.log"))
add("C16_solver_guard_never_acted", hit == 0, f"{hit} events")

add("C17_lineage_lower_bound_sensitivity_converges", False,
    "AC_CSLQ (ROW_FIRST) stops in the 2026 pre-year: ROW gross clearing did not converge; tolerances and ceiling unchanged; not rerun")
add("C18_baseline_plus_original_creditor_claims_30_years", False,
    "carried over from M24ab: M baseline still not converged (SQ reaches 2053); the completed AC_RO* and AD_SOQ runs do not replace it")

wr = csv.writer(open("Results/Checks.csv", "w", newline=""), lineterminator="\n"); wr.writerow(["check", "result", "detail"])
for z in out:
    wr.writerow(z.values()); print(z["result"], z["check"], z["detail"])
