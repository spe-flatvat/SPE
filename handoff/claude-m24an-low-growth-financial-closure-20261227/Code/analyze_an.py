"""M24an annual tables, sector cash, funding ledger, unpaid decomposition and contributions (adapted from analyze_am.py).
usage: python -I -B analyze_an.py extract <runs dir> <tag> <store dir>      (one finished run)
       python -I -B analyze_an.py aggregate <store dir> <out dir>"""
import json, sys
from pathlib import Path
import pandas as pd

MODE = sys.argv[1]
RUNS = Path(sys.argv[2]) if MODE == "extract" else None
IDX = pd.Index(range(2027, 2056), name="year")
GROWTH = {"G0": 0.0, "GM": -0.005}
CASES = {"PZ": "NONE", "NA": "NANKAI", "CP": "COMPOUND"}
TAXI = ("consumption_tax", "corporate_tax", "income_tax", "other_production_tax", "import_consumption_tax")
SS = ("SS_PEN", "SS_MED", "SS_LTC", "SS_OTH")


def rd(tag, name):
    f = RUNS / ("X_" + tag) / name
    return pd.read_csv(f, low_memory=False) if f.exists() and f.stat().st_size > 2 else None


def col(d, n):
    s = d[n].reindex(IDX)
    if s.isna().any():
        raise ValueError(("missing years", n))
    return s


def ysum(d, c):
    return d.groupby("year")[c].sum().reindex(IDX).fillna(0.0) if d is not None and len(d) else pd.Series(0.0, index=IDX)


def done(tag):
    d = rd(tag, "Kernel_ON_Annual.csv")
    return d is not None and int(d.year.max()) == 2055


def load(tag):
    k = rd(tag, "Kernel_ON_Annual.csv").set_index("year"); v = rd(tag, "Volume_Measure_Annual.csv").set_index("year")
    fs = rd(tag, "Fiscal_Source_Components.csv").groupby("year").sum(numeric_only=True)
    n = rd(tag, "Native_Government_Cash.csv")
    pool = n[n.account == "GOV_CENTRAL_LOCAL_POOL"].set_index("year"); ssf = n[n.account == "SOCIAL_SECURITY"].set_index("year")
    g = rd(tag, "Native_Government_Scopes.csv")
    sc = {s: g[g.scope == s].set_index("year") for s in ("CENTRAL", "LOCAL", "SOCIAL_SECURITY")}
    m = rd(tag, "Government_Market.csv").set_index("year")
    L = rd(tag, "ledger.csv"); L = L[L.year >= 2027]; L = L.assign(unpaid=L.accrued - L.paid)
    rp = rd(tag, "repayments.csv"); rp = rp[rp.year >= 2027]
    dr = rd(tag, "Debt_Roll_Annual.csv")
    mz = lambda nm: (m[nm] if nm in m else pd.Series(0.0, index=m.index)).reindex(IDX).fillna(0.0)

    a = pd.DataFrame(index=IDX)
    a["real_gdp"] = col(v, "real_gdp_constant_price"); a["nominal_gdp"] = col(v, "gdp_nominal")
    a["consumption_volume"] = col(v, "market_volume_constant_price"); a["consumption_nominal"] = col(v, "market_consumption_nominal")
    a["household_cash_income"] = col(k, "HH_disposable")
    a["household_cash_income_real"] = a.household_cash_income / (a.consumption_nominal / a.consumption_volume)
    for x in ("income_tax", "consumption_tax", "corporate_tax"):
        a[x] = col(fs, x)
    a["tax_total"] = a.income_tax + a.consumption_tax + a.corporate_tax + col(fs, "other_tax")
    a["social_contributions"] = col(fs, "social_contributions")
    a["government_debt"] = col(k, "gg_debt"); a["government_deposit"] = col(pool, "deposits_close")
    a["government_net_debt"] = a.government_debt - a.government_deposit
    a["government_unpaid"] = col(pool, "payables_close"); a["social_funds_unpaid"] = col(ssf, "payables_close")
    a["government_interest"] = sum(col(sc[s], "interest_paid") for s in sc)
    # current-year need only.  With SPE_GOV_NEED=ARREARS the prior unpaid stock is requested again every year, so it is shown apart
    accrual_offer = (m["accrual_offer"].fillna(m["offer"]) if "accrual_offer" in m else m["offer"]).reindex(IDX)
    arrears_unfilled = (col(m, "offer") - accrual_offer - mz("arrears_financing")).clip(lower=0.0)
    a["borrowing_need"] = col(m, "net_need") - mz("arrears_need"); a["bond_offer"] = accrual_offer; a["bond_settled"] = col(m, "offer") - col(m, "unabsorbed")
    a["above_frame"] = (m["accrual_above_frame"].fillna(m["above_frame"]) if "accrual_above_frame" in m else m["above_frame"]).reindex(IDX)
    a["unabsorbed"] = col(m, "unabsorbed") - arrears_unfilled
    a["prior_unpaid_requested"] = mz("arrears_need"); a["prior_unpaid_financed"] = mz("arrears_financing")
    a["prior_unpaid_request_unfilled"] = col(m, "above_frame") - a.above_frame + arrears_unfilled

    # borrowing ledger (item 1): need -> order -> approval -> settlement -> unfilled
    loc, cen, soc = sc["LOCAL"], sc["CENTRAL"], sc["SOCIAL_SECURITY"]
    pay = L[L.payer == "GOV"]; rec = L[L.payee == "GOV"]
    b = pd.DataFrame(index=IDX)
    b["gov_receipts_accrued"] = ysum(rec, "accrued"); b["gov_receipts_cash_current"] = ysum(rec, "paid")
    b["gov_receipts_cash_old"] = ysum(rp[rp.payee == "GOV"], "paid")
    b["tax_accrued"] = ysum(rec[rec["item"].isin(TAXI)], "accrued"); b["tax_cash_current"] = ysum(rec[rec["item"].isin(TAXI)], "paid")
    b["gov_payments_due"] = ysum(pay, "accrued"); b["gov_payments_paid"] = ysum(pay, "paid")
    b["to_social_funds_due"] = ysum(pay[pay["item"] == "gov_to_ss_transfer"], "accrued")
    b["interest_central_local"] = col(cen, "interest_paid") + col(loc, "interest_paid")
    b["redemption_extra"] = col(cen, "net_redemption") + col(loc, "net_redemption")
    b["gov_deposit_open"] = col(pool, "account_open"); b["gov_deposit_close"] = col(pool, "deposits_close")
    b["gov_payables_open"] = col(pool, "payables_open"); b["gov_payables_close"] = col(pool, "payables_close")
    b["gov_current_unpaid"] = ysum(pay, "unpaid")
    t = dr[dr.holder == "TOTAL"].set_index("year")
    b["maturity_redemption"] = col(t, "maturity_redemption"); b["refunding_issue"] = col(t, "refunding_issue")
    b["need_current"] = col(m, "net_need") - mz("arrears_need"); b["need_prior_unpaid"] = mz("arrears_need")
    b["frame"] = col(m, "frame"); b["order_offer"] = col(m, "offer"); b["above_frame_current"] = a.above_frame
    b["unabsorbed_current"] = a.unabsorbed; b["prior_unpaid_request_unfilled"] = a.prior_unpaid_request_unfilled; b["arrears_financed"] = mz("arrears_financing")
    b["approved"] = col(m, "fin_approved") + col(m, "hh_approved") + col(m, "nfc_approved") + mz("ins_actual")
    b["settled"] = col(m, "settled"); b["unraised_by_buyers"] = col(m, "unraised")
    b["central_net_new_issue"] = col(cen, "net_issuance"); b["local_net_new_issue"] = col(loc, "net_issuance")
    b["ss_net_issue"] = col(soc, "net_issuance"); b["ss_asset_drawdown"] = col(soc, "asset_drawdown")
    b["ss_payments_due"] = ysum(L[L.payer.isin(SS)], "accrued"); b["ss_payments_paid"] = ysum(L[L.payer.isin(SS)], "paid")
    b["ss_receipts_accrued"] = ysum(L[L.payee.isin(SS)], "accrued"); b["ss_receipts_cash_current"] = ysum(L[L.payee.isin(SS)], "paid")
    b["ss_deposit_close"] = col(ssf, "deposits_close"); b["ss_payables_close"] = col(ssf, "payables_close")
    b["central_debt_close"] = col(cen, "debt_close"); b["local_debt_close"] = col(loc, "debt_close")

    # why central+local payables changed (same method as M24p; positive raises unpaid)
    arre_fin = mz("arrears_financing"); arre_need = mz("arrears_need")
    above_cur = m["accrual_above_frame"].reindex(IDX).fillna(m.above_frame.reindex(IDX)) if "accrual_above_frame" in m else col(m, "above_frame")
    fin_cur = col(cen, "net_issuance") - arre_fin
    draw = b.gov_deposit_open - b.gov_deposit_close
    redeem = col(cen, "net_redemption") + col(loc, "net_redemption")   # M24ag surplus redemption and F repayment use cash
    remit = col(pool, "financing_net") - col(cen, "net_issuance") + redeem
    local = (b.gov_payments_due - b.gov_receipts_accrued) - (col(m, "net_need") - arre_need)
    other = (col(m, "net_need") - arre_need) - above_cur - a.unabsorbed - fin_cur
    d = pd.DataFrame(dict(frame_excess=above_cur, buyer_shortfall=a.unabsorbed,
                          uncollected_current_receipts=b.gov_receipts_accrued - b.gov_receipts_cash_current,
                          old_receipts_collected=-b.gov_receipts_cash_old, local_and_scope_difference=local,
                          other_financing_difference=other, bond_redemption_from_cash=redeem, central_bank_receipt_outside_ledger=-remit,
                          deposit_drawdown=-draw, arrears_financed=-arre_fin), index=IDX)
    d["sum_of_parts"] = d.sum(axis=1); d["payables_change"] = b.gov_payables_close - b.gov_payables_open
    d["residual"] = d.payables_change - d.sum_of_parts

    # ---- M24an: sector cash, consolidated financial sector, corporate cash and credit supply
    C = rd(tag, "Cash_Annual.csv").set_index("year"); K = rd(tag, "Credit_Annual.csv").set_index("year")
    cz = lambda nm: (C[nm] if nm in C else pd.Series(0.0, index=C.index)).reindex(IDX).fillna(0.0)
    for s_, n_ in (("FIN", "financial"), ("NFC", "corporate"), ("HH", "household")):
        a[n_ + "_deposit"] = col(C, "dep_" + s_); a[n_ + "_unpaid"] = cz("pay_" + s_)
    a["negative_funding_cases"] = col(C, "negative_funding_cases")
    ins = rd(tag, "Insurance_Annual.csv")
    a["insurer_bonds"] = ins.set_index("year").insurer_bond_close.reindex(IDX) if ins is not None and "insurer_bond_close" in ins else float("nan")
    for name_, c_ in (("credit_demand_hh", "demand_hh"), ("credit_demand_nfc", "demand_nfc"), ("credit_new_hh", "executed_hh"),
                      ("credit_new_nfc", "executed_nfc"), ("nfc_principal_paid", "principal_nfc"), ("nfc_repayment_funds", "repayment_funds_nfc"),
                      ("nfc_principal_arrears", "arrears_nfc_close"), ("loans_nfc", "loans_nfc_close"), ("bank_bonds", "bonds_close"),
                      ("bank_reserves_proxy", "reserves_close"), ("bank_equity", "equity_close"), ("bank_deposits", "deposits_close")):
        a[name_] = col(K, c_)
    q = lambda x: ysum(x, "unpaid")
    a["wage_unpaid_current"] = q(L[L["item"].str.contains("wage|compensation", case=False)])
    a["deposit_interest_unpaid"] = q(L[(L.payer == "FIN") & (L["item"] == "direct_deposit_interest")])
    a["fin_current_unpaid"] = q(L[L.payer == "FIN"]); a["nfc_current_unpaid"] = q(L[L.payer == "NFC"])
    a["fin_old_recovered"] = ysum(rp[rp.payer == "FIN"], "paid"); a["nfc_old_recovered"] = ysum(rp[rp.payer == "NFC"], "paid")

    holders = dr.copy()
    f = rd(tag, "F_Rebate_Annual.csv")
    f = None if f is None or "status" not in f or set(f.status) != {"ACTIVE"} else f
    dl = rd(tag, "F_Defer_Ledger.csv")
    it = rd(tag, "Iterations.csv")
    fin_ex_div = ysum(L[(L.payer == "FIN") & (L["item"] != "profit_linked_dividend")], "unpaid")
    return dict(a=a, b=b, d=d, holders=holders, f=f, defer=dl, fin_ex_div=fin_ex_div)


def meta_of(t):
    g, c, cond, pol = t.split("_")
    return dict(run=t, growth=GROWTH[g], scenario=CASES[c], condition=cond, policy=pol)


def extract(tag, store):
    if not done(tag):
        raise SystemExit(f"{tag} did not reach 2055")
    pd.to_pickle(load(tag), store / (tag + ".pkl.gz"))


def main(store, out):
    global OUT
    OUT = out
    tags = sorted(p.name[:-7] for p in store.glob("G*.pkl.gz"))
    meta = {t: meta_of(t) for t in tags}
    R = {t: pd.read_pickle(store / (t + ".pkl.gz")) for t in tags}
    def stack(key, path):
        x = pd.concat([R[t][key].assign(**meta[t]).reset_index() for t in tags])
        front = ["run", "growth", "scenario", "condition", "policy", "year"]
        x[front + [c for c in x.columns if c not in front]].to_csv(OUT / path, index=False, float_format="%.10g")
        return x
    A = stack("a", "Data/Annual_Comparison.csv")
    stack("b", "Ledger/Funding_Ledger.csv")
    stack("d", "Data/Unpaid_Decomposition.csv")
    for key, path, ix in (("holders", "Ledger/Bond_Holders.csv", None), ("f", "Ledger/F_Allocation.csv", None), ("defer", "Ledger/F_Defer_Ledger.csv", None)):
        parts = [R[t][key].assign(**meta[t]) for t in tags if R[t][key] is not None]
        if parts:
            pd.concat(parts).to_csv(OUT / path, index=False, float_format="%.10g")

    FLOW = ["real_gdp", "consumption_volume", "household_cash_income_real", "tax_total", "borrowing_need", "bond_offer", "bond_settled",
            "above_frame", "unabsorbed", "prior_unpaid_financed", "government_interest",
            "credit_new_hh", "credit_new_nfc", "nfc_principal_paid", "wage_unpaid_current", "deposit_interest_unpaid", "fin_current_unpaid",
            "nfc_current_unpaid", "fin_old_recovered", "nfc_old_recovered", "negative_funding_cases"]
    STOCK = ["government_debt", "government_net_debt", "government_unpaid", "social_funds_unpaid", "financial_deposit", "corporate_deposit",
             "financial_unpaid", "corporate_unpaid", "nfc_principal_arrears", "loans_nfc", "bank_reserves_proxy", "bank_equity"]
    S = []
    for t in tags:
        a, d, f = R[t]["a"], R[t]["d"], R[t]["f"]
        row = dict(meta[t])
        row.update({m + "_sum": a[m].sum() for m in FLOW}); row.update({m + "_2055": a[m].loc[2055] for m in STOCK})
        row.update({"cause_" + c: d[c].sum() for c in d.columns if c not in ("sum_of_parts", "payables_change", "residual")})
        row["debt_ratio_2055"] = a.government_debt.loc[2055] / a.nominal_gdp.loc[2055]
        if f is not None:
            for c in ("planned_rebate", "planned_repayment", "rebate_cash_paid", "rebate_old_arrears_paid", "repayment_paid"):
                if c in f: row["f_" + c + "_sum"] = f[c].sum()
            if "deferred_balance" in f: row["f_deferred_balance_2055"] = f.sort_values("year").deferred_balance.iloc[-1]
        for label, mask in (("first_negative_funding", a.negative_funding_cases > 0), ("first_fin_deposit_negative", a.financial_deposit < -1e-6),
                            ("first_fin_current_unpaid_ex_dividend", R[t]["fin_ex_div"] > 1e-6), ("first_nfc_unpaid", a.nfc_current_unpaid > 1e-6),
                            ("first_no_new_nfc_credit_with_demand", (a.credit_demand_nfc > 1e-6) & (a.credit_new_nfc < 1e-6)), ("first_government_unpaid", a.government_unpaid > 1e-6)):
            row[label] = int(mask[mask].index[0]) if mask.any() else ""
        S.append(row)
    S = pd.DataFrame(S); S.to_csv(OUT / "Data/Summary.csv", index=False, float_format="%.10g")

    PAIRS = []
    for c in ("CUR", "NOCA"):
        PAIRS += [("fix1_financial_cash", c + "V1", c), ("fix2_principal_given_fix1", c + "V2", c + "V1"), ("both_fixes", c + "V2", c)]
    key = {(m["growth"], m["scenario"], m["condition"], m["policy"]): t for t, m in meta.items()}
    C = []
    for name, x, y in PAIRS:
        for (g, s, cond, p), t in key.items():
            if cond != x or (g, s, y, p) not in key:
                continue
            u = S.set_index("run")
            for c in u.columns:
                if c.endswith("_sum") or c.endswith("_2055"):
                    if c in ("f_deferred_balance_2055",):
                        continue
                    C.append(dict(contribution=name, growth=g, scenario=s, policy=p, metric=c,
                                  value=u.loc[t, c] - u.loc[key[(g, s, y, p)], c]))
    pd.DataFrame(C).to_csv(OUT / "Data/Contribution.csv", index=False, float_format="%.8g")
    print("runs", len(tags), "annual rows", len(A))


if MODE == "extract":
    extract(sys.argv[3], Path(sys.argv[4]))
else:
    main(Path(sys.argv[2]), Path(sys.argv[3]))
