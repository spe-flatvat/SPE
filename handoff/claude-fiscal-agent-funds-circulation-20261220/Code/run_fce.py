"""Staged limited run (SQ C-0.5 peacetime 2026-2055, FIXED M21 agent-ON accrual claims) + cause decomposition + reconciliations.
Usage: python3 -I -B run_fce.py <Work ON Results/ON dir> <Data dir> <Results dir>"""
import sys, itertools, json, collections
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from fce import *; from inputs import *

ON, DATA, RES = sys.argv[1:4]
W = load_work(ON); years = W["years"]
ann = pd.read_csv(f"{ON}/Kernel_ON_Annual.csv").set_index("year")
gdp = ann.gdp_nominal.to_dict()
SH = pd.read_csv(f"{DATA}/SS_Scheme_Allocation_Shares.csv", index_col=0)
GDP2024, ASSIST24, ABROAD24 = 642.4147, 10.1608, 0.5126 + 0.2332      # trn; 2024a1_jp AF15, 2024s6_jp DV47, DV51, DV76
PEN_RES0 = 260.0757                                                     # MHLW_001618016 table 2-1 (total, 100M JPY 2,600,757)
NONCASH = ("imputed_contribution_unclassified_payer",)
uid = unid_ident_factory(gdp, GDP2024, ASSIST24, ABROAD24)

def opening_for(o):
    dep = dict(W["opening"]); fin = {y: dict(W["fin"][y]) for y in years}
    if o.ss_scheme:
        w = SH.contrib_share; ss0 = dep.pop("SS", 0.0)
        for f, n in FUN.items(): dep[n] = ss0 * w[f]
        for y in years:
            v = fin[y].pop("SS", 0.0)
            for f, n in FUN.items():
                if v: fin[y][n] = v * w[f]
    return dep, fin

def run(name, **k):
    o = Opts(**k); dep, fin = opening_for(o)
    e = Engine(W["cy"], fin, dep, o, shares=SH, noncash_items=NONCASH, unid_ident_fn=uid, pension_reserve0=PEN_RES0)
    e.run(years); e.name = name; return e

STAGES = {
 "S0_work_replay": dict(),
 "S1_counterparty_closure_identification": dict(row_fin=True, clr_memo=True, unid_memo=True, noncash=True, unid_ident=True),
 "S2_fiscal_ss_scheme_connection": dict(row_fin=True, clr_memo=True, unid_memo=True, noncash=True, unid_ident=True, ss_scheme=True),
 "S3_settlement_repayment": dict(row_fin=True, clr_memo=True, unid_memo=True, noncash=True, unid_ident=True, repay=True),
 "S4_integrated": dict(row_fin=True, clr_memo=True, unid_memo=True, noncash=True, unid_ident=True, ss_scheme=True, repay=True),
 "S4b_integrated_pension_reserve_scenario": dict(row_fin=True, clr_memo=True, unid_memo=True, noncash=True, unid_ident=True, ss_scheme=True, repay=True, ss_reserve_draw=True),
 "S4c_integrated_floor10pct_sensitivity": dict(row_fin=True, clr_memo=True, unid_memo=True, noncash=True, unid_ident=True, ss_scheme=True, repay=True, floor_frac=0.10),
}
E = {n: run(n, **k) for n, k in STAGES.items()}

def annual(e):
    d = pd.DataFrame(e.rows).fillna(0.0).set_index("year"); d.insert(0, "stage", e.name); return d
for n, e in E.items(): annual(e).to_csv(f"{RES}/Stage_Annual_{n}.csv", float_format="%.10g")
for n in ("S0_work_replay", "S4_integrated"):
    pd.DataFrame(E[n].ledger, columns="year payer payee item accrual_trn paid_trn".split()).to_csv(f"{RES}/Agent_Ledger_{n}.csv", index=False, float_format="%.10g")
for n, e in E.items():
    pd.DataFrame(e.lines, columns="year debtor creditor item accrued_trn unpaid_trn".split()).to_csv(f"{RES}/Settlement_Unpaid_Lines_{n}.csv", index=False, float_format="%.10g")
    if e.repay_lines: pd.DataFrame(e.repay_lines, columns="year_of_repayment debtor creditor item year_of_origin repaid_trn".split()).to_csv(f"{RES}/Repayment_Lines_{n}.csv", index=False, float_format="%.10g")
pd.DataFrame(E["S1_counterparty_closure_identification"].memo, columns="year account debtor creditor item amount_trn kind".split()).to_csv(f"{RES}/Closure_Residual_Memo_S1.csv", index=False, float_format="%.10g")

# ---------- cause decomposition (exact counterfactual / Shapley over the three closure-account treatments)
flags = ("row_fin", "clr_memo", "unid_memo")
def payables_end(e): return sum(l["out"] for l in e.arrears)
cfg = {}
for bits in itertools.product([0, 1], repeat=3):
    k = dict(zip(flags, map(bool, bits))); e = run("cf_" + "".join(map(str, bits)), **k)
    real = sum(l["amount"] for l in e.arrears if l["payer"] not in CLOSURE)
    clo = sum(l["amount"] for l in e.arrears if l["payer"] in CLOSURE)
    byd = collections.defaultdict(float)
    for l in e.arrears: byd[l["payer"]] += l["amount"]
    cfg[bits] = dict(total_payables=real + clo, real_debtors=real, closure_debtors=clo, memo=sum(m[5] for m in e.memo), by=dict(byd))
rows = []
import math
def shap(metric, i):
    v = 0.0
    for S in itertools.product([0, 1], repeat=3):
        if S[i]: continue
        sz = sum(S); w = math.factorial(sz) * math.factorial(2 - sz) / math.factorial(3)
        S2 = list(S); S2[i] = 1
        v += w * (cfg[tuple(S2)][metric] - cfg[S][metric])
    return v
base = cfg[(0, 0, 0)]; full = cfg[(1, 1, 1)]
for m in ("total_payables", "real_debtors", "closure_debtors"):
    for i, f in enumerate(flags): rows.append(dict(metric=m, factor=f, shapley_trn=shap(m, i)))
    rows.append(dict(metric=m, factor="base_Work_replay", shapley_trn=base[m]))
    rows.append(dict(metric=m, factor="remaining_after_all_three", shapley_trn=full[m]))
    rows.append(dict(metric=m, factor="check_base+sum(shapley)-remaining", shapley_trn=base[m] + sum(shap(m, i) for i in range(3)) - full[m]))
pd.DataFrame(rows).to_csv(f"{RES}/Cause_Decomposition_Shapley.csv", index=False, float_format="%.8f")
cf = []
for bits, v in cfg.items():
    r = dict(row_fin=bits[0], clr_memo=bits[1], unid_memo=bits[2], total_payables=v["total_payables"], real_debtors=v["real_debtors"], closure_debtors=v["closure_debtors"], memo_not_payable=v["memo"])
    for s in ("ROW", "CLR", "UNID", "NFC", "SS", "GOV", "NPISH", "HH"): r[f"payable_{s}"] = v["by"].get(s, 0.0)
    cf.append(r)
pd.DataFrame(cf).to_csv(f"{RES}/Cause_Decomposition_Counterfactuals.csv", index=False, float_format="%.8f")

# ---------- Work base decomposition by debtor/creditor/item class (additive, exact)
A = pd.DataFrame(E["S0_work_replay"].lines, columns="year debtor creditor item accrued unpaid".split())
A["debtor_class"] = np.where(A.debtor.isin(CLOSURE), "closure_account", "real_sector")
A.groupby(["debtor_class", "debtor", "item"]).unpaid.sum().reset_index().sort_values("unpaid", ascending=False).to_csv(f"{RES}/Cause_Decomposition_By_Debtor_Item_S0.csv", index=False, float_format="%.8f")
A.groupby(["year", "debtor"]).unpaid.sum().unstack(fill_value=0).to_csv(f"{RES}/Cause_Unpaid_By_Year_Debtor_S0.csv", float_format="%.8f")
A.groupby(["debtor", "creditor"]).unpaid.sum().unstack(fill_value=0).to_csv(f"{RES}/Cause_Unpaid_Debtor_Creditor_Matrix_S0.csv", float_format="%.8f")
# bilateral netting (information only): gross payables vs netted
pair = A.groupby(["debtor", "creditor"]).unpaid.sum()
netted = 0.0
for (d, c), v in pair.items():
    if d < c and (c, d) in pair.index: netted += min(v, pair[(c, d)])
pd.DataFrame([dict(gross_payables=float(A.unpaid.sum()), bilateral_offsettable_amount=netted, net_after_bilateral_netting=float(A.unpaid.sum()) - 2 * netted)]).to_csv(f"{RES}/Cause_Gross_vs_Netted_S0.csv", index=False, float_format="%.8f")

# ---------- SS scheme level (S2 / S4 / S4b) annual
def scheme_table(e):
    L = pd.DataFrame(e.ledger, columns="year payer payee item accrual paid".split())
    out = []
    for s in SS_SCHEMES:
        a_in = L[L.payee == s].groupby("year").accrual.sum(); a_out = L[L.payer == s].groupby("year").accrual.sum()
        p_in = L[L.payee == s].groupby("year").paid.sum(); p_out = L[L.payer == s].groupby("year").paid.sum()
        un = L[L.payer == s].assign(u=lambda d: d.accrual - d.paid).groupby("year").u.sum()
        df = pd.DataFrame(dict(accrual_in=a_in, accrual_out=a_out, cash_in=p_in, cash_out=p_out, unpaid_new=un)).fillna(0.0)
        df["accrual_balance"] = df.accrual_in - df.accrual_out; df["cash_balance"] = df.cash_in - df.cash_out
        df["payables_close"] = [e.rows[y - years[0]].get(f"pay_{s}", 0.0) for y in df.index]
        df["deposit_close"] = [e.rows[y - years[0]].get(f"dep_{s}", 0.0) for y in df.index]
        df.insert(0, "scheme", s); out.append(df)
    return pd.concat(out).reset_index()
for n in ("S2_fiscal_ss_scheme_connection", "S4_integrated", "S4b_integrated_pension_reserve_scenario"): scheme_table(E[n]).to_csv(f"{RES}/SS_Scheme_Annual_{n}.csv", index=False, float_format="%.8f")
pd.DataFrame(E["S4b_integrated_pension_reserve_scenario"].reserve_draw, columns="year scheme drawn_trn".split()).to_csv(f"{RES}/SS_Pension_Reserve_Drawdown_S4b.csv", index=False, float_format="%.8f")

# ---------- fiscal book vs agent ledger reconciliation (S0 accrual, S0 cash, S4 cash)
F = pd.read_csv(f"{ON}/Kernel_ON_Fiscal.csv"); G = F[F.scope == "GENERAL_GOVERNMENT"].set_index("year")
C = F[F.scope.isin(["CENTRAL", "LOCAL", "SOCIAL_SECURITY"])].groupby(["year", "scope"]).primary_expenditure.sum().unstack()
rec = []
tx = W["tx"]
for y in years:
    t = tx[(tx.year == y) & (tx.payer != tx.payee)]
    gov_out = t[(t.payer == "GOV")]; ss_out = t[(t.payer == "SS")]
    prim_gov = gov_out[~gov_out.item.isin(["gg_interest_paid", "gov_to_ss_transfer"])].amount_nominal_trn.sum()
    prim_ss = ss_out[~ss_out.item.isin(["gg_interest_paid"])].amount_nominal_trn.sum()
    intra = gov_out[gov_out.item == "gov_to_ss_transfer"].amount_nominal_trn.sum()
    unid = gov_out[gov_out.item.str.contains("unidentified_payee|unclassified_payee")].amount_nominal_trn.sum()
    tax = t[(t.payee == "GOV") & t.item.isin(["consumption_tax", "other_production_tax", "income_tax", "corporate_tax"])].amount_nominal_trn.sum()
    contrib = t[(t.payee == "SS") & t.item.isin(["employer_contribution", "household_contribution", "imputed_contribution_unclassified_payer"])].amount_nominal_trn.sum()
    othrev = t[(t.payee == "GOV") & t.item.isin(["other_revenue_unclassified_payer"])].amount_nominal_trn.sum()
    sc = float(sum(C.loc[y, c] for c in C.columns)) if y in C.index else np.nan
    r = dict(year=y, fiscal_gg_primary_expenditure=G.loc[y, "primary_expenditure"], agent_accrual_primary_outlay=prim_gov + prim_ss, difference=G.loc[y, "primary_expenditure"] - (prim_gov + prim_ss),
             fiscal_sum_of_scopes_primary_expenditure=sc, intra_government_transfer_gov_to_ss=intra, fiscal_sum_of_scopes_minus_gg=sc - G.loc[y, "primary_expenditure"],
             unidentified_gov_payment=unid, fiscal_gg_primary_revenue=G.loc[y, "primary_revenue"], agent_accrual_revenue_tax_contrib_otherunid=tax + contrib + othrev,
             revenue_difference=G.loc[y, "primary_revenue"] - (tax + contrib + othrev), fiscal_tax=G.loc[y, "tax"], agent_tax=tax,
             fiscal_pb=G.loc[y, "pb"], fiscal_interest_paid=G.loc[y, "interest_paid"], fiscal_net_issuance=G.loc[y, "net_issuance"],
             fiscal_uncovered_need=G.loc[y, "uncovered_need"], fiscal_unallocated_cash=G.loc[y, "unallocated_cash"])
    for n in ("S0_work_replay", "S4_integrated"):
        L = pd.DataFrame(E[n].ledger, columns="year payer payee item accrual paid".split()); L = L[L.year == y]
        gov_ss = L[L.payer.isin(["GOV", "SS", *SS_SCHEMES]) & ~L.item.isin(["gg_interest_paid", "gov_to_ss_transfer"])]
        r[f"cash_primary_outlay_{n[:2]}"] = gov_ss.paid.sum(); r[f"unpaid_primary_outlay_{n[:2]}"] = (gov_ss.accrual - gov_ss.paid).sum()
    rec.append(r)
pd.DataFrame(rec).to_csv(f"{RES}/Fiscal_Agent_Reconciliation_Annual.csv", index=False, float_format="%.8f")

# ---------- aggregate SS funding gap (S0 replay basis) and unidentified/closure stocks
gap = []
Ls = pd.DataFrame(E["S0_work_replay"].ledger, columns="year payer payee item accrual paid".split())
for y in years:
    l = Ls[Ls.year == y]; i_ = l[l.payee == "SS"].accrual.sum(); o_ = l[l.payer == "SS"].accrual.sum()
    gap.append(dict(year=y, ss_accrual_in=i_, ss_accrual_out=o_, ss_accrual_gap=o_ - i_, ss_closing_deposit_S0=E["S0_work_replay"].rows[y - years[0]].get("dep_SS", 0.0) - 0, ss_unpaid_new=sum(x[5] for x in E["S0_work_replay"].lines if x[0] == y and x[1] == "SS")))
pd.DataFrame(gap).to_csv(f"{RES}/SS_Aggregate_Gap_S0.csv", index=False, float_format="%.8f")

# ---------- stage summary (+ interaction)
def summary(e):
    d = annual(e); L = pd.DataFrame(e.ledger, columns="year payer payee item accrual paid".split())
    dem = L[L.item.str.contains("consumption|capex_purchase|gov_goods|ss_inkind|exports")]
    hhin = L[L.payee == "HH"]
    s = dict(stage=e.name, lines=len(e.lines), cumulative_new_unpaid=d.new_unpaid.sum(), cumulative_repaid=d.repaid.sum(), payables_end2055=d.payables_close.iloc[-1],
             payables_real_end2055=sum(l["out"] for l in e.arrears if l["payer"] not in CLOSURE), memo_closure_residual_cum=d.memo_closure_residual.sum(),
             bop_ca_financed_cum=d.bop_ca_financed.sum(), ext_claims_end2055=d.ext_claims_close.iloc[-1],
             demand_items_accrual=dem.accrual.sum(), demand_items_cash_realised=dem.paid.sum(), demand_cash_shortfall=(dem.accrual - dem.paid).sum(),
             hh_cash_receipts=hhin.paid.sum(), hh_accrual_receipts=hhin.accrual.sum(), unid_deposit_end2055=d.dep_UNID.iloc[-1] if "dep_UNID" in d else 0.0,
             noncash_memo_cum=sum(x[4] for x in e.noncash), reserve_drawn_cum=d.reserve_drawn.sum(), negative_funding_cases=int(d.negative_funding_cases.sum()))
    for sct in ("HH", "NFC", "GOV", "SS", "SS_PEN", "SS_MED", "SS_LTC", "SS_OTH", "NPISH"): s[f"payables_end2055_{sct}"] = d.get(f"pay_{sct}", pd.Series([0.0])).iloc[-1]
    return s
S = pd.DataFrame([summary(e) for e in E.values()]); S.to_csv(f"{RES}/Stage_Summary.csv", index=False, float_format="%.8f")
s = S.set_index("stage")
inter = []
for m in ("payables_end2055", "payables_real_end2055", "cumulative_new_unpaid", "demand_cash_shortfall", "hh_cash_receipts"):
    a1, a2, a3, a4 = s.loc["S1_counterparty_closure_identification", m], s.loc["S2_fiscal_ss_scheme_connection", m], s.loc["S3_settlement_repayment", m], s.loc["S4_integrated", m]
    inter.append(dict(metric=m, S0=s.loc["S0_work_replay", m], S1_minus_S0=a1 - s.loc["S0_work_replay", m], S2_minus_S1_scheme_effect=a2 - a1, S3_minus_S1_repayment_effect=a3 - a1,
                      S4_minus_S1_joint=a4 - a1, interaction_joint_minus_sum=(a4 - a1) - (a2 - a1) - (a3 - a1)))
pd.DataFrame(inter).to_csv(f"{RES}/Stage_Interaction.csv", index=False, float_format="%.8f")

# ---------- identity / structural checks
chk = []
def add(name, ok, val, tol): chk.append(dict(check=name, result="PASS" if ok else "FAIL", value=val, tolerance=tol))
e0 = E["S0_work_replay"]; Aw = W["work_arrears"]
add("S0 replay line count equals Work 912", len(e0.lines) == len(Aw) == 912, len(e0.lines), "exact")
add("S0 replay total unpaid equals Work 2946.60", abs(sum(l[5] for l in e0.lines) - Aw.unpaid.sum()) < 1e-6, sum(l[5] for l in e0.lines), "1e-6")
mm = pd.DataFrame(e0.lines, columns="year debtor creditor item accrued unpaid".split()).merge(Aw, on=["year", "debtor", "creditor", "item"], suffixes=("_f", "_w"))
add("S0 replay max line difference", len(mm) == 912 and (mm.unpaid_f - mm.unpaid_w).abs().max() < 1e-9, float((mm.unpaid_f - mm.unpaid_w).abs().max()), "1e-9")
for n, e in E.items():
    L = pd.DataFrame(e.ledger, columns="year payer payee item accrual paid".split())
    cc = (L.groupby("year").apply(lambda d: d.paid.sum()) ).max()
    pay = L.groupby("payer").paid.sum(); rcv = L.groupby("payee").paid.sum()
    add(f"{n}: cash paid by payers equals cash received (total)", abs(pay.sum() - rcv.sum()) < 1e-8, abs(pay.sum() - rcv.sum()), "1e-8")
    p = sum(l["out"] for l in e.arrears); r = sum(e.receivables().values())
    add(f"{n}: payables stock equals receivables stock", abs(p - r) < 1e-9, abs(p - r), "1e-9")
    created = sum(l["amount"] for l in e.arrears); repaid = sum(x[5] for x in e.repay_lines)
    add(f"{n}: payables created - repaid = closing stock", abs(created - repaid - p) < 1e-8, abs(created - repaid - p), "1e-8")
    fin_tot = sum(sum(v.values()) for v in (dict(W["fin"][y]) for y in years))
    dep_sum = sum(v for k, v in e.dep.items()); open_sum = sum(W["opening"].values())
    drawn = sum(x[2] for x in e.reserve_draw)
    ca = sum(r_["bop_ca_financed"] for r_ in e.rows)
    add(f"{n}: deposit identity (sum deposits = opening + financing + BOP deposit creation + reserve sales)", abs(dep_sum - (open_sum + fin_tot + ca + drawn)) < 1e-7, dep_sum - (open_sum + fin_tot + ca + drawn), "1e-7")
    claims = sum(a for y in years for _, _, _, a in e._transform(y, W["cy"][y]) if True)
    add(f"{n}: ledger accrual = transformed claims; accrual - paid = new unpaid + memo", abs(L.accrual.sum() - claims) < 1e-8 and abs((L.accrual.sum() - L.paid.sum()) - (sum(l[5] for l in e.lines) + sum(m[5] for m in e.memo))) < 1e-8, L.accrual.sum() - claims, "1e-8")
    add(f"{n}: negative-funding cases (not forced to zero)", True, len(e.negdep), "information")
tot = {n: sum(a for y in years for _, _, _, a in E[n]._transform(y, W["cy"][y])) for n in E}
add("S1 vs S0 claims differ only by non-cash tagging (imputed contribution)", abs((tot["S0_work_replay"] - tot["S1_counterparty_closure_identification"]) - sum(x[4] for x in E["S1_counterparty_closure_identification"].noncash)) < 1e-8, tot["S0_work_replay"] - tot["S1_counterparty_closure_identification"], "1e-8")
add("S2 scheme split preserves total claims (S2 = S1)", abs(tot["S2_fiscal_ss_scheme_connection"] - tot["S1_counterparty_closure_identification"]) < 1e-8, tot["S2_fiscal_ss_scheme_connection"] - tot["S1_counterparty_closure_identification"], "1e-8")
sh_chk = max(abs(x["shapley_trn"]) for x in rows if x["factor"].startswith("check_"))
add("Shapley additivity: base + sum(phi) = remaining (all metrics)", sh_chk < 1e-9, sh_chk, "1e-9")
pd.DataFrame(chk).to_csv(f"{RES}/Run_Checks.csv", index=False)
print(S.T.to_string()); print(pd.DataFrame(chk).result.value_counts().to_dict())
print(pd.DataFrame(rows).to_string())
