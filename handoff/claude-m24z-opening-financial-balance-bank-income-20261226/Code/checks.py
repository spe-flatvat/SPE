"""M24z self-checks (not an independent audit).  checks.py RUNS   (from the delivery root).  Python -I -B."""
import csv, hashlib, math, os, sys
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Overlay"))
import NativeClosure

R = sys.argv[1]
CASES = list(csv.DictReader(open("Config/Cases.csv", encoding="utf-8")))
rd = lambda c, f: pd.read_csv(f"{R}/X_{c}/{f}.csv", low_memory=False)
out = []


def add(name, ok, detail):
    out.append(dict(check=name, result="PASS" if ok else "FAIL", detail=detail))


# OFF regression: the patched stage with every new value unset reproduces the M24x run byte for byte
files = sorted(f for f in os.listdir(f"{R}/X_X0Q") if f.endswith(".csv"))
h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
diff = [f for f in files if h(f"{R}/X_X0Q/{f}") != h(f"{R}/X_ZREG/{f}")]
add("C01_off_regression_ZREG_vs_X0Q", not diff, f"{len(files)} CSV compared, {len(diff)} differ")

gap = cont = 0.0
for v in CASES:
    c = rd(v["case"], "Credit_Annual").set_index("year").loc[2027:2055]
    gap = max(gap, (c.equity_close - c.equity_open - c.retention_for_equity - c.net_interest_new + c.provision).abs().max())
    cont = max(cont, (c.equity_open - c.equity_close.shift(1)).abs().max())
add("C02_capital_roll_identity", gap < 1e-8, f"max gap {gap:.2e}")
add("C03_capital_open_equals_prior_close", cont < 1e-8, f"max gap {cont:.2e}")

o = pd.read_csv("Data/Opening_Residual_Decomposition_M24z.csv")
u = o[o["item"] == "unexplained"].amount.abs().max()
add("C04_opening_residual_fully_itemised", u < 1e-6, f"unexplained {u:.2e}")
s = pd.read_csv("Data/Bank_Screen_Residual_M24z.csv").unexplained.abs().max()
add("C05_screen_residual_annual_identity", s < 1e-6, f"max {s:.2e}")

jobs = [l.split() for l in open("Config/Jobs.txt") if l.strip()]
add("C06_no_second_cfc_deduction", all("SPE_BANK_CFC=NET" not in j for j in jobs), f"{len(jobs)} jobs")

# holder check: bank-only screen bonds = bank-held bonds in the sector book plus pension assets bought by the bank
worst = 0.0
for t in ("ZQ", "ZF", "ZN"):
    c = rd(t, "Credit_Annual").set_index("year"); s = rd(t, "Sector_Book")
    b = s[(s.sector == "BANK") & (s.instrument == "BOND")].set_index("year").asset
    bought = c.bonds_close + c.book_adjust - b
    worst = max(worst, abs(bought.loc[2027]))
add("C07_bank_only_bonds_equal_sector_book_2027", worst < 1e-6, f"max gap {worst:.2e}")

# no-payer part: bounded by the bank's unpaid clearing receipts, recomputed from the ledger without the engine function
bad = 0; worst = 0.0
for v in CASES:
    L = rd(v["case"], "ledger")
    for y, g in L.groupby("year"):
        tot = 0.0
        for flag in (False, True):
            d = g[g["item"].str.contains("transfer") == flag]
            promised = d[d.payer == "CLR"].accrued.sum(); owed = d[d.payee == "CLR"].accrued.sum()
            fin = d[(d.payer == "CLR") & (d.payee == "FIN")]
            if promised > owed:
                tot += min((promised - owed) / promised * fin.accrued.sum(), (fin.accrued - fin.paid).sum())
        engine = NativeClosure.no_payer_share(list(g[["year", "payer", "payee", "item", "accrued", "paid"]].itertuples(index=False, name=None)))
        worst = max(worst, abs(engine - tot))
        unpaid = (g[(g.payer == "CLR") & (g.payee == "FIN")].accrued - g[(g.payer == "CLR") & (g.payee == "FIN")].paid).sum()
        bad += not (-1e-9 <= tot <= unpaid + 1e-9)
add("C08_no_payer_bounds_and_second_path", bad == 0 and worst < 1e-8, f"out of bounds {bad}; max path gap {worst:.2e}")

c = pd.read_csv("Data/Clearing_Counterparty_Annual_M24z.csv")
g = c.groupby(["case", "year"])[["paid_out", "received", "old_claims_collected"]].sum()
x = g.paid_out - g.received - g.old_claims_collected          # both groups pooled: old claims are not split the same way
net = x.groupby(level=0).sum().abs().max()
years = sorted({y for (_, y), v in x.items() if abs(v) > 1e-6})
add("C09_clearing_pays_out_what_it_received_over_2027_55", net < 1e-6,
    f"max net {net:.2e}; years with a timing gap {years}; max one-year gap {x.abs().max():.3f}")

# policy separation: the switches read no policy setting; in 2027 (before any difference) they leave every case unchanged
src = open("Overlay/NativeClosure.py").read()
names = sorted({p.split('"')[0] for p in src.split('os.getenv("')[1:]} | set(NativeClosure.FLAGS))
a = pd.read_csv("Data/Annual_Comparison_M24z.csv").set_index(["case", "year"])
num = [k for k in ("nominal_gdp", "real_gdp", "bank_equity", "bank_loans_nfc", "government_debt")]
d = max(abs(a.loc[(f"{v}{s}", 2027), num] - a.loc[(f"X0{s}", 2027), num]).max() for v in ("Z", "ZP") for s in "QFN")
e = max(abs(a.loc[(f"ZE{s}", 2027), num] - a.loc[(f"X0{s}", 2027), num]).max() for s in "QFN")
add("C10_Z_and_ZP_leave_2027_unchanged", d < 1e-8, f"max change {d:.2e}; ZE changes 2027 by {e:.3f} (unpaid government interest of 2027, same rule)")
add("C11_switch_code_reads_no_policy", all("POLICY" not in n for n in names), "; ".join(names))

it = max(rd(v["case"], "Cash_Annual").iterations.max() for v in CASES)
add("C12_converged_within_ceiling", it < 1800, f"max iterations {int(it)}")
n = a.groupby(level=0).size()
add("C13_case_and_year_coverage", len(n) == 12 and (n == 29).all(), f"{len(n)} cases, {int(n.min())}-{int(n.max())} years")

pd.DataFrame(out).to_csv("Results/Checks.csv", index=False, lineterminator="\n")
print(pd.DataFrame(out).to_string(index=False))
