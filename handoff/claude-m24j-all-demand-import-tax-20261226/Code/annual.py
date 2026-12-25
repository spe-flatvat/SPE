"""Annual comparison data builder.  Usage: annual.py RUNS_DIR OUT_DIR CASES_CSV
CASES_CSV columns: case,policy,profile,label (case = run tag after 'X_').  Writes Annual_Comparison.csv (long, one row per case-year)
and Run_Summary.csv.  Missing values stay empty (never imputed)."""
import csv, os, sys
import pandas as pd, numpy as np
runs, out, cases_csv = sys.argv[1:4]
cases = list(csv.DictReader(open(cases_csv, encoding="utf-8")))
def rd(c, f):
    pth = os.path.join(runs, "X_" + c, f + ".csv")
    if not os.path.exists(pth): return None
    d = pd.read_csv(pth)
    if "year" in d.columns:
        d = d[pd.to_numeric(d.year, errors="coerce").notna()].copy(); d["year"] = d.year.astype(int)
    return d
COLS = ["case", "policy", "profile", "year", "gdp_nominal", "gdp_real", "hh_primary_income", "hh_disposable_accrual", "hh_cash_income_Yd", "hh_cash_resource", "hh_consumption", "nfc_capex", "hh_capex", "nfc_deposit",
        "nfc_loans_close", "nfc_credit_demand", "nfc_credit_approved", "bank_liquidity_cap", "bank_liquidity_ratio", "bank_capital_ratio", "fin_deposit", "tax_rate_standard", "tax_rate_food", "nominal_tax",
        "gov_debt_gg", "gov_unfunded_central_local", "gov_payable_close", "all_new_unpaid", "all_repaid", "row_debtor_close", "export_order", "export_new_unpaid", "export_recovery", "row_payment", "row_restricted_deposit",
        "iterations", "max_residual_last_iter", "converged_1e-8"]
rows, summ = [], []
for cs in cases:
    c = cs["case"]
    k = rd(c, "Kernel_ON_Annual"); ca = rd(c, "Cash_Annual"); cr = rd(c, "Credit_Annual"); pt = rd(c, "Policy_Tax"); it = rd(c, "Iterations")
    sg = rd(c, "Native_Government_Scopes"); cl = rd(c, "Claim_Roll"); ef = rd(c, "External_Finance_Annual"); rc = rd(c, "ROW_Capacity"); lg = rd(c, "ledger")
    if k is None: continue
    k = k.set_index("year"); ca = ca.set_index("year"); cr = cr.set_index("year"); ef = ef.set_index("year") if ef is not None else None
    rcx = rc.set_index("year") if rc is not None else None
    ex = lg[(lg.payer == "ROW") & (lg.payee == "NFC") & (lg["item"] == "exports")].groupby("year").accrued.sum()
    rowd = cl[cl.debtor == "ROW"].groupby("year").close.sum(); govp = cl[cl.debtor == "GOV"].groupby("year").close.sum()
    unc = sg[sg.scope.isin(["CENTRAL", "LOCAL"])].groupby("year").funding_uncovered.sum() if sg is not None else pd.Series(dtype=float)
    ptx = pt.set_index("year") if pt is not None else None
    resid = [x for x in it.columns if x.endswith("_residual")] if it is not None else []
    last = it.groupby("year").tail(1).set_index("year") if it is not None else None
    nit = it.groupby("year").iteration.max() + 1 if it is not None else None
    for y in sorted(k.index):
        if y < 2027: continue
        g = lambda s, key: (float(s[key]) if (s is not None and key in s.index and pd.notna(s[key])) else None)
        r = dict(case=c, policy=cs["policy"], profile=cs["profile"], year=y,
                 gdp_nominal=g(k.loc[y], "gdp_nominal"), gdp_real=g(k.loc[y], "real_gdp"), hh_primary_income=g(k.loc[y], "HH_primary"), hh_disposable_accrual=g(k.loc[y], "HH_disposable"),
                 hh_cash_income_Yd=g(k.loc[y], "HH_Yd"), hh_cash_resource=g(k.loc[y], "HH_cash_resource"), hh_consumption=g(k.loc[y], "HH_consumption"), nfc_capex=g(k.loc[y], "NFC_capex"), hh_capex=g(k.loc[y], "HH_capex"),
                 nfc_deposit=g(ca.loc[y], "dep_NFC"), nfc_loans_close=g(cr.loc[y], "loans_nfc_close"), nfc_credit_demand=g(cr.loc[y], "demand_nfc"), nfc_credit_approved=g(cr.loc[y], "approved_nfc"),
                 bank_liquidity_cap=g(cr.loc[y], "cap_liquidity"), bank_liquidity_ratio=g(cr.loc[y], "liquidity_ratio"), bank_capital_ratio=g(cr.loc[y], "capital_ratio"), fin_deposit=g(ca.loc[y], "dep_FIN"),
                 tax_rate_standard=g(ptx.loc[y], "rate_standard") if ptx is not None and y in ptx.index else None, tax_rate_food=g(ptx.loc[y], "rate_food") if ptx is not None and y in ptx.index else None,
                 nominal_tax=g(k.loc[y], "nominal_tax"), gov_debt_gg=g(k.loc[y], "gg_debt"), gov_unfunded_central_local=float(unc.get(y, np.nan)) if y in unc.index else None,
                 gov_payable_close=float(govp.get(y, 0.0)), all_new_unpaid=g(ca.loc[y], "new_unpaid"), all_repaid=g(ca.loc[y], "repaid"), row_debtor_close=float(rowd.get(y, np.nan)) if y in rowd.index else None,
                 export_order=float(ex.get(y, np.nan)) if y in ex.index else None, export_new_unpaid=g(ef.loc[y], "export_new_unpaid") if ef is not None and y in ef.index else None,
                 export_recovery=g(ef.loc[y], "export_old_recovery") if ef is not None and y in ef.index else None, row_payment=g(rcx.loc[y], "clearing_payment") if rcx is not None and y in rcx.index else None,
                 row_restricted_deposit=g(rcx.loc[y], "restriction_close") if rcx is not None and y in rcx.index else None,
                 iterations=int(nit.get(y)) if nit is not None and y in nit.index else None,
                 max_residual_last_iter=float(last.loc[y, resid].abs().max()) if last is not None and y in last.index else None)
        r["converged_1e-8"] = (None if r["max_residual_last_iter"] is None else int(r["max_residual_last_iter"] <= 1e-8))
        rows.append(r)
df = pd.DataFrame(rows)[COLS]
df.to_csv(os.path.join(out, "Annual_Comparison.csv"), index=False, na_rep="", float_format="%.10g")
for c, d in df.groupby("case"):
    f = lambda col, y: (float(d[d.year == y][col].iloc[0]) if y in set(d.year) and pd.notna(d[d.year == y][col].iloc[0]) else None)
    nfc = d[(d.year >= 2030) & (d.nfc_deposit < 1)]
    summ.append([c, d.policy.iloc[0], d.profile.iloc[0], f("gdp_nominal", 2030), f("gdp_nominal", 2037), f("gdp_nominal", 2038), f("gdp_nominal", 2042), f("gdp_nominal", 2055), f("gdp_real", 2055), f("hh_consumption", 2038), f("hh_consumption", 2055),
                 f("nominal_tax", 2055), f("gov_debt_gg", 2055), float(d[d.year.between(2030, 2042)].gov_unfunded_central_local.sum()), f("all_new_unpaid", 2038), f("row_debtor_close", 2055),
                 int(nfc.year.min()) if len(nfc) else None, int(d["converged_1e-8"].fillna(1).min()), float(d.max_residual_last_iter.max())])
with open(os.path.join(out, "Run_Summary.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n")
    w.writerow(["case", "policy", "profile", "gdp_nominal_2030", "gdp_nominal_2037", "gdp_nominal_2038", "gdp_nominal_2042", "gdp_nominal_2055", "gdp_real_2055", "hh_consumption_2038", "hh_consumption_2055", "nominal_tax_2055",
                "gov_debt_gg_2055", "unfunded_sum_2030_2042", "all_new_unpaid_2038", "row_debtor_close_2055", "first_year_nfc_deposit_below_1", "all_years_converged_1e-8", "max_residual"])
    w.writerows(summ)
print(len(df), "rows", df.case.nunique(), "cases")
