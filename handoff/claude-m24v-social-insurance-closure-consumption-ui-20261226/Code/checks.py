"""M24v checks.  checks.py RUNS STAGE FISCAL_DIR EVIDENCE_ROOT   (from the delivery root).  Raw run CSVs, tolerance 1e-8."""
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
    if v["profile"] == "G":
        b = v["reference"].split(":")[-1]; d = differing(c, b)
        chk("R1", f"new code, all M24v switches OFF: every CSV of {c} is byte identical to {b}", not d and files(c) == files(b) and len(files(c)) >= 85, f"{len(files(c)) - len(d)}/{len(files(c))}", str(d) if d else "")
RUNS = [c for c in CASES if CASES[c]["profile"] != "G"]
S = ("PEN", "MED", "LTC", "OTH")
PREM = ("household_contributions", "government_employer", "enterprise_employer")
BEN = ("cash_benefits", "in_kind", "other_payments", "administration")
has = lambda c, f: os.path.exists(f"{P(c)}/{f}.csv")
track = []
for c in RUNS:
    head = dict(case=c, policy=CASES[c]["policy"])
    s = rd(c, "Public_SS_Annual"); s = s[s.scheme != "UNID"].fillna(0.0)
    col = lambda x, n: x[n] if n in x else pd.Series(0.0, index=x.index)
    q = rd(c, "Pension_Draw_Annual").set_index("year") if has(c, "Pension_Draw_Annual") else None
    for k in S:
        x = s[s.scheme == k].set_index("year").sort_index()
        t = pd.DataFrame(dict(**head, scheme=k, year=x.index), index=x.index)
        t["deposit_open"] = x.deposit_open
        for name, keys in (("premium", PREM), ("state_burden", ("government_transfers",)), ("investment_income", ("investment_income",))):
            acc = sum(col(x, a + "_accrued") for a in keys); paid = sum(col(x, a + "_paid") for a in keys); old = sum(col(x, a + "_old_paid") for a in keys)
            t[name + "_accrued"] = acc; t[name + "_paid_current"] = paid; t[name + "_unpaid_new"] = acc - paid
            t[name + "_recovered"] = old; t[name + "_receivable_close"] = (acc - paid - old).cumsum()
        acc = sum(col(x, a + "_accrued") for a in BEN); paid = sum(col(x, a + "_paid") for a in BEN)
        t["benefit_accrued"] = acc; t["cash_benefit_accrued"] = col(x, "cash_benefits_accrued"); t["inkind_accrued"] = col(x, "in_kind_accrued")
        t["benefit_paid_current"] = paid; t["benefit_unpaid_new"] = x.new_unpaid; t["benefit_arrears_repaid"] = x.old_repaid; t["benefit_payable_close"] = x.unpaid_close
        t["asset_sale_cash"] = x.financing_existing; t["cash_received"] = x.cash_received; t["cash_paid"] = x.cash_paid; t["deposit_close"] = x.deposit_close
        t["identified_reserve"] = x.identified_reserve
        t["pension_pool_close"] = q.pool_close.reindex(x.index) if (k == "PEN" and q is not None) else None
        t["cash_identity_residual"] = x.deposit_close - x.deposit_open - x.cash_received - x.financing_existing + x.cash_paid
        t["payable_identity_residual"] = x.unpaid_close - x.unpaid_open - x.new_unpaid + x.old_repaid
        t["economic_balance_accrual"] = t.premium_accrued + t.state_burden_accrued + t.investment_income_accrued - t.benefit_accrued
        track.append(t.reset_index(drop=True))
T = pd.concat(track)
w = {}
def up(k, x): w[k] = max(w.get(k, 0.0), float(x))
bad, mit = [], 0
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
# payable decomposition: accrual gap + receivables - asset sales + deposit change
resid = 0.0
for (c, k), x in T.groupby(["case", "scheme"]):
    z = x.sort_values("year")
    for upto in (2027, 2040, 2055):
        y_ = z[z.year <= upto]
        r = (-y_.economic_balance_accrual.sum() + y_.premium_receivable_close.iloc[-1] + y_.state_burden_receivable_close.iloc[-1]
             + y_.investment_income_receivable_close.iloc[-1] - y_.asset_sale_cash.sum() + y_.deposit_close.iloc[-1] - y_.deposit_open.iloc[0])
        resid = max(resid, abs(y_.benefit_payable_close.iloc[-1] - r))
chk("S10", "payable decomposition closes, all cases and schemes", resid <= 1e-6, f"{resid:.2e}")
chk("G11", f"convergence 1e-8, iterations < 1800, 2026-2055, {len(RUNS)} runs", not bad, f"max residual {w['conv']:.1e}, max iterations {mit}; bad {bad}")
STAGE, FD, ROOT = sys.argv[2], sys.argv[3], sys.argv[4]
sys.path.append(STAGE)
import NativeSSBasis as NB
b = pd.read_csv(f"{FD}/Source_Bridge.csv", low_memory=False); b = b[(b.year == 2024) & (b.scope == "SOCIAL_SECURITY")].set_index("variable").amount_trn.astype(float)
ic = pd.read_csv(f"{FD}/Initial_Conditions.csv"); ic = ic[ic.scope == "SOCIAL_SECURITY"].set_index("variable").base.astype(float)
kappa = (b["ss_cash"] - ic["pension"]) / (b["ss_cash"] + b["ss_kind"] - ic["pension"] - ic["medical"] - ic["care"])
chk("K1", "cash share of 'other benefits' held in code = value recomputed from the fixed source rows", abs(kappa - NB.cash_part_of_other()) <= 1e-8, f"{abs(kappa - NB.cash_part_of_other()):.1e}", f"kappa {kappa:.10f}")
from pathlib import Path
os.environ["SPE_SS_SCHEME_COVERAGE"] = "SS_FUNDS"; os.environ["SPE_SS_LEDGER_BASIS"] = "SNA_SS"; os.environ["SPE_SS_INKIND_ID"] = "GRW"
sh = NB.shares(pd.read_csv(f"{ROOT}/Data/SS_Scheme_Allocation_Shares.csv", index_col=0), Path(ROOT))
an = pd.read_csv(f"{FD}/Annual.csv"); an = an[(an.year == 2026) & (an.condition == "C") & (an.variant == "CENTRAL_ESTIMATE")].set_index("scope")
new = NB.reclass_anchor(an, sh)
cols = ["medical", "care", "other_benefits"]
e = float((new[cols].sum(axis=1) - an[cols].sum(axis=1)).abs().max())
e = max(e, float((new.drop(index=["SOCIAL_SECURITY", "GENERAL_GOVERNMENT"])[cols] - an.drop(index=["SOCIAL_SECURITY", "GENERAL_GOVERNMENT"])[cols]).abs().max().max()))
moved = float(new.loc["SOCIAL_SECURITY", "medical"] + new.loc["SOCIAL_SECURITY", "care"] - an.loc["SOCIAL_SECURITY", "medical"] - an.loc["SOCIAL_SECURITY", "care"])
want = float(an.loc["SOCIAL_SECURITY", "other_benefits"]) * (1 - kappa)
chk("K4", "GRW re-labelling moves only the unidentified in-kind into medical / care (anchor totals and other scopes unchanged)", e <= 1e-8 and abs(moved - want) <= 1e-8 and abs(float(sh.loc[["MED", "LTC"], "inkind_market_share"].sum()) - 1) <= 1e-12, f"{max(e, abs(moved - want)):.1e}", f"moved {moved:.6f} trn at the anchor")
del os.environ["SPE_SS_INKIND_ID"]
# ---- burden, pension / other revision, co-pay base: recomputed from ledger and scheme accounts
bk = {}
def upb(k, x): bk[k] = max(bk.get(k, 0.0), float(x))
S4_ = ("PEN", "MED", "LTC", "OTH")
RATE = {n: float(pd.read_csv(f"{R}/X_{c}/SS_Policy_Annual.csv").relief_rate.max()) for n, c in (("T30", "TAT3F"), ("T40", "TAT4F"))}   # M24t fixed outputs
PATIENT = 0.146; PUBLIC = 32.0 / 85.4
def by_scheme(L, item):
    z = L[(L["item"] == item) & L.payee.isin(NAMES)].groupby(["year", "payee"]).accrued.sum().unstack().fillna(0.0)
    z.columns = [c[3:] for c in z.columns]; return z.reindex(columns=list(S4_), fill_value=0.0)
n_ = dict(burden=0, copay=0, firm=0, pen_cash=0, pen_accr=0, inkind=0)
for c in RUNS:
    sw = CASES[c]["switches"]; pol = CASES[c]["policy"]
    if not os.path.exists(f"{P(c)}/SS_Burden_Annual.csv"):
        continue
    n_["burden"] += 1
    b = rd(c, "SS_Burden_Annual").set_index("year")
    ref = "T" + {"SQ": "Q", "F": "F", "N3": "N"}[pol] + ("G" if "INKIND_ID=GRW" in sw else "R") + "0"
    L = rd(c, "ledger"); Lr = rd(ref, "ledger")
    hhc = by_scheme(L[L.year >= 2027], "household_contribution"); emc = by_scheme(L[L.year >= 2027], "employer_contribution")
    y = b.index
    d_hh = b[["household_change_" + k for k in S4_]].set_axis(S4_, axis=1); d_em = b[["employer_change_" + k for k in S4_]].set_axis(S4_, axis=1)
    d_st = b[["treasury_change_" + k for k in S4_]].set_axis(S4_, axis=1)
    keep = "SPE_SS_COPAY_RETURN=KEEP" in sw
    rev = pd.DataFrame(0.0, index=y, columns=list(S4_))
    for k in S4_:
        if "revision_total_" + k in b:
            rev[k] = b["revision_total_" + k]
    want = rev.copy(); want["MED"] = want.MED - (0.0 if keep else b.patient_extra)
    upb("adds", (d_hh + d_em + d_st - want).abs().max().max())
    # revision amounts recomputed independently
    if "SPE_SS_PREMIUM_REVISION=" in sw:
        rule = "ACCR" if "PENSION_REVISION=ACCR" in sw else "CASH" if "PENSION_REVISION=CASH" in sw else ""
        s = rd(c, "Public_SS_Annual"); q = rd(c, "Pension_Draw_Annual").set_index("year")
        for k in S4_:
            prev = 0.0
            for t in range(2027, 2056):
                if k in ("MED", "LTC") or rule == "ACCR":
                    x = L[L.year == t - 1]; gap = x[x.payer == "SS_" + k].accrued.sum() - x[x.payee == "SS_" + k].accrued.sum()
                    prev = max(0.0, prev + gap) if t >= 2028 else 0.0
                elif rule == "CASH":
                    z = s[(s.scheme == k) & (s.year == t - 1)]
                    unpaid = float(z.unpaid_close.sum())
                    prev = max(0.0, unpaid - (float(q.draw[t]) if k == "PEN" else 0.0)) if t >= 2028 else 0.0
                else:
                    prev = 0.0
                upb("quote" if k in ("MED", "LTC") else "quote_pen", abs(rev.loc[t, k] - prev))
        n_["pen_cash"] += rule == "CASH"; n_["pen_accr"] += rule == "ACCR"
    else:
        upb("quote", rev.abs().max().max())
    upb("oth", rev.OTH.abs().max())
    for item, obs, d in (("household_contribution", hhc, d_hh), ("employer_contribution", emc, d_em)):
        base = obs.reindex(y) - d
        rf = by_scheme(Lr[Lr.year >= 2027], item).reindex(y)
        rf = rf - rd(ref, "SS_Burden_Annual").set_index("year")[[("household_change_" if item[0] == "h" else "employer_change_") + k for k in S4_]].set_axis(S4_, axis=1).reindex(y) if os.path.exists(f"{P(ref)}/SS_Burden_Annual.csv") else rf
        upb("alloc", (base.div(base.sum(axis=1), axis=0) - rf.div(rf.sum(axis=1), axis=0)).abs().max().max())
    name = next((v for k, v in (t.split("=", 1) for t in sw.split()) if k in ("SPE_F_PREMIUM_RELIEF", "SPE_N3_PREMIUM_RELIEF")), "")
    if name:
        first = 2028 if pol == "F" else 2027
        on = b.loc[first:]
        upb("relief", (on.relief / (hhc.sum(axis=1).reindex(on.index) + on.relief) - RATE[name]).abs().max())
        upb("relief", b.loc[:first - 1].relief.abs().max() if first > 2027 else 0.0)
        rk = hhc.reindex(y) * (RATE[name] / (1 - RATE[name])); rk.loc[:first - 1] = 0.0
    else:
        upb("relief", b.relief.abs().max()); rk = d_hh * 0.0
    theta = 0.3 if "=R70" in sw else 0.0
    ts = theta * rev; ts["MED"] = ts.MED - b.copay_public_return
    upb("treasury", (d_st - ts - rk.reindex(y)[list(S4_)]).abs().max().max())
    upb("halves", (d_hh + rk - d_em).abs().max().max())
    # co-pay base against the ledger: medical fund's market in-kind = fiscal medical (+ identified share) - extra charge
    ident = b.inkind_identified_medical if "inkind_identified_medical" in b else 0.0 * b.patient_extra
    n_["inkind"] += 1
    mk = L[(L.payer == "SS_MED") & L["item"].str.startswith("ss_inkind_market") & (L.year >= 2027)].groupby("year").accrued.sum()
    upb("medical", (mk.reindex(y) - (b.medical_benefit_before + ident - b.patient_extra)).abs().max())
    if "INKIND_ID=GRW" in sw:
        upb("grw_ident", ident.abs().max())
    pc_ = L[(L["item"] == "patient_charge_within_consumption") & (L.year >= 2027)].groupby("year").accrued.sum()
    upb("patient", (pc_ - b.patient_charge_total).abs().max())
    upb("patient", (b.patient_extra - (b.medical_benefit_before + ident) * (b.patient_share - PATIENT) / (1 - PATIENT)).abs().max())
    if "SPE_SS_COPAY=" in sw:
        n_["copay"] += 1
        target, t0, n = (0.20, 2028, 8) if "SPE_SS_COPAY=F20" in sw else (0.55, 2033, 6)
        upb("path", max(abs(b.loc[t, "patient_share"] - (PATIENT + (target - PATIENT) * min(1, max(0, (t - t0 + 1) / n)))) for t in y))
        ret = b.copay_public_return + b.copay_premium_return
        upb("return", ret.abs().max() if keep else max((ret - b.patient_extra).abs().max(), (b.copay_public_return - PUBLIC * b.patient_extra).abs().max()))
    else:
        upb("return", (b.copay_public_return.abs() + b.copay_premium_return.abs() + b.patient_extra.abs()).max())
    upb("items", len(set(L["item"]) - set(Lr["item"])))
    if "SPE_SS_EMPLOYER_INCIDENCE=FIRM" in sw:
        n_["firm"] += 1
        total = d_em.sum(axis=1); z = total.abs() > 1e-6
        ratio = b.employer_firm_borne[z] / total[z]
        upb("firm_ratio", max(0.0, 0.75 - ratio.min(), ratio.max() - 1.0))
    else:
        upb("firm_off", b.employer_firm_borne.abs().max())
for i, d, k, tol, n in (("U1", "households + employers + treasury change = revision - returned co-pay saving, by scheme", "adds", 1e-8, n_["burden"]),
    ("U2", "medical / care revision = recomputation from the previous year's ledger", "quote", 1e-8, n_["burden"]),
    ("V1", "pension / other revision = independent recomputation (ACCR: ledger accrual; CASH: last year-end unpaid minus this year's reserve sale)", "quote_pen", 1e-8, n_["burden"]),
    ("V2", "other schemes (OTH) revision is zero", "oth", 1e-8, n_["burden"]),
    ("U3", "named premium changes reach the named scheme; the remainder keeps the reference scheme shares", "alloc", 1e-8, n_["burden"]),
    ("U3b", "treasury change = 30%/0% of revision - returned public money + relief compensation, by scheme", "treasury", 1e-8, n_["burden"]),
    ("U4", "relief / (household premium + relief) = stated rate, from the stated first year", "relief", 1e-8, n_["burden"]),
    ("U5", "before relief, household and employer premium changes are equal (50/50 assumption)", "halves", 1e-8, n_["burden"]),
    ("V3", "co-pay base against the ledger: SS_MED market in-kind = fiscal medical + identified share - extra charge (replaces M24u U6, which checked nothing)", "medical", 1e-8, n_["inkind"]),
    ("V4", "GRW adds no separate identified amount (already inside fiscal medical)", "grw_ident", 1e-12, n_["inkind"]),
    ("U7", "patient charge in the ledger = recorded total; extra = base x (share - 14.6%) / 85.4%", "patient", 1e-8, n_["burden"]),
    ("U8", "patient-share path = stated phase-in", "path", 1e-12, n_["copay"]),
    ("U9", "returned saving = extra patient charge, public part 32.0/85.4", "return", 1e-8, n_["burden"]),
    ("U10", "no ledger item that the fixed-premium reference does not have", "items", 0.0, n_["burden"]),
    ("U11", "FIRM incidence: borne amount / employer change within [0.75, 1]", "firm_ratio", 1e-12, n_["firm"]),
    ("U12", "incidence switch OFF: nothing borne by firms", "firm_off", 1e-12, n_["burden"] - n_["firm"])):
    chk(i, f"{d}, {n} runs", bk.get(k, 0.0) <= tol, f"{bk.get(k, 0.0):.2e}")
# ---- ROW old claims: same origin year shares in proportion (independent of names), oldest first
def row_rule(c):
    u = rd(c, "unpaid_lines"); u = u[u.payer == "ROW"].groupby(["year", "payee", "item"]).unpaid.sum()
    p = rd(c, "repayments"); p = p[p.payer == "ROW"].groupby(["year", "origin_year", "payee", "item"]).paid.sum()
    spread = order = 0.0
    done = {}
    for t in range(2027, 2056):
        try:
            now = p.loc[t]
        except KeyError:
            continue
        open_ = {key: v - done.get(key, 0.0) for key, v in u.items() if key[0] < t and v - done.get(key, 0.0) > 1e-9}
        share = {key: float(now.get(key, 0.0)) / v for key, v in open_.items()}
        years = sorted({k[0] for k in open_})
        for o in years:
            tier = [share[k] for k in share if k[0] == o]
            owed = [open_[k] for k in share if k[0] == o]
            if sum(owed) > 1e-6:
                big = [s_ for s_, a in zip(tier, owed) if a > 1e-6]
                spread = max(spread, max(big) - min(big))
            if any(share[k] > 1e-8 for k in share if k[0] > o):
                order = max(order, sum(open_[k] * (1 - share[k]) for k in share if k[0] == o))
        for key, v in now.items():
            done[key] = done.get(key, 0.0) + float(v)
    return spread, order
new_runs = [c for c in RUNS if "SPE_ROW_OLD_ALLOC=PRO_RATA" in CASES[c]["switches"]]
res = [row_rule(c) for c in new_runs]
chk("V5", f"ROW old claims: same origin year paid at the same share, {len(new_runs)} runs", max(r[0] for r in res) <= 1e-6, f"{max(r[0] for r in res):.2e}")
chk("V6", f"ROW old claims: a newer year is paid only after older years are paid in full, {len(new_runs)} runs", max(r[1] for r in res) <= 1e-6, f"{max(r[1] for r in res):.2e}")
old_runs = [c for c in RUNS if c not in new_runs]
res = [row_rule(c) for c in old_runs] + [row_rule("GURPQ")]
chk("V7", "negative control: the existing name order does NOT share in proportion (so V5 can fail)", min(r[0] for r in res) > 0.1, f"{min(r[0] for r in res):.2f}")
H = pd.read_csv("Data/Annual_Comparison_M24v.csv")
w28 = lambda c: H[(H.case == c) & (H.year == 2028)].iloc[0]
wage = lambda c: rd(c, "Personal_Tax").set_index("year").base_WAGE[2028]
gap = max(abs((wage(e_) - wage(p_)) - w28(e_).employer_change_borne_by_firms) for e_, p_ in (("BQRC", "AQRC"), ("BFRC", "AFRC"), ("BNRC", "ANRC")))
chk("U13", "first revision year: wages (firm - pass-through) = amount borne by firms (general-equilibrium rest < 0.02)", gap <= 0.02, f"{gap:.2e}")
same = lambda a, b_: [f for f in sorted(files(a) & files(b_)) if f not in ("SS_Burden_Annual.csv",) and open(f"{P(a)}/{f}", "rb").read() != open(f"{P(b_)}/{f}", "rb").read()]
if os.path.exists(f"{R}/X_DXP"):
    d1 = same("AQR0", "DXP")
    chk("V8", "REL changes nothing in SQ: run with REL = pro-rata diagnostic without it (all CSVs except the added column file)", not d1, f"{len(files('AQR0')) - len(d1)}/{len(files('AQR0'))}", str(d1[:5]) if d1 else "")
x = csv.writer(open("Results/Checks.csv", "w", newline="", encoding="utf-8"), lineterminator="\n"); x.writerow(["id", "check", "status", "value", "note"]); x.writerows(out)
for r in out: print(r[2], r[0], r[1][:80], r[3])
