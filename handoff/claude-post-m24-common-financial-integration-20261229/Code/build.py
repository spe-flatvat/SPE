"""Comparison, ledgers and policy gaps (reads originals only).
usage: python -I -B build.py OUT_DIR PANEL_PY ARM=RAWDIR:PREFIX ...
PREFIX "" means the raw folder names are the case tags themselves (fixed B0), otherwise <PREFIX>_<tag>."""
import subprocess, sys
from pathlib import Path
import numpy as np, pandas as pd

out, panel_py = map(Path, sys.argv[1:3])
POL = ("SQ", "F", "N3")
MAIN = [f"{g}_{c}_P_{p}" for g in ("GM", "G0") for c in ("PZ", "CP", "TW", "NA") for p in POL]
runs = []
for spec in sys.argv[3:]:
    arm, rest = spec.split("=", 1)
    raw, prefix = rest.rsplit(":", 1)
    for c in MAIN:
        d = Path(raw) / (f"{prefix}_{c}" if prefix else c)
        if (d / "Kernel_ON_Annual.csv").exists():
            runs.append((arm, c, d))
tmp = out / "Annual_Comparison.csv"
subprocess.run([sys.executable, "-I", "-B", str(panel_py), str(tmp), *[f"{a}|{c}={p}" for a, c, p in runs]], check=True)
P = pd.read_csv(tmp, keep_default_na=False, na_values=[""])
P[["arm", "case"]] = P.pop("case").str.split("|", expand=True)


def read(path, n):
    return pd.read_csv(path / (n + ".csv"), keep_default_na=False, na_values=[""], low_memory=False)


def ledgers(path):
    """External settlement and bank liquidity ledgers of one run."""
    f = read(path, "ROW_Funding").set_index("year")
    ex = read(path, "External_Finance_Annual").groupby("year")[["closing_export_claim"]].sum()
    conv = read(path, "External_Acquisitions")
    a = pd.DataFrame(index=ex.index)
    a["export_claim"] = ex.closing_export_claim
    for c in ("request", "issue", "hh_issue", "nfc_issue", "fin_issue", "nfc_cash_credit", "hh_free", "nfc_free", "fin_free",
              "coupon_paid", "coupon_overdue", "row_bond_face", "hh_bond_face", "nfc_bond_face", "fin_bond_face",
              "hh_demand_prior", "fa_limit", "hh_quota_bid", "hh_bid", "nfc_quota_bid", "nfc_bid", "fin_quota_bid", "fin_bid"):
        a["row_" + c] = f[c] if c in f else np.nan
    cr = read(path, "Credit_Annual").set_index("year")
    b = pd.DataFrame(index=cr.index)
    b["settlement_cash_proxy"] = cr.reserves_close
    b["deposits"] = cr.deposits_close
    b["equity"] = cr.equity_close
    sb = read(path, "Sector_Book")   # opening holding of the BANK sector = previous year-end asset
    held = sb[(sb.sector == "BANK") & (sb.instrument == "BOND")].set_index("year").asset.shift(1)
    b["bank_gov_bonds_open"] = held
    for c in ("cb_need", "cb_need_private", "cb_need_for_government", "cb_draw", "cb_interest", "cb_loan_close", "cb_collateral_capacity"):
        b[c] = cr[c] if c in cr else 0.
    b["cb_reason"] = cr.cb_reason if "cb_reason" in cr else ""
    b["pledged_bonds"] = b.cb_draw.fillna(0.) / .93
    b["unencumbered_bonds"] = b.bank_gov_bonds_open - b.pledged_bonds
    b["rate_risk_ratio_d4"] = b.bank_gov_bonds_open * 4 * .01 / b.equity   # indicator only: loss of a 1 % parallel rise over capital
    b["credit_approved"] = cr.approved_total
    return pd.concat([a.join(b, how="outer")], axis=1).rename_axis("year").reset_index()


L = pd.concat([ledgers(p).assign(arm=a, case=c) for a, c, p in runs])
L = L[["arm", "case", "year"] + [c for c in L.columns if c not in ("arm", "case", "year")]]
L.to_csv(out / "Settlement_Liquidity_Ledger.csv", index=False)
P = P.merge(L[["arm", "case", "year", "export_claim", "row_hh_issue", "row_nfc_issue", "row_fin_issue", "row_issue", "row_nfc_cash_credit",
               "bank_gov_bonds_open", "cb_draw", "cb_need_for_government", "rate_risk_ratio_d4", "settlement_cash_proxy"]],
            on=["arm", "case", "year"], how="left")
drop = [c for c in ("C_hh", "I_nom", "I_firm_nom", "os_total", "gov_rate", "f_binding", "credit_binding", "P_wage") if c in P]
P = P.drop(columns=drop)
P = P[["arm", "case", "year"] + [c for c in P.columns if c not in ("arm", "case", "year")]]
P.to_csv(tmp, index=False)


def first(s):
    s = s[s]
    return int(s.index[0]) if len(s) else ""


S, D = [], []
for (arm, case), g in P.groupby(["arm", "case"], sort=False):
    g = g.set_index("year").sort_index()
    y = g.loc[2027:]
    d = g.rgdp.pct_change() * 100
    w = int(d.loc[2040:].idxmin()); wa = int(d.loc[2027:].idxmin())
    base = dict(arm=arm, case=case, growth=case[:2], crisis=case.split("_")[1], policy=case.rsplit("_", 1)[1])
    col = lambda n: y[n].sum() if n in y else np.nan
    last = lambda n: g[n].get(2055, np.nan) if n in g else np.nan
    S.append(dict(base, real_gdp_2055=g.rgdp[2055], nominal_gdp_2055=g.ngdp[2055], real_gdp_cum=col("rgdp"), nominal_gdp_cum=col("ngdp"),
                  worst_rate_2040on=d[w], worst_rate_all=d[wa], real_consumption_market_2055=last("market_vol"),
                  hh_consumption_accrual_cum=col("h_accrual_consumption"), hh_consumption_cash_cum=col("h_cash_living"),
                  hh_cash_receipts_cum=col("h_cash_receipts"), hh_disposable_accrual_cum=col("h_accrual_disposable_income"),
                  firm_formation_cum=col("firm_formation"), capital_2055=last("K_close"), credit_approval_cum=col("f_credit_approval"),
                  dividends_declared_cum=col("n_dividend_declared"), dividends_paid_cum=col("n_explicit_dividend_paid"),
                  export_claim_2055=last("export_claim"), export_recovered_cum=col("row_nfc_cash_credit"),
                  row_hh_buy_cum=col("row_hh_issue"), row_nfc_buy_cum=col("row_nfc_issue"), row_fin_buy_cum=col("row_fin_issue"),
                  settlement_cash_2055=last("settlement_cash_proxy"), bank_gov_bonds_2055=last("bank_gov_bonds_open"),
                  cb_draw_2055=last("cb_draw"), cb_draw_max=y.cb_draw.max(), cb_need_for_government_cum=col("cb_need_for_government"),
                  rate_risk_ratio_max=y.rate_risk_ratio_d4.max(), bank_capital_ratio_min=y.bank_cap_ratio.min(),
                  gov_debt_2055=last("gov_debt"), gov_interest_cum=col("gov_interest"), gov_arrears_2055=last("gov_arrears"),
                  row_arrears_2055=last("row_arrears"), total_unpaid_2055=last("total_unpaid"), nfc_arrears_2055=last("arrears_nfc"),
                  f_planned_cum=col("F_planned_rebate") + (col("F_planned_repayment") if "F_planned_repayment" in y else 0.),
                  f_rebate_cash_cum=col("F_rebate_cash_paid"), f_repayment_cum=col("F_repayment_paid"), f_deferred_2055=last("F_deferred_balance")))
    short = y.f_credit_approval < y.f_credit_request - 1e-6
    liq = short & ((y.f_credit_approval - y.f_bank_liquidity_capacity).abs() < 1e-6)
    bor = short & ((y.f_credit_approval - y.f_bank_borrower_capacity).abs() < 1e-6)
    disaster = [2035] if False else []
    D.append(dict(base, worst_year_2040on=w, worst_rate_2040on=d[w], worst_year_all=wa, worst_rate_all=d[wa],
                  years_below_minus_2=" ".join(str(int(t)) for t in d.loc[2027:][d.loc[2027:] < -2.].index),
                  first_credit_cut_by_liquidity=first(liq), first_credit_cut_by_borrower=first(bor),
                  first_gov_arrears_over_10=first(y.gov_arrears > 10.), first_nfc_arrears_over_1=first(y.arrears_nfc > 1.),
                  first_export_claim_over_50=first(y.export_claim > 50.), first_investment_shortfall_over_1=first(y.inv_wanted - y.inv_financed > 1.)))
S = pd.DataFrame(S); D = pd.DataFrame(D)
# share of identified export claims collected in cash, 2027-55 (recovered / (recovered + still outstanding in 2055))
S["export_recovery_share"] = S.export_recovered_cum / (S.export_recovered_cum + S.export_claim_2055)
S.to_csv(out / "Case_Summary.csv", index=False); D.to_csv(out / "Drop_Ledger.csv", index=False)
num = [c for c in S.columns if c not in ("arm", "case", "growth", "crisis", "policy")]
b = S[S.arm == "B0"].set_index("case")[num]
eff = [dict(arm=r["arm"], case=r["case"], **{k: r[k] - b.loc[r["case"], k] for k in num})
       for r in S[S.arm != "B0"].to_dict("records")]
pd.DataFrame(eff).to_csv(out / "Effects_vs_B0.csv", index=False)
gap = []
ix = S.set_index(["arm", "case"])
for (arm, case) in ix.index:
    p = case.rsplit("_", 1)[1]
    sq = (arm, case.rsplit("_", 1)[0] + "_SQ")
    if p == "SQ" or sq not in ix.index:
        continue
    gap.append(dict(arm=arm, case=case, minus="SQ", **{k: ix.loc[(arm, case), k] - ix.loc[sq, k]
                    for k in ("real_gdp_2055", "real_gdp_cum", "nominal_gdp_cum", "worst_rate_2040on", "hh_consumption_accrual_cum",
                              "firm_formation_cum", "gov_debt_2055", "gov_arrears_2055", "gov_interest_cum", "total_unpaid_2055",
                              "f_rebate_cash_cum", "f_deferred_2055")}))
pd.DataFrame(gap).to_csv(out / "Policy_Gaps.csv", index=False)
print(len(S), "runs summarised")
