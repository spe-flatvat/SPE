"""M24aa self-checks (not an independent audit).  checks.py RUNS   (from the delivery root).  Python -I -B."""
import csv, hashlib, math, os, sys
import pandas as pd

R = sys.argv[1]
CASES = list(csv.DictReader(open("Config/Cases.csv", encoding="utf-8")))
END = {v["case"]: int(v["end"]) for v in CASES}
rd = lambda c, f: pd.read_csv(f"{R}/X_{c}/{f}.csv", low_memory=False)
out = []


def add(name, ok, detail):
    out.append(dict(check=name, result="PASS" if ok else "FAIL", detail=detail))


h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
for new, old in (("AAREG", "ZQ"), ("AAREGF", "ZF"), ("AAREGN", "ZN")):
    files = sorted(f for f in os.listdir(f"{R}/X_{old}") if f.endswith(".csv"))
    diff = [f for f in files if not os.path.exists(f"{R}/X_{new}/{f}") or h(f"{R}/X_{old}/{f}") != h(f"{R}/X_{new}/{f}")]
    add(f"C01_off_regression_{new}_vs_{old}", not diff, f"{len(files)} CSV compared, {len(diff)} differ")

gap = cont = 0.0
for c, e in END.items():
    x = rd(c, "Credit_Annual").set_index("year").loc[2027:e]
    gap = max(gap, (x.equity_close - x.equity_open - x.retention_for_equity - x.net_interest_new + x.provision).abs().max())
    cont = max(cont, (x.equity_open - x.equity_close.shift(1)).abs().max())
add("C02_bank_capital_roll_identity", gap < 1e-8, f"max gap {gap:.2e}")
add("C03_bank_capital_continuity", cont < 1e-8, f"max gap {cont:.2e}")
s = pd.read_csv("Data/Bank_Screen_Residual_M24aa.csv").unexplained.abs().max()
add("C04_screen_residual_identity", s < 1e-6, f"max unexplained {s:.2e}")

# corrections: government outlay unchanged; rerouted property items fully leave the unidentified payer; reinvestment amounts
worst_g = worst_u = worst_k = 0.0; negative = 0; short = []
for c, e in END.items():
    L = rd(c, "ledger"); L = L[L.year <= e]
    negative += int((L.accrued < -1e-9).sum() + (L.paid < -1e-9).sum())
    if next(v for v in CASES if v["case"] == c)["variant"] == "Z":
        continue
    b = rd(c, "clearing_basis"); b = b[b.year <= e]
    parts = b.groupby(["year", "part"]).amount.sum().unstack().fillna(0.0)
    if "GG_transfer_to_clearing" in parts:
        worst_g = max(worst_g, (parts.GG_transfer_to_clearing + parts.GG_transfer_outlay_identified).abs().max())
        x = L[(L.payer == "UNID") & (L.payee == "GOV") & L["item"].str.endswith("_unidentified_payer")
              & L["item"].str.contains("dividends|quasicorporate|land_rent|investment_income") & (L.year >= 2027)]
        worst_u = max(worst_u, x.accrued.abs().sum())
    if "REINVEST" in parts:
        k = L[(L.payer == "FIN") & (L.payee == "CLR") & (L["item"] == "other_current_transfers_paid")].groupby("year").accrued.sum() / 13.6161
        expect = -(10.3449 + 2.7517 + 1.1036 + 0.6505) * k.reindex(parts.index)
        d = (parts.REINVEST - expect) / expect; worst_k = max(worst_k, d.abs().max())
        if (d.abs() > 1e-6).any():
            short.append(f"{c} {int(d[d.abs() > 1e-6].index.min())}-{int(d[d.abs() > 1e-6].index.max())} short {float((parts.REINVEST - expect)[d.abs() > 1e-6].sum()):.2f}")
add("C05_no_negative_claim_or_payment", negative == 0, f"{negative} rows below zero")
add("C06_government_transfer_outlay_unchanged_in_total", worst_g < 1e-8, f"max gap {worst_g:.2e}")
add("C07_government_property_no_longer_from_unidentified_payer", worst_u < 1e-8, f"remaining {worst_u:.2e}")
add("C08_reinvested_earnings_cut_equals_observed_times_k", worst_k < 1e-6, f"max relative gap {worst_k:.2e}; capped at the available leg: " + ("; ".join(short) or "none"))

r = pd.read_csv("Data/Clearing_Residual_Annual_M24aa.csv")
m = r[r.case.isin([v["case"] for v in CASES if v["variant"] == "M"])]
bad = m[m.promised_without_payer > 1e-6]
add("C09_no_promise_without_payer_in_every_year_M_cases", bad.empty,
    "; ".join(f"{c}: {len(g)} years, sum {g.promised_without_payer.sum():.3f}, max {g.promised_without_payer.max():.3f}" for c, g in bad.groupby("case")) or "none")

# cash: the clearing account's deposit moves only by the ledger and old-claim payments
worst = {}
for c, e in END.items():
    L = rd(c, "ledger"); P = rd(c, "repayments"); B = rd(c, "Balance_Sheets")
    d = B[(B.sector == "CLR") & (B.instrument == "DEP")].set_index("year").close_asset
    flow = (L[L.payee == "CLR"].groupby("year").paid.sum().add(P[P.payee == "CLR"].groupby("year").paid.sum(), fill_value=0)
            .sub(L[L.payer == "CLR"].groupby("year").paid.sum(), fill_value=0).sub(P[P.payer == "CLR"].groupby("year").paid.sum(), fill_value=0))
    years = [y for y in range(2028, e + 1) if y in d.index]
    worst[c] = max(abs(d[y] - d[y - 1] - flow.get(y, 0.0)) for y in years)
add("C10_clearing_deposit_continuity", max(worst.values()) < 1e-6, f"max gap {max(worst.values()):.2e} ({max(worst, key=worst.get)})")
low = min(rd(c, "Balance_Sheets").query("instrument == 'DEP' and year <= @END[@c]").close_asset.min() for c in END)
add("C11_no_negative_deposit", low > -1e-6, f"min {low:.2e}")

t = pd.read_csv("Data/Claim_Transition_M24aa.csv")
roll = (t.open + t.new_unpaid - t.repaid - t.close).abs().max()
add("C12_claim_roll_and_no_overpayment", roll < 1e-8 and t.close.min() > -1e-8, f"roll gap {roll:.2e}; min balance {t.close.min():.2e}")
over = 0.0; extra = 0.0
for v in CASES:
    if v["variant"] != "MC":
        continue
    c, e = v["case"], END[v["case"]]; P = rd(c, "repayments"); P = P[P.year <= e]
    got = P[P.payee == "CLR"].groupby(["year", "origin_year"]).paid.sum()
    gave = P[P.payer == "CLR"].groupby(["year", "origin_year"]).paid.sum()
    over = max(over, (gave - got.reindex(gave.index).fillna(0.0)).max())
    extra += float(P[P.payer == "CLR"].duplicated(["year", "payee", "item", "origin_year"]).sum())
add("C13_later_recovery_paid_on_only_from_same_year_collections", over < 1e-8, f"max excess {over:.2e}")
add("C14_no_duplicate_repayment_line", extra == 0, f"{int(extra)} duplicates")

src = open("Overlay/NativeClearing.py").read()
names = sorted({p.split('"')[0] for p in src.split('os.getenv("')[1:]})
add("C15_switches_read_no_policy_setting", all(n.startswith("SPE_CLR_") for n in names), ",".join(names))

it = max(int(rd(c, "Cash_Annual").query("year <= @END[@c]").iterations.max()) for c in END)
add("C16_completed_runs_within_iteration_ceiling", it <= 1800, f"max iterations {it}")
add("C17_every_requested_case_completed_30_years", False,
    "original-creditor cases stop as non-converged (nonfinite corporate funding input): SQ 2053, F 2051, N3 2048; delivered to 2052/2050/2047")

w = csv.writer(open("Results/Checks.csv", "w", newline=""), lineterminator="\n"); w.writerow(["check", "result", "detail"])
for x in out:
    w.writerow(x.values()); print(x["result"], x["check"], x["detail"])
