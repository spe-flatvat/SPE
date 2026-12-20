"""Causal decomposition of the 135.95 trn overdue principal in the Work 'standard credit' case (fixed delivery a320bbb3).
usage: analyze.py <extracted_delivery_root> <out_results_dir>.   Fixed-input analysis; no macro recomputation."""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
from credit_engine import pool_step, cohort_step, cohort_new

R = Path(sys.argv[1]); O = Path(sys.argv[2]); O.mkdir(exist_ok=True)
I = R / "Integration" / "Results"
TOL = 1e-9
checks = []
def chk(name, value, tol, note=""):
    ok = abs(value) <= tol
    checks.append(dict(check=name, value=value, tolerance=tol, result="PASS" if ok else "FAIL", note=note))
    return ok
def info(name, value, note=""):
    checks.append(dict(check=name, value=value, tolerance="", result="INFO", note=note))

cases = {c: pd.read_csv(I / c / "Credit_Annual.csv") for c in ("STANDARD", "CAPITAL", "LIQUIDITY", "FUND")}
cases = {c: d[d.status == "COMMITTED"].reset_index(drop=True) for c, d in cases.items()}
S = cases["STANDARD"]
ann = pd.read_csv(I / "Annual.csv")

# ---- 1. re-derive the headline aggregates from year rows
tot = lambda d, c: float(d[c].sum())
head = dict(approved=tot(S, "approved_nfc"), executed=tot(S, "executed_nfc"), repaid=tot(S, "principal_nfc"),
            arrears_close_2055=float(S.arrears_close.iloc[-1]), provision=tot(S, "provision"), new_arrears=tot(S, "new_arrears"))
pd.DataFrame([head]).round(10).to_csv(O / "Headline_Rederived.csv", index=False)
cum = pd.read_csv(I / "Cumulative_2027_2055.csv").set_index("case").loc["STANDARD"]
for k, c in (("approved", "approved_nfc"), ("executed", "executed_nfc"), ("repaid", "principal_repaid"), ("provision", "provision"), ("new_arrears", "new_arrears")):
    chk("headline_%s_vs_delivered_cumulative" % k, head[k] - float(cum[c]), TOL)
chk("incremental_close = executed - repaid", float(S.incremental_loans_close.iloc[-1]) - (head["executed"] - head["repaid"]), TOL)
chk("arrears_close == incremental_close (2055)", float(S.arrears_close.iloc[-1] - S.incremental_loans_close.iloc[-1]), TOL, "every outstanding incremental dollar is past due")
chk("provision == 0.5 * cumulative new arrears", head["provision"] - 0.5 * head["new_arrears"], TOL, "loss_given_arrears=0.5 (diagnostic assumption)")
info("approved but not executed (cumulative)", head["approved"] - head["executed"], "approval not used after supply allocation (3.86 trn)")
chk("deposits_created == executed", float((S.deposits_created - S.executed_total).abs().max()), TOL)
chk("deposits_destroyed == principal_repaid", float((S.deposits_destroyed - S.principal_repaid).abs().max()), TOL)
chk("HH incremental credit zero", float(S.executed_hh.abs().sum()), TOL)
chk("CAPITAL == STANDARD (credit columns)", float((cases["CAPITAL"][["executed_nfc", "principal_nfc", "arrears_close"]] - S[["executed_nfc", "principal_nfc", "arrears_close"]]).abs().max().max()), TOL, "capital tightening non-binding")
chk("Overdue within principal (arrears<=inc) every year", float((S.arrears_close - S.incremental_loans_close).clip(lower=0).max()), TOL)

# ---- 2. replay of the pooled rule with funds inferred from the reported repayments
rows = []; inc = 0.0; arr = 0.0
for _, r in S.iterrows():
    if r.year == 2026: continue
    due = min(inc - arr, inc / 5.0) + arr
    paid = r.principal_nfc
    binding = paid < due - 1e-9
    funds = paid if binding else np.inf
    o = pool_step(inc, arr, funds)
    rows.append(dict(year=int(r.year), inc_open=inc, arrears_open=arr, scheduled_replay=o["scheduled"], scheduled_reported=r.scheduled_due, due_replay=o["due"],
                     paid_replay=o["paid"], paid_reported=r.principal_nfc, funds_binding=binding,
                     funds_implied=(paid if binding else np.nan), draw=r.executed_nfc,
                     arrears_close_replay=o["arrears_close"], arrears_close_reported=r.arrears_close, new_arrears_replay=o["new_arrears"],
                     new_arrears_reported=r.new_arrears, provision_replay=o["provision"], provision_reported=r.provision))
    inc = o["inc_close"] + r.executed_nfc; arr = o["arrears_close"]
    rows[-1]["inc_close_replay"] = inc; rows[-1]["inc_close_reported"] = r.incremental_loans_close
T = pd.DataFrame(rows); T.to_csv(O / "Annual_Trace_STANDARD.csv", index=False, float_format="%.10g")
for a, b in (("scheduled_replay", "scheduled_reported"), ("paid_replay", "paid_reported"), ("arrears_close_replay", "arrears_close_reported"),
             ("new_arrears_replay", "new_arrears_reported"), ("provision_replay", "provision_reported"), ("inc_close_replay", "inc_close_reported")):
    chk("replay %s vs delivered" % a, float((T[a] - T[b]).abs().max()), 1e-6)

# ---- 3. contractual (cohort) vs pooled schedule: what 'maturity=5' means in the fixed rule
draws = {int(r.year): float(r.executed_nfc) for _, r in S.iterrows() if r.executed_nfc > 0}
years = list(range(2027, 2056))
sched = []
for y in years:
    contract = sum(p / 5.0 for yo, p in draws.items() if 1 <= y - yo <= 5)
    rep = S.loc[S.year == y].iloc[0]
    sched.append(dict(year=y, contract_instalments=contract, pooled_scheduled=float(rep.scheduled_due), draws=draws.get(y, 0.0)))
SC = pd.DataFrame(sched); SC["contract_cum"] = SC.contract_instalments.cumsum(); SC["pooled_cum"] = SC.pooled_scheduled.cumsum()
SC.to_csv(O / "Contract_vs_Pooled_Schedule.csv", index=False, float_format="%.10g")
info("contract total instalments over life", float(SC.contract_instalments.sum()), "equals executed principal (5y equal instalments) = %.4f" % head["executed"])
info("pooled scheduled total (with arrears)", float(SC.pooled_scheduled.sum()), "pooled rule schedules 20% of remaining performing balance each year")
# pooled rule with ample funds: remaining after 5 years of a single loan
b = 100.0; s_ = 0.0
for k in range(5):
    o = pool_step(b, 0.0, 1e9); b = o["inc_close"]
info("pooled rule, ample funds: balance left of a 100 loan after 5 years", b, "0.8^5*100=32.77 -> the declining-balance rule does not extinguish a 5-year loan in 5 years")
chk("pooled 5y residual == 100*0.8^5", b - 100 * 0.8 ** 5, 1e-9)

# ---- 4. NFC borrower-side cash (fixed CONTROL run; the STANDARD borrower ledger is not in the delivery)
ep = pd.read_csv(R / "Results" / "enterprise_profit.csv"); nf = ep[ep.sector == "NFC"].set_index("year")
led = pd.read_csv(R / "Results" / "ledger.csv"); led["un"] = led.accrued - led.paid
rec = led[led.payee == "NFC"]; pay = led[led.payer == "NFC"]
nc = pd.DataFrame(index=sorted(led.year.unique()))
nc["rec_accrued"] = rec.groupby("year").accrued.sum(); nc["rec_unpaid"] = rec.groupby("year").un.sum()
nc["pay_accrued"] = pay.groupby("year").accrued.sum(); nc["pay_unpaid"] = pay.groupby("year").un.sum()
nc["rec_unpaid_ROW"] = rec[rec.payer == "ROW"].groupby("year").un.sum(); nc["rec_unpaid_CLR"] = rec[rec.payer == "CLR"].groupby("year").un.sum()
nc["rec_unpaid_SS"] = rec[rec.payer.str.startswith("SS")].groupby("year").un.sum()
nc = nc.fillna(0.0)
nc["accrual_margin"] = nc.rec_accrued - nc.pay_accrued
nc["net_cash_ledger"] = (nc.rec_accrued - nc.rec_unpaid) - (nc.pay_accrued - nc.pay_unpaid)
nc["deposits_open_control"] = nf.deposits_open; nc["deposits_close_control"] = nf.deposits_close
nc["delta_deposits"] = nc.deposits_close_control - nc.deposits_open_control
nc["old_net_cash_control"] = nf.old_net_cash
nc["cash_identity_residual"] = nc.delta_deposits - nc.net_cash_ledger - nc.old_net_cash_control.fillna(0.0)
nc["row_share_of_unpaid_receipts"] = nc.rec_unpaid_ROW / nc.rec_unpaid.replace(0, np.nan)
nc.index.name = "year"; nc.to_csv(O / "NFC_Cash_Control.csv", float_format="%.10g")
nn = nc.loc[2027:2055]
info("NFC deposit change minus (same-year ledger net cash + old-arrears cash), max abs, CONTROL 2027-2055", float(nn.cash_identity_residual.abs().max()), "old-arrears cash (old_net_cash 0.13-0.56 in 2028-2031) explains most; 0.055 left in 2031 stays unexplained (no tolerance asserted)")
info("NFC legacy cash burned 2027-2042 (CONTROL)", float(nn.loc[2027:2042].delta_deposits.sum()), "opening buffer = BOJ NFC deposits 367.97 (observed)")
info("NFC unpaid receipts 2027-2042 cumulative", float(nn.loc[2027:2042].rec_unpaid.sum()), "")
info("  of which ROW", float(nn.loc[2027:2042].rec_unpaid_ROW.sum()), "ROW has no financial account in the settlement engine (FCE report)")
info("NFC accrual margin 2027 / 2043 / 2055", "%.2f / %.2f / %.2f" % (nn.accrual_margin[2027], nn.accrual_margin[2043], nn.accrual_margin[2055]), "receipts accrued - payments accrued (before unpaid)")
cc = nc.loc[2043:2055]
info("NFC deposits at zero from", int(nn.index[(nn.deposits_close_control.abs() < 1e-6)].min()), "CONTROL")

# funds actually available to the borrower (opening deposits): reported binding years vs CONTROL path
fund_cmp = []
for _, r in T.iterrows():
    y = int(r.year); ctrl = float(nf.deposits_open.get(y, np.nan))
    fund_cmp.append(dict(year=y, due=r.due_replay, paid=r.paid_reported, funds_implied=r.funds_implied, control_open_deposits=ctrl,
                         funds_ge_due=(not r.funds_binding), coverage_control_deposits_over_due=(ctrl / r.due_replay if r.due_replay > 0 else np.nan)))
FC = pd.DataFrame(fund_cmp); FC.to_csv(O / "Repayment_Funds_vs_Due.csv", index=False, float_format="%.10g")
b = FC[FC.funds_implied.notna()]
info("funds implied (STANDARD) vs CONTROL opening deposits where binding", float((b.funds_implied - b.control_open_deposits).abs().max()), "STANDARD borrower deposit path ~= CONTROL path (0.3 diff in 2042)")

# ---- 5. screening vs cash: what the borrower limit measures
sc = []
for _, r in S.iterrows():
    y = int(r.year)
    if y < 2035 or y > 2046: continue
    base = float(nf.entrepreneurial_profit.get(y, np.nan) - nf.tax_accrued.get(y, np.nan) + nf.cfc.get(y, np.nan))
    sc.append(dict(year=y, nfc_base_control=base, lev=6.0, cap_borrower_reported=r.cap_borrower_nfc, cap_implied_by_6x_base=6 * base,
                   executed=r.executed_nfc, incremental_close=r.incremental_loans_close, debt_service_due=float(T.loc[T.year == y, "due_replay"].iloc[0]) if y in set(T.year) else np.nan,
                   service_over_base=(float(T.loc[T.year == y, "due_replay"].iloc[0]) / base if y in set(T.year) and base else np.nan),
                   opening_deposits_control=float(nf.deposits_open.get(y, np.nan)), accrual_margin_control=float(nc.accrual_margin.get(y, np.nan))))
pd.DataFrame(sc).to_csv(O / "Screening_vs_Cash.csv", index=False, float_format="%.10g")

# ---- 6. investment return link (fixed delivered aggregates, STANDARD minus CONTROL)
A = ann.set_index(["case", "year"])
st = A.loc["STANDARD"]; ct = A.loc["CONTROL"]
d = pd.DataFrame(dict(d_real_gdp=st.real_gdp - ct.real_gdp, d_nominal_gdp=st.gdp_nominal - ct.gdp_nominal, d_I_firm=st.I_firm - ct.I_firm,
                      d_capital_close=st.capital_close - ct.capital_close, d_nominal_tax=st.nominal_tax - ct.nominal_tax, d_gni=st.gni_diagnostic - ct.gni_diagnostic)).loc[2027:2055]
d["nfc_os_share_of_gdp_control"] = (nf.os_net / ct.gdp_nominal).reindex(d.index)
d["d_nfc_os_est_diagnostic"] = d.d_nominal_gdp * d.nfc_os_share_of_gdp_control
d["nfc_gross_os_share_of_gdp_control"] = (nf.os_gross / ct.gdp_nominal).reindex(d.index)
d["d_nfc_gross_os_est_diagnostic"] = d.d_nominal_gdp * d.nfc_gross_os_share_of_gdp_control
d["executed_nfc"] = S.set_index("year").executed_nfc.reindex(d.index); d["repaid"] = S.set_index("year").principal_nfc.reindex(d.index)
d.index.name = "year"; d.to_csv(O / "Investment_Return_Link.csv", float_format="%.10g")
info("cum d_nominal_gdp 2027-2055", float(d.d_nominal_gdp.sum()), "STANDARD - CONTROL (fixed delivered aggregate)")
info("cum NFC OS increment estimate (diagnostic, share held at CONTROL)", float(d.d_nfc_os_est_diagnostic.sum()), "assumption: NFC keeps its CONTROL OS share of the nominal GDP increment; not a model output")
info("cum NFC gross OS (incl. CFC) increment estimate (diagnostic)", float(d.d_nfc_gross_os_est_diagnostic.sum()), "same assumption, gross of capital consumption; CFC is cash for replacement, not free surplus")
info("cum executed principal", float(d.executed_nfc.sum()), "")
info("first year d_nominal_gdp > 0", int(d.index[d.d_nominal_gdp > 0].min()) if (d.d_nominal_gdp > 0).any() else -1, "")

# ---- 7. diagnostics (single change at a time; funds proxy = CONTROL opening NFC deposits)
P = {int(y): max(0.0, float(v)) for y, v in nf.deposits_open.items()}
def run_pool(funds_by_year, draws, maturity=5.0):
    inc = arr = 0.0; out = []
    for y in range(2027, 2056):
        o = pool_step(inc, arr, funds_by_year(y), maturity)
        out.append(dict(year=y, due=o["due"], paid=o["paid"], arrears_close=o["arrears_close"], new_arrears=o["new_arrears"], provision=o["provision"], draw=draws.get(y, 0.0)))
        inc = o["inc_close"] + draws.get(y, 0.0); arr = o["arrears_close"]
        out[-1]["inc_close"] = inc
    return pd.DataFrame(out)
def run_cohort(funds_by_year, draws, term=5):
    st_ = cohort_new(); out = []
    for y in range(2027, 2056):
        o, st_ = cohort_step(st_, y, draws.get(y, 0.0), funds_by_year(y), term)
        o["year"] = y; out.append(o)
    return pd.DataFrame(out)
def summ(df, label, extra=""):
    return dict(diagnostic=label, repaid=float(df.paid.sum()), arrears_2055=float(df.arrears_close.iloc[-1]), outstanding_2055=float(df.inc_close.iloc[-1]),
                cum_provision=float(df.provision.sum()), first_arrears_year=int(df.year[df.arrears_close > 1e-9].min()) if (df.arrears_close > 1e-9).any() else -1, note=extra)
rows_ = []; annual = {}
D0 = run_pool(lambda y: P.get(y, 0.0), draws); annual["D0_pooled_CONTROL_deposits"] = D0
rows_.append(summ(D0, "D0 pooled rule, funds = CONTROL opening NFC deposits (proxy)", "replicates delivered pattern; reported: repaid 66.80, arrears 135.95"))
D0b = run_pool(lambda y: np.inf, draws); annual["D1_pooled_ample_funds"] = D0b
rows_.append(summ(D0b, "D1 pooled rule, funds unlimited (bound: arrears due to funds only)", "no funds are created in any model; upper bound of contract service"))
D2 = run_cohort(lambda y: P.get(y, 0.0), draws); annual["D2_cohort_CONTROL_deposits"] = D2
rows_.append(summ(D2, "D2 cohort contract (5 equal instalments), funds = CONTROL opening deposits", "schedule definition only"))
D3 = run_cohort(lambda y: np.inf, draws); annual["D3_cohort_ample_funds"] = D3
rows_.append(summ(D3, "D3 cohort contract, funds unlimited", "all principal extinguished by 2047 if funds available"))
cap = lambda y: P.get(y, 0.0) + max(0.0, float(nc.accrual_margin.get(y, 0.0)))
D4 = run_cohort(cap, draws); annual["D4_cohort_deposits_plus_accrual_margin"] = D4
rows_.append(summ(D4, "D4 cohort contract, funds = opening deposits + positive CONTROL accrual margin (static capacity probe)", "margin is accrual receipts-payments before unpaid; capex displacement and macro feedback NOT computed"))
rec_all = nc.rec_accrued - nc.pay_accrued
for sm in (0.0,):
    pass
cumrow = nc.rec_unpaid_ROW.cumsum().shift(1).fillna(0.0)
D5 = run_cohort(lambda y: P.get(y, 0.0) + float(cumrow.get(y, 0.0)), draws); annual["D5_cohort_deposits_plus_cum_ROW_unpaid"] = D5
rows_.append(summ(D5, "D5 attribution probe: cohort contract, funds = deposits + cumulative ROW-unpaid receipts to t-1", "NOT a candidate: shows the ROW financial-account hole alone exceeds the shortfall; auto BOP funding stays zero; no funds created in any model"))
for name, df in annual.items():
    df.to_csv(O / ("Diag_" + name + ".csv"), index=False, float_format="%.10g")
pd.DataFrame(rows_).to_csv(O / "Diagnostics_Summary.csv", index=False, float_format="%.10g")
chk("D0 proxy replay arrears vs reported (diagnostic tolerance 1.0)", float(D0.arrears_close.iloc[-1] - S.arrears_close.iloc[-1]), 1.0, "proxy funds differ from realised by 0.3 in 2042")
chk("D3 cohort ample: arrears 0 and balance 0 at 2055", float(D3.inc_close.iloc[-1] + D3.arrears_close.iloc[-1]), 1e-9)

# ---- 8. forward service-coverage gap at origination (screening definition vs cash)
cov = []
for y0 in sorted(draws):
    hist = {k: v for k, v in draws.items() if k <= y0}
    for t in range(y0 + 1, y0 + 6):
        svc = sum(p / 5.0 for yo, p in hist.items() if 1 <= t - yo <= 5)
        cov.append(dict(origination_year=y0, test_year=t, contract_service_of_cohorts_to_date=svc, control_opening_deposits=P.get(t, 0.0),
                        covered_by_deposits=svc <= P.get(t, 0.0) + 1e-9))
CV = pd.DataFrame(cov); CV.to_csv(O / "Forward_Coverage_Gap.csv", index=False, float_format="%.10g")
g = CV[~CV.covered_by_deposits].groupby("origination_year").test_year.min()
info("first origination year whose forward service is not covered by deposits", int(g.index.min()) if len(g) else -1, "%s" % g.to_dict())

# ---- 9. cause decomposition of the overdue principal (ordered attribution; fixed-input probes, not causal estimates of macro effects)
unpaid = float(S.arrears_close.iloc[-1]); Dm = {r["diagnostic"][:2]: r for r in rows_}
bind = T[T.funds_binding]
dec = [
 dict(layer="A. Overdue principal 2055 (delivered)", amount=unpaid, class_="fact", basis="Credit_Annual STANDARD 2055; = sum of unpaid scheduled instalments in funds-binding years 2042-2047 (re-derived, diff 0)"),
 dict(layer="B. Executed principal / repaid / overdue", amount=head["executed"], class_="fact", basis="202.75 = repaid %.2f + overdue %.2f" % (head["repaid"], unpaid)),
 dict(layer="C. Effect of schedule definition (pooled 1/5-of-balance vs cohort 5 equal instalments), same funds proxy", amount=Dm["D2"]["arrears_2055"] - Dm["D0"]["arrears_2055"], class_="calculation structure", basis="D2-D0 arrears (proxy funds); negative = cohort contract leaves less overdue because more is repaid while deposits exist"),
 dict(layer="D. Pooled rule leaves unextinguished balance even with ample funds (not overdue)", amount=Dm["D1"]["outstanding_2055"], class_="calculation structure", basis="5-year loan retains 32.8% after 5 years; 7.34 still outstanding in 2055"),
 dict(layer="E. Overdue attributable to repayment funds being below contractual service (cohort contract, funds proxy)", amount=Dm["D2"]["arrears_2055"], class_="funds shortage (mixed, see F-H)", basis="all contractual arrears arise only where opening deposits < due (2042-)"),
 dict(layer="F. Of E: still unpaid after also counting the positive accrual margin (static capacity probe)", amount=Dm["D4"]["arrears_2055"], class_="economic capacity (CONTROL economy)", basis="accrual margin 4.8 (2043) falling to negative; capex displacement not computed"),
 dict(layer="G. Of E: closed by the margin probe", amount=Dm["D2"]["arrears_2055"] - Dm["D4"]["arrears_2055"], class_="ordering/definition of repayment funds", basis="current-year margin is excluded from the fixed 'opening deposits' funds definition"),
 dict(layer="H. Attribution probe: unpaid receipts from ROW 2027-2042 vs legacy cash burned", amount=float(nn.loc[2027:2042].rec_unpaid_ROW.sum()), class_="structural (ROW financial account absent)", basis="exceeds the %.1f burn of the opening buffer; with D5 funds the overdue would be %.2f (probe only, no funds created)" % (-float(nn.loc[2027:2042].delta_deposits.sum()), Dm["D5"]["arrears_2055"])),
 dict(layer="I. Not identified", amount=np.nan, class_="unidentified", basis="STANDARD borrower-side ledger/deposits not delivered; use of loan proceeds; 2043 household consumption step (-23.5) in CONTROL; interest on arrears (rates are zero in the native bridge)"),
]
pd.DataFrame(dec).to_csv(O / "Cause_Decomposition.csv", index=False, float_format="%.10g")
chk("executed = repaid + overdue", head["executed"] - head["repaid"] - unpaid, 1e-9)
chk("sum of new arrears == overdue", head["new_arrears"] - unpaid, 1e-9)
# scale independence: loan size vs year funds run out
sc2 = []
for c, d in cases.items():
    fy = d[(d.new_arrears > 1e-9)]
    sc2.append(dict(case=c, executed=float(d.executed_nfc.sum()), repaid=float(d.principal_nfc.sum()), overdue_2055=float(d.arrears_close.iloc[-1]),
                    first_arrears_year=int(fy.year.min()) if len(fy) else -1, overdue_share_of_executed=(float(d.arrears_close.iloc[-1]) / float(d.executed_nfc.sum()) if d.executed_nfc.sum() > 0 else np.nan)))
pd.DataFrame(sc2).to_csv(O / "Scale_Independence.csv", index=False, float_format="%.10g")

pd.DataFrame(checks).to_csv(O / "Checks.csv", index=False, float_format="%.10g")
print(pd.DataFrame(checks)[["check", "value", "result"]].to_string())
print(pd.DataFrame(rows_).round(2).to_string())
print(pd.DataFrame(dec).round(3).to_string())
