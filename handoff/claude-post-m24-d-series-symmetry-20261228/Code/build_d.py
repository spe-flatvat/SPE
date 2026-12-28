"""Comparison tables of the D series (reads originals only).
usage: python -I -B build_d.py M24AT_RAW C_RAW D_RAW OUT_DIR PANEL_PY
B0 = fixed M24at originals, C2 = reused C-series originals (75b0db5), others = this delivery."""
import subprocess, sys
from pathlib import Path
import numpy as np, pandas as pd

at, c_raw, d_raw, out, panel_py = map(Path, sys.argv[1:])
POL = ("SQ", "F", "N3")
MAIN = [f"{g}_{c}_P_{p}" for g in ("GM", "G0") for c in ("PZ", "CP", "TW", "NA") for p in POL]
runs = [("B0", c, at / c) for c in MAIN]
runs += [("C2", c, c_raw / f"C2_{c}") for c in MAIN if c.startswith(("GM_PZ", "GM_CP"))]
runs += [(d.name.split("_", 1)[0], d.name.split("_", 1)[1], d) for d in sorted(d_raw.iterdir()) if d.is_dir()]
tmp = out / "Annual_Comparison.csv"
subprocess.run([sys.executable, "-I", "-B", str(panel_py), str(tmp), *[f"{a}|{c}={p}" for a, c, p in runs]], check=True)
P = pd.read_csv(tmp, keep_default_na=False, na_values=[""])
P[["arm", "case"]] = P.pop("case").str.split("|", expand=True)


def extra(path):
    r = lambda n: pd.read_csv(path / (n + ".csv"), keep_default_na=False, na_values=[""], low_memory=False)
    x = r("External_Finance_Annual").groupby("year").closing_export_claim.sum()
    f = r("ROW_Funding").groupby("year")[["hh_issue", "nfc_issue", "fin_issue"]].sum()
    return pd.DataFrame({"export_claim": x, "row_hh_buy": f.hh_issue, "row_nfc_buy": f.nfc_issue, "row_fin_buy": f.fin_issue})


E = pd.concat([extra(p).reset_index().assign(arm=a, case=c) for a, c, p in runs])
P = P.merge(E, on=["arm", "case", "year"], how="left")
drop = [c for c in ("C_hh", "I_nom", "I_firm_nom", "os_total", "gov_rate", "f_binding", "credit_binding", "P_wage") if c in P]
P = P.drop(columns=drop)
P = P[["arm", "case", "year"] + [c for c in P.columns if c not in ("arm", "case", "year")]]
P.to_csv(tmp, index=False)


def first(s):
    s = s[s]
    return int(s.index[0]) if len(s) else ""


S, D, W = [], [], []
for (arm, case), g in P.groupby(["arm", "case"], sort=False):
    g = g.set_index("year").sort_index()
    y = g.loc[2027:]
    d = g.rgdp.pct_change() * 100
    dn = g.ngdp.pct_change() * 100
    w = int(d.loc[2040:].idxmin()); wa = int(d.loc[2027:].idxmin())
    base = dict(arm=arm, case=case, growth=case[:2], crisis=case.split("_")[1], policy=case.rsplit("_", 1)[1])
    S.append(dict(base, real_gdp_2055=g.rgdp[2055], nominal_gdp_2055=g.ngdp[2055], real_gdp_cum=y.rgdp.sum(), nominal_gdp_cum=y.ngdp.sum(),
                  worst_year_2040on=w, worst_rate_2040on=d[w], worst_year_all=wa, worst_rate_all=d[wa], worst_nominal_rate_2040on=dn.loc[2040:].min(),
                  hh_consumption_accrual_cum=y.h_accrual_consumption.sum(), hh_consumption_cash_cum=y.h_cash_living.sum(),
                  hh_cash_receipts_cum=y.h_cash_receipts.sum(), hh_disposable_accrual_cum=y.h_accrual_disposable_income.sum(),
                  unmet_nominal_cum=y.unmet_nom.sum(), dividends_declared_cum=y.n_dividend_declared.sum(),
                  dividends_paid_cum=y.n_explicit_dividend_paid.sum(), firm_formation_cum=y.firm_formation.sum(), capital_2055=g.K_close[2055],
                  nfc_deposits_2055=g.n_deposits[2055], nfc_loans_2055=g.loans_nfc[2055], nfc_arrears_2055=g.arrears_nfc[2055],
                  gov_debt_2055=g.gov_debt[2055], gov_arrears_2055=g.gov_arrears[2055], row_arrears_2055=g.row_arrears[2055], total_unpaid_2055=g.total_unpaid[2055], gov_interest_cum=y.gov_interest.sum(),
                  bank_capital_ratio_min=y.bank_cap_ratio.min(), bank_liquidity_2055=g.bank_liq[2055], bank_bonds_2055=g.bank_bonds[2055],
                  export_claim_2055=g.export_claim[2055], row_hh_buy_cum=y.row_hh_buy.sum(),
                  f_rebate_cash_cum=y.F_rebate_cash_paid.sum() if "F_rebate_cash_paid" in y else np.nan,
                  f_repayment_cum=y.F_repayment_paid.sum() if "F_repayment_paid" in y else np.nan,
                  f_deferred_2055=g.F_deferred_balance.get(2055, np.nan) if "F_deferred_balance" in g else np.nan))
    short = y.f_credit_approval < y.f_credit_request - 1e-6
    liq = short & ((y.f_credit_approval - y.f_bank_liquidity_capacity).abs() < 1e-6)
    bor = short & ((y.f_credit_approval - y.f_bank_borrower_capacity).abs() < 1e-6)
    D.append(dict(base, worst_year_2040on=w, worst_rate_2040on=d[w], worst_year_all=wa, worst_rate_all=d[wa],
                  years_below_minus_2=" ".join(str(int(t)) for t in d[d < -2.].index),
                  first_credit_cut_by_liquidity=first(liq), first_credit_cut_by_borrower=first(bor),
                  first_gov_arrears_over_10=first(y.gov_arrears > 10.), first_nfc_arrears_over_1=first(y.arrears_nfc > 1.),
                  first_export_claim_over_50=first(y.export_claim > 50.), first_investment_shortfall_over_1=first(y.inv_wanted - y.inv_financed > 1.)))
    if arm in ("B0", "EO"):
        cols = ["rgdp", "capacity", "market_vol", "unmet_nom", "h_cash_receipts", "h_accrual_consumption", "n_os_net", "n_dividend_declared",
                "n_deposits", "f_operating_floor", "f_operating_cash", "f_investment_self_funds", "f_credit_request", "f_credit_approval",
                "f_bank_liquidity_capacity", "f_bank_borrower_capacity", "inv_wanted", "inv_financed", "firm_formation", "K_close",
                "gov_pb", "gov_debt", "gov_interest", "gov_arrears", "row_arrears", "total_unpaid", "arrears_nfc", "bank_cap_ratio", "bank_liq", "export_claim"]
        W.append(g.loc[w - 5:min(w + 5, 2055), cols].reset_index().assign(arm=arm, case=case, worst_year=w))
S = pd.DataFrame(S); D = pd.DataFrame(D)
S.to_csv(out / "Case_Summary.csv", index=False); D.to_csv(out / "Drop_Ledger.csv", index=False)
w = pd.concat(W); w[["arm", "case", "worst_year", "year"] + [c for c in w.columns if c not in ("arm", "case", "worst_year", "year")]].to_csv(out / "Event_Window.csv", index=False)

num = [c for c in S.columns if c not in ("arm", "case", "growth", "crisis", "policy") and "year" not in c]
b = S[S.arm == "B0"].set_index("case")[num]
eff = []
for r in S[S.arm != "B0"].itertuples(index=False):
    d = r._asdict()
    eff.append(dict(arm=r.arm, case=r.case, **{k: d[k] - b.loc[r.case, k] for k in num}))
pd.DataFrame(eff).to_csv(out / "Effects_vs_B0.csv", index=False)
gap = []
ix = S.set_index(["arm", "case"])
for (arm, case) in ix.index:
    p = case.rsplit("_", 1)[1]
    sq = (arm, case.rsplit("_", 1)[0] + "_SQ")
    if p == "SQ" or sq not in ix.index:
        continue
    gap.append(dict(arm=arm, case=case, minus="SQ", **{k: ix.loc[(arm, case), k] - ix.loc[sq, k]
                    for k in ("real_gdp_2055", "real_gdp_cum", "worst_rate_2040on", "hh_consumption_accrual_cum", "gov_debt_2055",
                              "gov_arrears_2055", "total_unpaid_2055", "gov_interest_cum", "nfc_arrears_2055", "capital_2055")}))
pd.DataFrame(gap).to_csv(out / "Policy_Gaps.csv", index=False)
print(len(S), "runs summarised")
