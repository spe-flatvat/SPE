"""M24s checks.  checks.py RUNS STAGE FISCAL_DIR EVIDENCE_ROOT   (from the delivery root).  Raw run CSVs, tolerance 1e-8."""
import csv, os, sys
import pandas as pd
R = sys.argv[1]; TOL = 1e-8; POOL = 260.0757 * 0.2691
CASES = {r["case"]: r for r in csv.DictReader(open("Config/Cases.csv", encoding="utf-8"))}
P = lambda c: f"{R}/X_{c}"
rd = lambda c, f: pd.read_csv(f"{P(c)}/{f}.csv", low_memory=False)
files = lambda c: {f for f in os.listdir(P(c)) if f.endswith(".csv")}
NAMES = ["SS_" + s for s in ("PEN", "MED", "LTC", "OTH")]
out = []
def chk(i, d, ok, v, n=""): out.append([i, d, "PASS" if ok else "FAIL", v, n])
def differing(a, b): return [f for f in sorted(files(a) & files(b)) if open(f"{P(a)}/{f}", "rb").read() != open(f"{P(b)}/{f}", "rb").read()]
for c, v in CASES.items():
    if v["profile"] == "REGRESSION":
        b = v["reference"]; d = differing(c, b)
        chk("R1", f"new code, all M24s switches OFF: every CSV of {c} is byte identical to {b}", not d and files(c) == files(b) and len(files(c)) >= 85, f"{len(files(c)) - len(d)}/{len(files(c))}", str(d) if d else "")
RUNS = [c for c in CASES if CASES[c]["profile"] not in ("REGRESSION",)]
w = {}
def up(k, x): w[k] = max(w.get(k, 0.0), float(x))
bad, mit = [], 0
T = pd.read_csv("Data/Scheme_Annual_Tracking_M24s.csv")
for c in RUNS:
    t = T[T.case == c]
    up("cashid", t.cash_identity_residual.abs().max()); up("payid", t.payable_identity_residual.abs().max())
    for _, x in t.groupby("scheme"):
        x = x.sort_values("year").set_index("year")
        up("paycont", (x.benefit_payable_close - (x.benefit_unpaid_new - x.benefit_arrears_repaid).cumsum()).abs().max())
        up("depcont", (x.deposit_open - x.deposit_close.shift(1)).abs().max())
        up("negrec", max(0.0, -x[["premium_receivable_close", "state_burden_receivable_close", "investment_income_receivable_close", "benefit_payable_close", "deposit_close"]].min().min()))
    u = rd(c, "unpaid_lines"); p = rd(c, "repayments")
    for name in NAMES:   # independent tie: receivable / payable from the line-level unpaid and repayment registers
        x = t[t.scheme == name[3:]].set_index("year").sort_index()
        net = lambda side, items: (u[(u[side] == name) & u["item"].isin(items)].groupby("year").unpaid.sum().reindex(x.index).fillna(0.0)
                                   - p[(p[side] == name) & p["item"].isin(items)].groupby("year").paid.sum().reindex(x.index).fillna(0.0)).cumsum()
        up("tie_prem", (net("payee", ["household_contribution", "employer_contribution", "imputed_contribution_unclassified_payer"]) - x.premium_receivable_close).abs().max())
        up("tie_state", (net("payee", ["gov_to_ss_transfer"]) - x.state_burden_receivable_close).abs().max())
        all_items = sorted(set(u[u.payer == name]["item"]) | set(p[p.payer == name]["item"]))
        up("tie_pay", (net("payer", all_items) - x.benefit_payable_close).abs().max())
    L = rd(c, "ledger"); L = L[L.year >= 2027]
    up("cross", L[L.payer.isin(NAMES) & L.payee.isin(NAMES)].accrued.abs().sum())
    g = rd(c, "Native_Government_Scopes"); g = g[g.year >= 2027]; sy = g.groupby("year")
    up("sym", (sy.transfer_in_accrued.sum() - sy.transfer_out_accrued.sum()).abs().max())
    k = rd(c, "Kernel_ON_Fiscal"); k = k[(k.scope == "SOCIAL_SECURITY") & (k.year >= 2027)].set_index("year")
    so = L[L.payer.isin(NAMES)]; hh = L[L.payee.isin(NAMES) & L["item"].isin(["household_contribution", "employer_contribution", "imputed_contribution_unclassified_payer"])]
    state = L[L["item"] == "gov_to_ss_transfer"].groupby("year").accrued.sum()
    base = CASES[c]["reference"]
    # M24s: funds' ledger (cash accrual) against the funds' fiscal books
    sw = CASES[c]["switches"]; gs = g[g.scope == "SOCIAL_SECURITY"].set_index("year")
    inflow = L[L.payee.isin(NAMES + ["SS_UNID"])].groupby("year").accrued.sum(); outflow = L[L.payer.isin(NAMES + ["SS_UNID"])].groupby("year").accrued.sum()
    gap = gs.balance - (inflow - outflow)
    if "SPE_SS_TRANSFER_BASIS=OWN" in sw:
        up("led_c", gap.abs().max())
    else:
        nc = rd(c, "noncash"); nc = nc[(nc["item"] == "imputed_contribution_unclassified_payer") & (nc.year >= 2027)].groupby("year").amount.sum()
        up("led_o", (gap - nc.reindex(gap.index)).abs().max())
    if "SPE_SS_LEDGER_BASIS=SNA_SS" in sw:
        paid_out = L[L.payer.isin(NAMES + ["SS_UNID"]) & (L["item"] != "gg_interest_paid")].groupby("year").accrued.sum()
        up("outlay", (paid_out - (gs.primary_expenditure - gs.transfer_out_accrued)).abs().max())
    up("row_unid", rd(c, "Public_SS_Annual").query("scheme == 'UNID' and year >= 2027")[["new_unpaid", "unpaid_close"]].abs().max().max() if (rd(c, "Public_SS_Annual").scheme == "UNID").any() else 0.0)
    m = rd(c, "Government_Market").set_index("year").loc[2027:]; kk = rd(c, "Kernel_ON_Annual"); kk = kk[kk.year >= 2027].set_index("year")
    up("buyers", (m.fin_actual + m.hh_actual + m.nfc_actual + m.ins_actual + m.unabsorbed - m.offer).abs().max())
    up("need", (m.offer + m.above_frame - m.net_need).abs().max())
    up("boj", max(m.boj_underwriting.abs().max(), m.reserves_added.abs().max(), rd(c, "Cash_Annual").bop_ca_financed.abs().max()))
    up("over", (m.offer - m.frame).max()); up("neg", max(-m.above_frame.min(), -m.unabsorbed.min(), 0.0))
    if "SPE_GOV_FRAME=CAPOFF" in CASES[c]["switches"]: up("frame", 0.0 if (m.frame == float("inf")).all() else 1.0)
    else: up("frame", (m.frame - .06569993 * kk.gdp_nominal).abs().max() / kk.gdp_nominal.min())
    cc = rd(c, "Credit_Choice"); gg = cc[cc.id == "GOV"]; cp = rd(c, "Capacity_Choice")
    up("bank", max((gg.approved - gg.requested).max(), -cp.liquidity_after.min(), -cp.capital_after.min(), 0.0))
    for _, x in g.groupby("scope"):
        x = x.set_index("year")
        up("debt", (x.debt_close - x.debt_open - x.net_issuance + x.net_redemption).abs().max()); up("cont", (x.debt_open - x.debt_close.shift(1)).abs().max())
    n = rd(c, "Native_Government_Cash"); pool = n[n.account == "GOV_CENTRAL_LOCAL_POOL"].set_index("year").loc[2027:]
    up("govcash", pool.cash_identity.abs().max()); up("negdep", max(0.0, -n.deposits_close.min()))
    cl = rd(c, "Claim_Roll"); up("claims", (cl.open + cl.accrued + cl.acquired - cl.transferred - cl.repaid - cl.extinguished - cl.close).abs().max() + cl.extinguished.abs().max())
    ca = rd(c, "Cash_Annual"); up("cash", (ca[[x for x in ca if x.startswith("cash_in_")]].sum(axis=1) - ca[[x for x in ca if x.startswith("cash_out_")]].sum(axis=1)).abs().max())
    up("row", rd(c, "ROW_Capacity").cash_reconciliation_residual.abs().max())
    it = rd(c, "Iterations"); la = it.groupby("year").tail(1); er = float(la[[x for x in it if x.endswith("_residual")]].abs().max().max())
    main = it[it.phase.isna()] if "phase" in it else it; ni = int(main.groupby("year").iteration.max().max()); up("conv", er); mit = max(mit, ni)
    if er > TOL or ni >= 1800 or sorted(rd(c, "Kernel_ON_Annual").year.astype(int).unique()) != list(range(2026, 2056)): bad.append(c)
    # benefit totals and pension-fund draw
    s = rd(c, "Public_SS_Annual"); s = s[(s.year >= 2027) & (s.scheme != "UNID")]
    up("benfis", (so[so["item"] != "gg_interest_paid"].groupby("year").accrued.sum() - (s.groupby("year")[["cash_benefits_accrued", "in_kind_accrued", "administration_accrued", "other_payments_accrued"]].sum().sum(axis=1) - so[so["item"] == "gg_interest_paid"].groupby("year").accrued.sum().reindex(sorted(s.year.unique())).fillna(0.0))).abs().max())
    fin = s.pivot(index="year", columns="scheme", values="financing_existing")
    if os.path.exists(f"{P(c)}/Pension_Draw_Annual.csv"):
        q = rd(c, "Pension_Draw_Annual").set_index("year")
        up("draw", max((fin["PEN"] - q.draw).abs().max(), fin[["MED", "LTC", "OTH"]].abs().max().max(), (q.pool_open - q.draw - q.pool_close).abs().max(), q.draw.sum() - POOL, -q.pool_close.min()))
    else:
        up("draw", fin.abs().max().max())
for i, d, key, tol in (("S1", "scheme cash identity: close = open + receipts + asset sale - payments", "cashid", TOL), ("S2a", "scheme payable identity", "payid", TOL),
    ("S2b", "payable = cumulative (new unpaid - arrears repaid)", "paycont", TOL), ("S2c", "scheme deposit open = previous close", "depcont", TOL), ("S2d", "no negative deposit / receivable / payable", "negrec", TOL),
    ("S3a", "premium receivable = line registers (unpaid - repaid)", "tie_prem", TOL), ("S3b", "state-burden receivable = line registers", "tie_state", TOL), ("S3c", "benefit payable = line registers", "tie_pay", TOL),
    ("S4", "no flow between schemes", "cross", 0.0), ("S5", "intergovernmental and government-fund transfers: in = out", "sym", TOL),
    ("S6", "fund outlays: scheme accounts = ledger", "benfis", TOL), ("N1", "transfer switch ON: funds ledger (in - out) = fiscal funds balance", "led_c", TOL), ("N2", "transfer switch OFF: fiscal balance - ledger = the noncash imputed contributions (the old 2.2-2.9 gap)", "led_o", TOL),
    ("N3", "composition switch ON: ledger outlays = fiscal expenditure - transfer to government", "outlay", TOL), ("N4", "no unpaid amount left on an unidentified scheme", "row_unid", TOL),
    ("S9", "pension asset sale reaches PEN only, pool roll closes, cumulative <= domestic bond pool", "draw", 1e-6),
    ("G2a", "buyers + unabsorbed = offer", "buyers", TOL), ("G2b", "offer + above frame = need", "need", TOL), ("G2c", "offer <= frame", "over", TOL), ("G2d", "no negative shortfall", "neg", TOL),
    ("G2e", "BOJ underwriting / reserves added / BOP financing = 0", "boj", 0.0), ("G3a", "debt close - open = issuance - redemption", "debt", TOL), ("G3b", "debt open = previous close", "cont", TOL),
    ("G3d", "government cash identity", "govcash", TOL), ("G3e", "no negative government / fund deposit", "negdep", TOL), ("G6", "frame = 6.57% x nominal GDP (CAPOFF: none)", "frame", TOL),
    ("G7", "claim roll, no forced extinguishment", "claims", TOL), ("G8", "cash conservation", "cash", 1e-6), ("G9", "ROW deposit roll", "row", TOL), ("G10", "bank: approved <= requested, free liquidity and capital >= 0", "bank", TOL)):
    chk(i, f"{d}, {len(RUNS)} runs", w.get(key, 0.0) <= tol, f"{w.get(key, 0.0):.2e}")
dec = pd.read_csv("Data/Unpaid_Decomposition_M24s.csv")
chk("S10", "payable decomposition closes (accrual gap + receivables - asset sales + deposit change), all cases and schemes", dec.residual.abs().max() <= 1e-6, f"{dec.residual.abs().max():.2e}")
chk("G11", f"convergence 1e-8, iterations < 1800, 2026-2055, {len(RUNS)} runs", not bad, f"max residual {w['conv']:.1e}, max iterations {mit}; bad {bad}")
# constants and formulas held in the new module, against the fixed sources
STAGE, FD, ROOT = sys.argv[2], sys.argv[3], sys.argv[4]
sys.path.append(STAGE)
import NativeSSBasis as NB
b = pd.read_csv(f"{FD}/Source_Bridge.csv", low_memory=False); b = b[(b.year == 2024) & (b.scope == "SOCIAL_SECURITY")].set_index("variable").amount_trn.astype(float)
ic = pd.read_csv(f"{FD}/Initial_Conditions.csv"); ic = ic[ic.scope == "SOCIAL_SECURITY"].set_index("variable").base.astype(float)
kappa = (b["ss_cash"] - ic["pension"]) / (b["ss_cash"] + b["ss_kind"] - ic["pension"] - ic["medical"] - ic["care"])
chk("K1", "cash share of 'other benefits' held in code = value recomputed from the fixed source rows", abs(kappa - NB.cash_part_of_other()) <= 1e-8, f"{abs(kappa - NB.cash_part_of_other()):.1e}", f"kappa {kappa:.10f}")
os.environ["SPE_SS_SCHEME_COVERAGE"] = "SS_FUNDS"
from pathlib import Path
base = pd.read_csv(f"{ROOT}/Data/SS_Scheme_Allocation_Shares.csv", index_col=0); sh = NB.shares(base, Path(ROOT))
chk("K2", "scheme shares over fund systems: every column sums to 1, none negative", float((sh.sum() - 1).abs().max()) <= 1e-12 and float(sh.min().min()) >= 0, f"{float((sh.sum() - 1).abs().max()):.1e}")
os.environ["SPE_SS_BRIDGE"] = "SAME_BASIS"
an = pd.read_csv(f"{FD.replace('common', 'completion')}/Annual.csv") if os.path.exists(f"{FD}/Annual.csv") else None
if an is not None:
    an = an[(an.year == 2026) & (an.condition == "C") & (an.variant == "CENTRAL_ESTIMATE")].set_index("scope"); new = NB.bridge_anchor(an)
    want = dict(pension=63.7 * 57.8528 / 61.7, medical=an.loc["SOCIAL_SECURITY", "medical"] * 44.8055 / 42.8, social_contributions=an.loc["SOCIAL_SECURITY", "social_contributions"] * 83.0 / 80.3)
    e = max(abs(new.loc["SOCIAL_SECURITY", k] - v) for k, v in want.items())
    e = max(e, max(abs((new.loc["GENERAL_GOVERNMENT", k] - an.loc["GENERAL_GOVERNMENT", k]) - (new.loc["SOCIAL_SECURITY", k] - an.loc["SOCIAL_SECURITY", k])) for k in want))
    others = an.index.difference(["SOCIAL_SECURITY", "GENERAL_GOVERNMENT"])
    e = max(e, float((new.loc[others, list(want)] - an.loc[others, list(want)]).abs().max().max()))
    chk("K3", "same-basis bridge: fund anchor = FY2024 actual x FY2026 budget / FY2024 budget; other scopes unchanged", e <= 1e-8, f"{e:.1e}")
x = csv.writer(open("Results/Checks.csv", "w", newline="", encoding="utf-8"), lineterminator="\n"); x.writerow(["id", "check", "status", "value", "note"]); x.writerows(out)
for r in out: print(r[2], r[0], r[1][:80], r[3])
