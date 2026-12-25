"""M24o checks of Logs/Expectations.md items 2-7; appends to Results/Checks.csv.  checks_m24o.py RUNS  (from the delivery root, after analyze.py)."""
import csv, os, sys
import pandas as pd
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import Y, rd, cases
R = sys.argv[1]; new, old, ALL = cases(); TOL = 1e-8; PAIR = 394.859
out = []
def raw(c):
    """Central-bank quantities from the raw run files (full precision)."""
    k = rd(R, c, "Credit_Annual").set_index("year").reindex(Y); sb = rd(R, c, "Sector_Book"); boj = rd(R, c, "BOJ_Annual").set_index("year").reindex(Y)
    def book(sec, ins, side="asset"):
        return sb[(sb.sector == sec) & (sb.instrument == ins)].set_index("year")[side].reindex(Y).fillna(0.0)
    opt = lambda n: k[n].fillna(0.0) if n in k else pd.Series(0.0, index=Y)
    return pd.DataFrame(dict(shortage=opt("cb_need"), eligible_demand=opt("cb_eligible_demand"), loan_open=opt("cb_loan_open"), loan_repaid=opt("cb_repaid"),
        loan_drawn=opt("cb_draw"), loan_close=opt("cb_loan_close"), interest_paid_by_bank=opt("cb_interest"), collateral_capacity=opt("cb_collateral_capacity"),
        bonds_bought=opt("cb_bought"), boj_bonds=book("BOJ", "BOND"), boj_loans=book("BOJ", "BOJLOAN"), boj_reserves_liability=book("BOJ", "RESERVES", "liability"),
        bank_bonds=book("BANK", "BOND"), bank_reserves_book=book("BANK", "RESERVES"), bank_loan_from_boj=book("BANK", "BOJLOAN", "liability"),
        boj_pretax=boj.pretax, boj_coupon_accrued=boj.coupon_accrued, boj_reserve_interest_accrued=boj.interest_accrued), index=Y)
def chk(i, d, ok, v, n=""): out.append([i, d, "PASS" if ok else "FAIL", v, n])
B = pd.read_csv("Data/Bank_Funds_Tracking_M24o.csv")
fixed = [c for c, v in new.items() if v["profile"] == "NEW"]
ops = [c for c in fixed if "SPE_CB_FACILITY=ON" in new[c]["switches"] or "SPE_CB_PURCHASE=ON" in new[c]["switches"]]
e = z = 0.0
for c in fixed:
    k = rd(R, c, "Credit_Annual").set_index("year"); r = rd(R, c, "Bank_Reserve_Entries")
    cbo = r[r.evidence == "DIAGNOSTIC_CENTRAL_BANK_OPERATION"].groupby("year").signed_proxy_flow.sum().reindex(k.index).fillna(0.0)
    e = max(e, float((k.reserves_close - k.reserves_open_proxy - cbo + k.reserve_leak_memo).abs().max()))
    z = max(z, float(r[(r.evidence != "DIAGNOSTIC_CENTRAL_BANK_OPERATION") & (r.phase != "DIAGNOSTIC")].signed_proxy_flow.abs().max()))   # DIAGNOSTIC rows = the leak itself
chk("M2", "corrected rule: reserve change = central-bank operations - leak; no other reserve row", e <= TOL and z <= TOL, f"{len(fixed)} runs, {e:.1e}, other rows {z:.1e}")
s = dict(loan=0.0, roll=0.0, tot=0.0, proxy=0.0, buy=0.0)
for c in fixed:
    t = raw(c)
    memo = rd(R, c, "Sector_Book"); memo = memo[(memo.sector == "BOJ") & (memo.instrument == "FACILITY_INTEREST")].set_index("year").liability.reindex(Y).fillna(0.0)
    s["loan"] = max(s["loan"], float((t.boj_loans - t.bank_loan_from_boj).abs().max()), float((t.boj_loans - t.loan_close).abs().max()))
    s["roll"] = max(s["roll"], float((t.boj_reserves_liability - PAIR - t.boj_loans - (t.boj_bonds - PAIR) + memo).abs().max()))
    s["tot"] = max(s["tot"], float((t.boj_reserves_liability - t.bank_reserves_book).abs().max()))
    k = rd(R, c, "Credit_Annual").set_index("year").reindex(Y)
    proxy = k.reserves_close - k.reserves_open_proxy.iloc[0] + k.reserve_leak_memo.cumsum()
    s["proxy"] = max(s["proxy"], float((proxy - (t.bank_reserves_book - PAIR)).abs().max()))
    s["buy"] = max(s["buy"], float((t.boj_bonds - PAIR - t.bonds_bought.cumsum()).abs().max()))
chk("M3", "symmetric books: loan asset = bank liability; BOJ reserves = opening + loans + purchases - interest; = bank reserves; proxy moves with the book", max(s.values()) <= TOL,
    ", ".join(f"{k} {v:.1e}" for k, v in s.items()))
m = 0.0
for c in fixed:
    t = raw(c)
    m = max(m, float((t.boj_pretax - (t.boj_coupon_accrued + t.interest_paid_by_bank - t.boj_reserve_interest_accrued)).abs().max()))
chk("M3b", "central-bank pretax = coupon + loan interest - reserve interest", m <= TOL, f"{m:.1e}")
a = b = d = 0.0
for c in ops:
    t = raw(c); k = rd(R, c, "Credit_Annual").set_index("year").reindex(Y); g = rd(R, c, "Government_Market").set_index("year").reindex(Y)
    supplied = t.loan_drawn + t.bonds_bought
    a = max(a, float((supplied - t.shortage).max()), float(supplied[t.shortage <= 0].abs().max() if (t.shortage <= 0).any() else 0.0))
    b = max(b, float((t.eligible_demand - (k.demand_hh + k.demand_nfc + g.fin_order)).max()))
chk("M4", "supply <= shortage, 0 without shortage; eligible demand <= loan requests + bond order", a <= TOL and b <= TOL, f"{len(ops)} runs, above shortage {a:.1e}, above demand {b:.1e}")
loan = [c for c in ops if "SPE_CB_FACILITY=ON" in new[c]["switches"]]
a = b = d = 0.0
for c in loan:
    t = raw(c)
    a = max(a, float((t.loan_close - t.collateral_capacity).max())); b = max(b, float((t.loan_repaid - t.loan_close.shift(1).fillna(0.0)).abs().max()))
    d = max(d, float((t.interest_paid_by_bank - 0.015 * t.loan_open).abs().max()))
chk("M5", "loan <= collateral value; repaid in full next year; interest = 1.5% of the loan", max(a, b, d) <= TOL, f"{len(loan)} runs, over collateral {max(a, 0):.1e}, repayment {b:.1e}, interest {d:.1e}")
buy = [c for c in ops if c not in loan]
a = b = u = 0.0
for c in buy:
    t = raw(c); g = rd(R, c, "Government_Market")
    a = max(a, float(t.bonds_bought.max() - 24.0)); b = max(b, float((t.bonds_bought - t.bank_bonds.shift(1).fillna(663.3775035570002)).max())); u = max(u, float(g.boj_underwriting.abs().max()))
chk("M6", "purchase <= 24 a year and <= bank holdings; no primary underwriting", a <= TOL and u <= TOL, f"{len(buy)} runs, over cap {max(a, 0):.1e}, underwriting {u:.1e}")
d = B[B.case.isin(fixed)]
big = d[d.deposit_unexplained.abs() > 1e-6][["case", "year", "deposit_unexplained"]]
big.to_csv("Results/Deposit_Unexplained.csv", index=False, float_format="%.8g")
out.append(["M7", "(record) deposit change left unexplained after adding the central-bank payment to the government", "RECORD", f"{len(big)} case-years above 1e-6, max {d.deposit_unexplained.abs().max():.3g}", "Results/Deposit_Unexplained.csv"])
# outlook (not pass/fail)
base = pd.concat([raw(c) for c in ("PBXQ", "PBXF", "PBXN", "PIYQ")]); h = B[B.case.isin(["PBXQ", "PBXF", "PBXN", "PIYQ"])].groupby("case").liquidity_headroom_close.min()
out.append(["O1", "(outlook) corrected rule: no shortage through 2055, the operation never runs", "HIT" if h.min() >= -TOL and float((base.loan_drawn + base.bonds_bought).abs().max()) == 0 else "MISS",
            f"minimum headroom {h.min():.1f}, supplied {float((base.loan_drawn + base.bonds_bought).sum()):.3g}", ""])
# the idle candidate must leave every result unchanged
diff = []; n = 0
for f in sorted(os.listdir(f"{R}/X_PBXQ")):
    if not f.endswith(".csv"): continue
    x = pd.read_csv(f"{R}/X_PBXQ/{f}", low_memory=False); y = pd.read_csv(f"{R}/X_PIYQ/{f}", low_memory=False); n += 1
    y = y[[q for q in y.columns if q in x.columns]]
    if f == "Bank_Reserve_Entries.csv": y = y[~((y.evidence == "DIAGNOSTIC_CENTRAL_BANK_OPERATION") & (y.signed_proxy_flow == 0))].reset_index(drop=True)   # zero rows of the idle candidate
    if f == "Sector_Book.csv": y = y[y.instrument.isin(set(x.instrument))].reset_index(drop=True)
    if x.shape != y.shape or not x.equals(y): diff.append(f)
chk("M9", "loan candidate without a shortage: every shared column equals the corrected baseline", not diff, f"{n - len(diff)}/{n} files equal", str(diff) if diff else "")
with open("Results/Checks.csv", "a", newline="") as f: csv.writer(f, lineterminator="\n").writerows(out)
for r in out: print(r)
