"""M24u checks.  checks.py RUNS STAGE FISCAL_DIR EVIDENCE_ROOT   (from the delivery root).  Raw run CSVs, tolerance 1e-8."""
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
        chk("R1", f"new code, all SS switches OFF / M24u switches OFF: every CSV of {c} is byte identical to {b}", not d and files(c) == files(b) and len(files(c)) >= 85, f"{len(files(c)) - len(d)}/{len(files(c))}", str(d) if d else "")
RUNS = [c for c in CASES if CASES[c]["profile"] not in ("REGRESSION",)]
w = {}
def up(k, x): w[k] = max(w.get(k, 0.0), float(x))
bad, mit = [], 0
T = pd.read_csv("Data/Scheme_Annual_Tracking_M24u.csv")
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
    # funds' ledger (cash accrual) against the funds' fiscal books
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
dec = pd.read_csv("Data/Unpaid_Decomposition_M24u.csv")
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
# ---- M24t: the policy connection, checked from the run outputs (not from the module's own return values alone)
pc = {}
def upc(k, x): pc[k] = max(pc.get(k, 0.0), float(x))
def gov_by_scheme(c):
    s = rd(c, "Public_SS_Annual"); s = s[(s.year >= 2027) & (s.scheme != "UNID")]
    return s.pivot(index="year", columns="scheme", values="government_transfers_accrued").fillna(0.0)
def contrib(c):
    L = rd(c, "ledger"); L = L[(L.year >= 2027) & L.payee.isin(NAMES + ["SS_UNID"])]
    f = lambda i: L[L["item"] == i].groupby("year").accrued.sum()
    return f("household_contribution"), f("employer_contribution")
share_ref = {k: gov_by_scheme("TG" + k) for k in "QFN"}
items_ref = {k: set(rd("TS" + k, "ledger")["item"]) for k in "QFN"}
ratio_ref = {k: (lambda h, e: e / h)(*contrib("TS" + k)) for k in "QFN"}
burden_runs = [c for c in RUNS if os.path.exists(f"{P(c)}/SS_Burden_Annual.csv")]
policy_runs = [c for c in RUNS if os.path.exists(f"{P(c)}/SS_Policy_Annual.csv") and c not in burden_runs]
for c in policy_runs:
    sw = CASES[c]["switches"]; key = {"SQ": "Q", "F": "F", "N3": "N"}[CASES[c]["policy"]]
    a = rd(c, "SS_Policy_Annual").set_index("year")
    s = rd(c, "Public_SS_Annual"); s = s[(s.year >= 2027)]
    pen = s[s.scheme == "PEN"].set_index("year").cash_benefits_accrued
    upc("pension", (pen - a.pension_after).abs().max())
    tg = a[["targeted_PEN", "targeted_MED", "targeted_LTC", "targeted_OTH"]]
    upc("target_sum", (tg.sum(axis=1) - a.basic_subsidy_change - (a.relief if "SPE_F_PREMIUM_FUND=STATE" in sw else 0.0)).abs().max())
    upc("subsidy", (a.basic_subsidy_change - 0.5 * (a.pension_base_factor * a.slide_factor_basic * a.recipient_ratio - 1.0) * a.pension_before * 24.7 / 54.1).abs().max())
    g = gov_by_scheme(c); extra = tg.rename(columns=lambda x: x[9:])
    base = g - extra[g.columns]; ref = share_ref[key][g.columns]
    upc("alloc", (base.div(base.sum(axis=1), axis=0) - ref.div(ref.sum(axis=1), axis=0)).abs().max().max())
    hh, emp = contrib(c)
    upc("relief_rate", (a.relief / (hh + a.relief) - a.relief_rate).abs().max())
    upc("employer", (emp / (hh + a.relief) - ratio_ref[key]).abs().max())
    upc("items", len(set(rd(c, "ledger")["item"]) - items_ref[key]))
    upc("monotone", max(a[["slide_factor_basic", "slide_factor_prop"]].diff().max().max(), a.recipient_ratio.max() - 1.0, (1.0 - a.loc[:2032].recipient_ratio).abs().max(), 0.0))
for i, d, k, tol in (("P1", "pension in the fiscal rows = pension actually accrued to households by the pension fund", "pension", TOL),
    ("P2", "treasury changes assigned to schemes add up to basic-pension change (+ relief compensation when the state pays)", "target_sum", TOL),
    ("P3", "basic-pension treasury change = one half of the change in basic-pension benefits", "subsidy", TOL),
    ("P4", "public money left after targeted changes keeps the unchanged scheme allocation (no leak to other schemes)", "alloc", 1e-8),
    ("P5", "relief / (household own contribution + relief) = stated rate", "relief_rate", 1e-8),
    ("P6", "employer contribution per household own contribution before relief unchanged", "employer", 1e-8),
    ("P7", "no new ledger item in policy runs (no rebate / extra-repayment payout invented)", "items", 0.0),
    ("P8", "slide factors never rise; recipient ratio <= 1 and = 1 before 2033", "monotone", 1e-12)):
    chk(i, f"{d}, {len(policy_runs)} runs", pc[k] <= tol, f"{pc[k]:.2e}")
# ---- M24u: burden and relief, recomputed from ledger / fiscal / account outputs
bk = {}
def upb(k, x): bk[k] = max(bk.get(k, 0.0), float(x))
S4_ = ("PEN", "MED", "LTC", "OTH")
RATE = {n: float(rd(c, "SS_Policy_Annual").relief_rate.max()) for n, c in (("T30", "TAT3F"), ("T40", "TAT4F"))}   # M24t fixed outputs
PATIENT = 0.146; PUBLIC = 32.0 / 85.4
ref_of = {"SQ": "TSQ", "F": "TSF", "N3": "TSN"}
def by_scheme(L, item):
    z = L[(L["item"] == item) & L.payee.isin(NAMES)].groupby(["year", "payee"]).accrued.sum().unstack().fillna(0.0)
    z.columns = [c[3:] for c in z.columns]; return z.reindex(columns=list(S4_), fill_value=0.0)
copay_runs = relief_runs = revision_runs = firm_runs = 0
for c in burden_runs:
    sw = CASES[c]["switches"]; pol = CASES[c]["policy"]
    b = rd(c, "SS_Burden_Annual").set_index("year")
    L = rd(c, "ledger"); Lr = rd(ref_of[pol], "ledger")
    hhc = by_scheme(L[L.year >= 2027], "household_contribution"); emc = by_scheme(L[L.year >= 2027], "employer_contribution")
    y = b.index
    d_hh = b[["household_change_" + k for k in S4_]].set_axis(S4_, axis=1); d_em = b[["employer_change_" + k for k in S4_]].set_axis(S4_, axis=1)
    d_st = b[["treasury_change_" + k for k in S4_]].set_axis(S4_, axis=1)
    keep = "SPE_SS_COPAY_RETURN=KEEP" in sw
    # who pays adds up: households + employers + treasury = revision - co-pay saving returned (relief nets to zero)
    want = pd.DataFrame(0.0, index=y, columns=list(S4_)); want["MED"] = b.revision_total_MED - (0.0 if keep else b.patient_extra); want["LTC"] = b.revision_total_LTC
    upb("adds", (d_hh + d_em + d_st - want).abs().max().max())
    # revision total recomputed from last year's ledger
    if "SPE_SS_PREMIUM_REVISION=" in sw:
        revision_runs += 1
        for k in ("MED", "LTC"):
            prev = 0.0
            for t in range(2027, 2056):
                x = L[L.year == t - 1]; gap = x[x.payer == "SS_" + k].accrued.sum() - x[x.payee == "SS_" + k].accrued.sum()
                prev = max(0.0, prev + gap) if t >= 2028 else 0.0
                upb("quote", abs(b.loc[t, "revision_total_" + k] - prev))
    else:
        upb("quote", b[["revision_total_MED", "revision_total_LTC"]].abs().max().max())
    # named changes reach the named scheme; the rest keeps the fixed shares of the reference run
    for item, obs, d in (("household_contribution", hhc, d_hh), ("employer_contribution", emc, d_em)):
        base = obs.reindex(y) - d
        ref = by_scheme(Lr[Lr.year >= 2027], item).reindex(y)
        upb("alloc", (base.div(base.sum(axis=1), axis=0) - ref.div(ref.sum(axis=1), axis=0)).abs().max().max())
    # relief
    name = next((v for k, v in (t.split("=", 1) for t in sw.split()) if k in ("SPE_F_PREMIUM_RELIEF", "SPE_N3_PREMIUM_RELIEF")), "")
    if name:
        relief_runs += 1
        first = 2028 if pol == "F" else 2027
        on = b.loc[first:]
        upb("relief", (on.relief / (hhc.sum(axis=1).reindex(on.index) + on.relief) - RATE[name]).abs().max())
        upb("relief", b.loc[:first - 1].relief.abs().max() if first > 2027 else 0.0)
        rk = hhc.reindex(y) * (RATE[name] / (1 - RATE[name])); rk.loc[:first - 1] = 0.0
    else:
        upb("relief", b.relief.abs().max()); rk = d_hh * 0.0
    # treasury = its share of the revision - public money returned from the co-pay + relief compensation
    theta = 0.3 if "=R70" in sw else 0.0
    ts = pd.DataFrame(0.0, index=y, columns=list(S4_)); ts["MED"] = theta * b.revision_total_MED - b.copay_public_return; ts["LTC"] = theta * b.revision_total_LTC
    upb("treasury", (d_st - ts - rk.reindex(y)[list(S4_)]).abs().max().max())
    upb("halves", (d_hh + rk - d_em).abs().max().max())   # before relief, households and employers change equally
    # co-pay
    f = rd(c, "Kernel_ON_Fiscal"); f = f[f.scope == "SOCIAL_SECURITY"].set_index("year")
    med_col = "medical" if "medical" in f.columns else None
    if med_col: upb("medical", (f.medical.reindex(y) - (b.medical_benefit_before - b.patient_extra)).abs().max())
    pc_ = L[(L["item"] == "patient_charge_within_consumption") & (L.year >= 2027)].groupby("year").accrued.sum()
    upb("patient", (pc_ - b.patient_charge_total).abs().max())
    upb("patient", (b.patient_extra - b.medical_benefit_before * (b.patient_share - PATIENT) / (1 - PATIENT)).abs().max())
    if "SPE_SS_COPAY=" in sw:
        copay_runs += 1
        target, t0, n = (0.20, 2028, 8) if "=F20" in sw.split("SPE_SS_COPAY")[1][:5] else (0.55, 2033, 6)
        upb("path", max(abs(b.loc[t, "patient_share"] - (PATIENT + (target - PATIENT) * min(1, max(0, (t - t0 + 1) / n)))) for t in y))
        ret = b.copay_public_return + b.copay_premium_return
        upb("return", ret.abs().max() if keep else max((ret - b.patient_extra).abs().max(), (b.copay_public_return - PUBLIC * b.patient_extra).abs().max()))
    else:
        upb("return", (b.copay_public_return.abs() + b.copay_premium_return.abs() + b.patient_extra.abs()).max())
    upb("items", len(set(L["item"]) - set(Lr["item"])))
    if "SPE_SS_EMPLOYER_INCIDENCE=FIRM" in sw:
        firm_runs += 1
        total = d_em.sum(axis=1); z = total.abs() > 1e-6
        ratio = b.employer_firm_borne[z] / total[z]
        upb("firm_ratio", max(0.0, 0.75 - ratio.min(), ratio.max() - 1.0))
    else:
        upb("firm_off", b.employer_firm_borne.abs().max())
for i, d, k, tol, n in (("U1", "households + employers + treasury change = revision - returned co-pay saving, by scheme", "adds", 1e-8, len(burden_runs)),
    ("U2", "premium revision amount = recomputation from the previous year's ledger (accrual shortfall, cumulative)", "quote", 1e-8, len(burden_runs)),
    ("U3", "named premium changes reach the named scheme; the remainder keeps the reference scheme shares", "alloc", 1e-8, len(burden_runs)),
    ("U3b", "treasury change = 30%/0% of revision - returned public money + relief compensation, by scheme", "treasury", 1e-8, len(burden_runs)),
    ("U4", "relief / (household premium + relief) = stated rate, from the stated first year", "relief", 1e-8, len(burden_runs)),
    ("U5", "before relief, household and employer premium changes are equal (50/50 assumption)", "halves", 1e-8, len(burden_runs)),
    ("U6", "fund medical benefit in the fiscal rows = before - extra patient charge", "medical", 1e-8, len(burden_runs)),
    ("U7", "patient charge in the ledger = recorded total; extra = medical x (share - 14.6%) / 85.4%", "patient", 1e-8, len(burden_runs)),
    ("U8", "patient-share path = stated phase-in", "path", 1e-12, copay_runs),
    ("U9", "returned saving = extra patient charge, public part 32.0/85.4 (KEEP: nothing returned)", "return", 1e-8, len(burden_runs)),
    ("U10", "no ledger item that the reference run does not have", "items", 0.0, len(burden_runs)),
    ("U11", "FIRM incidence: borne amount / employer change within [0.75, 1] (rest is government staff)", "firm_ratio", 1e-12, firm_runs),
    ("U12", "incidence switch OFF: nothing borne by firms", "firm_off", 1e-12, len(burden_runs) - firm_runs)):
    chk(i, f"{d}, {n} runs", bk.get(k, 0.0) <= tol, f"{bk.get(k, 0.0):.2e}")
H = pd.read_csv("Data/Annual_Comparison_M24u.csv")
w28 = lambda c: H[(H.case == c) & (H.year == 2028)].iloc[0]
gap = max(abs((w28(e).wage_income - w28(p).wage_income) - w28(e).employer_change_borne_by_firms) for e, p in (("UREQ", "URPQ"), ("UREF", "URPF"), ("UREN", "URPN")))
chk("U13", "first revision year: wages (firm - pass-through) = amount borne by firms (general-equilibrium rest < 0.02)", gap <= 0.02, f"{gap:.2e}")
x = csv.writer(open("Results/Checks.csv", "w", newline="", encoding="utf-8"), lineterminator="\n"); x.writerow(["id", "check", "status", "value", "note"]); x.writerows(out)
for r in out: print(r[2], r[0], r[1][:80], r[3])
