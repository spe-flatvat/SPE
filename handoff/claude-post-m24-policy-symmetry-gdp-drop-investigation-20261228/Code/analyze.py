"""post-M24 investigation: tables from the public baseline (41c9527c), the M24at raw outputs (9266075115) and the diagnostic runs.
usage: analyze.py PUBLIC_DIR BASE_RAW_DIR DIAG_RAW_DIR OUT_DIR"""
import sys
from pathlib import Path
import numpy as np, pandas as pd

PUB, BASE, DIAG, OUT = map(Path, sys.argv[1:])
YEARS = range(2027, 2056)
COMP = {"household_consumption": ["HH_market_consumption", "owner_service"], "npish_consumption": ["C_npish"],
        "firm_investment": ["I_firm"], "other_investment": ["HH_housing_inv", "I_gg", "I_npish"],
        "government_consumption": ["G_cash", "G_noncash_cfc"]}
SHARP, SPECIFIC = -2.0, -0.5      # per cent YoY; percentage points against the same-condition SQ


def read(root, name):
    return pd.read_csv(root / (name + ".csv"), low_memory=False)


def load(root):
    k = read(root, "Kernel_ON_Annual").set_index("year").loc[2027:2055]
    v = read(root, "Volume_Measure_Annual").set_index("year").loc[2027:2055]
    cr = read(root, "Credit_Annual").set_index("year").loc[2027:2055]
    f = read(root, "Corporate_Funding_Plan").set_index("year").loc[2027:2055]
    ip = read(root, "Investment_Price_Annual").set_index("year").loc[2027:2055]
    u = read(root, "unpaid_lines")
    gov = u[u.payer == "GOV"].groupby("year")[["accrued", "unpaid"]].sum().reindex(YEARS, fill_value=0.0)
    d = pd.DataFrame(index=pd.Index(YEARS, name="year"))
    for name, cols in COMP.items():
        d[name] = k[cols].sum(axis=1)
    d["net_exports"] = k.X - k.M
    d["domestic_delivery_gap"] = -v.unpaid_domestic_orders
    d["price_wedge"] = v.price_wedge_in_gdp
    d["deflator"] = v.gdp_deflator_current
    d["nominal_gdp"] = v.gdp_nominal
    d["real_gdp"] = v.real_gdp_constant_price
    d["capacity"] = k.capacity
    d["labor"] = k.labor
    d["capital_close"] = ip.capital_close
    d["replacement_shortfall"] = k.capital_replacement_shortfall
    d["opening_free_cash"] = f.opening_discretionary
    d["credit_request"] = f.credit_request
    d["credit_approval"] = f.credit_approval
    d["firm_investment_funded"] = f.investment
    d["borrower_limit"] = 6.0 * f.borrower_base
    d["nfc_loans"] = cr.loans_nfc_close
    d["nfc_principal_paid"] = cr.principal_nfc
    d["nfc_arrears"] = cr.arrears_nfc_close
    d["cap_borrower_nfc"] = cr.cap_borrower_nfc
    d["cap_bank_liquidity"] = cr.cap_liquidity
    d["deposits"] = cr.deposits_close
    d["deposit_ceiling"] = cr.reserves_close / cr.liq_min_parameter
    d["bank_dividends_paid"] = cr.dividends_paid
    d["government_accrued"] = gov.accrued
    d["government_unpaid_flow"] = gov.unpaid
    d["government_unpaid_stock"] = gov.unpaid.cumsum()
    return d


def contributions(case, kind, d):
    real = pd.DataFrame(index=d.index)
    for c in [*COMP, "net_exports", "domestic_delivery_gap"]:
        real["d_" + c] = (d[c] / d.deflator).diff()
    real["d_price_wedge"] = (-d.price_wedge / d.deflator).diff()
    real["d_real_gdp"] = d.real_gdp.diff()
    real["identity_residual"] = real.d_real_gdp - real.drop(columns="d_real_gdp").sum(axis=1, min_count=1)
    real["yoy_pct"] = d.real_gdp.pct_change() * 100
    for c in ("real_gdp", "nominal_gdp", "deflator", "capacity", "labor", "capital_close"):
        real[c] = d[c]
    real["capacity_minus_real"] = d.capacity - d.real_gdp
    real.insert(0, "kind", kind)
    real.insert(0, "case", case)
    return real.loc[2028:].reset_index()


def first(mask):
    hit = mask[mask.fillna(False)]
    return int(hit.index[0]) if len(hit) else None


def events(d):
    cut = d.credit_request - d.credit_approval
    bank = (cut > 5) & (d.cap_bank_liquidity <= d.credit_approval + 1e-6)
    lim = (cut > 5) & (d.cap_borrower_nfc <= d.credit_approval + 1e-6)
    yoy = d.real_gdp.pct_change() * 100
    fin = d.firm_investment_funded.pct_change()
    return [
        ("firm_free_cash_below_1", first(d.opening_free_cash < 1), "opening_free_cash", "Corporate_Funding_Plan.opening_discretionary", "CorporateFunding.py"),
        ("firm_new_borrowing_starts", first(d.credit_request > 1), "credit_request", "Corporate_Funding_Plan.credit_request", "CorporateFunding.py"),
        ("loan_principal_repayment_starts", first(d.nfc_principal_paid > 1), "nfc_principal_paid", "Credit_Annual.principal_nfc", "fin_credit.py:12 maturity=5"),
        ("deposit_ceiling_reached", first(d.deposit_ceiling - d.deposits < 1), "deposits", "Credit_Annual.deposits_close,reserves_close,liq_min_parameter", "fin_liq.py:11-16; NativeCredit.py:37-41"),
        ("government_unpaid_over_10", first(d.government_unpaid_flow > 10), "government_unpaid_flow", "unpaid_lines(payer=GOV).unpaid", "underwriting capacity from fin_liq.py:11-16"),
        ("bank_dividends_zero", first(d.bank_dividends_paid < 1e-8), "bank_dividends_paid", "Credit_Annual.dividends_paid", "fin_credit.py:130-140"),
        ("credit_cut_by_bank_liquidity", first(bank), "cap_bank_liquidity", "Credit_Annual.cap_liquidity", "fin_liq.py:11-16"),
        ("credit_cut_by_borrower_limit", first(lim), "cap_borrower_nfc", "Credit_Annual.cap_borrower_nfc", "fin_credit.py:75 (lev_nfc=6)"),
        ("investment_falls_10pct", first(fin < -0.10), "firm_investment_funded", "Corporate_Funding_Plan.investment", "CorporateFunding.py"),
        ("replacement_shortfall_over_15", first(d.replacement_shortfall > 15), "replacement_shortfall", "Kernel_ON_Annual.capital_replacement_shortfall", "InvestFunds.py orders()"),
        ("principal_arrears_over_1", first(d.nfc_arrears > 1), "nfc_arrears", "Credit_Annual.arrears_nfc_close", "NativePayPolicy.py PRINCIPAL_JUNIOR"),
        ("real_gdp_below_capacity", first(d.capacity - d.real_gdp > 0.5), "real_gdp", "Kernel_ON_Annual.capacity / Volume_Measure_Annual", "AgentYear.py:1683 branch"),
        ("real_gdp_yoy_le_minus2_from2045", first((yoy <= SHARP) & (yoy.index >= 2045)), "real_gdp", "Volume_Measure_Annual.real_gdp_constant_price", ""),
    ]


def trace(case, kind, d):
    rows = []
    for name, year, col, ledger, code in events(d):
        rows.append(dict(case=case, kind=kind, event=name, first_year=year, value=None if year is None else d[col][year],
                         ledger=ledger, code=code))
    rows.sort(key=lambda r: (r["first_year"] is None, r["first_year"] or 0))
    for i, r in enumerate(rows):
        r["order"] = i + 1
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cases = [f"{g}_{c}_P_{p}" for g in ("G0", "GM") for c in ("PZ", "TW", "NA", "CP") for p in ("SQ", "F", "N3")]
    data = {c: load(BASE / c) for c in cases}
    pub = pd.read_csv(PUB / "Public_Baseline_Annual.csv").pivot(index="year", columns="case", values="real_gdp").loc[2027:2055]
    contrib, traces, drops = [], [], []
    for c in cases:
        contrib.append(contributions(c, "baseline_same_environment", data[c]))
        traces += trace(c, "baseline_same_environment", data[c])
    for c in cases:
        g, sc, _, p = c.split("_")
        y = pub[c].pct_change() * 100
        sq = pub[f"{g}_{sc}_P_SQ"].pct_change() * 100
        w, gap = y.loc[2045:], (y - sq).loc[2045:]
        sharp = [int(i) for i in y.index[y <= SHARP]]
        spec = [int(i) for i in gap.index[(gap <= SPECIFIC) & (w <= SHARP)]] if p != "SQ" else []
        lag = [int(i) for i in gap.index[gap <= SPECIFIC]] if p != "SQ" else []
        ev = {e[0]: e[1] for e in events(data[c])}
        kind = ("policy_specific_sharp_drop" if spec else "policy_specific_slower_growth_only" if lag else
                "common_or_crisis_drop" if (w <= SHARP).any() else "no_sharp_drop_2045_2055")
        drops.append(dict(case=c, growth=g, scenario=sc, policy=p,
                          sharp_years_all=" ".join(map(str, sharp)), sharp_years_2045_2055=" ".join(str(i) for i in sharp if i >= 2045),
                          policy_specific_sharp_years=" ".join(map(str, spec)), policy_specific_lag_years=" ".join(map(str, lag)),
                          worst_yoy_2045_2055=w.min(), worst_yoy_year=int(w.idxmin()),
                          worst_yoy_gap_vs_sq_pt=gap.min(), worst_gap_year=int(gap.idxmin()),
                          yoy_2055=y[2055], level_gap_2055_vs_sq=pub[c][2055] - pub[f"{g}_{sc}_P_SQ"][2055],
                          classification=kind, investment_fall10_first=ev["investment_falls_10pct"],
                          borrower_limit_cut_first=ev["credit_cut_by_borrower_limit"],
                          bank_liquidity_cut_first=ev["credit_cut_by_bank_liquidity"],
                          deposit_ceiling_first=ev["deposit_ceiling_reached"],
                          government_unpaid_stock_2055=data[c].government_unpaid_stock[2055]))
    diag_rows = []
    for root in sorted(p for p in DIAG.iterdir() if p.is_dir()) if DIAG.exists() else []:
        name, cond, pol = root.name.split("_")
        if not (root / "Kernel_ON_Annual.csv").exists():
            continue
        d = load(root)
        contrib.append(contributions(root.name, "diagnostic", d))
        traces += trace(root.name, "diagnostic", d)
        b = data[f"GM_{cond}_P_{pol}"]
        ev, eb = ({e[0]: e[1] for e in events(x)} for x in (d, b))
        yd, yb = d.real_gdp.pct_change() * 100, b.real_gdp.pct_change() * 100
        row = dict(diagnostic=name, condition="GM_" + cond, policy=pol, last_year=int(d.real_gdp.last_valid_index()))
        for label, col in (("real_gdp_cum", "real_gdp"), ("firm_investment_cum", "firm_investment"), ("government_unpaid_flow_cum", "government_unpaid_flow")):
            row[label + "_base"], row[label + "_diag"] = b[col].sum(), d[col].sum()
        for col in ("real_gdp", "capacity", "capital_close", "nfc_loans", "nfc_arrears", "deposits"):
            row[col + "_2055_base"], row[col + "_2055_diag"] = b[col][2055], d[col][2055]
        row["worst_yoy_2045_55_base"], row["worst_yoy_2045_55_diag"] = yb.loc[2045:].min(), yd.loc[2045:].min()
        for k in ("investment_falls_10pct", "credit_cut_by_borrower_limit", "credit_cut_by_bank_liquidity", "deposit_ceiling_reached", "government_unpaid_over_10"):
            row[k + "_base"], row[k + "_diag"] = eb[k], ev[k]
        row["max_abs_real_gdp_difference"] = (d.real_gdp - b.real_gdp).abs().max()
        diag_rows.append(row)
    cc = pd.concat(contrib, ignore_index=True)
    cc.to_csv(OUT / "GDP_Contributions.csv", index=False, float_format="%.10g")
    pd.DataFrame(traces).to_csv(OUT / "Causal_Trace.csv", index=False, float_format="%.10g")
    pd.DataFrame(drops).to_csv(OUT / "GDP_Drop_Cases.csv", index=False, float_format="%.10g")
    pd.DataFrame(diag_rows).to_csv(OUT / "Diagnostic_Comparison.csv", index=False, float_format="%.10g")
    check = max((data[c].real_gdp - pub[c]).abs().max() for c in cases)
    print("max |same-environment raw - public real GDP| =", check)
    print("max identity residual =", cc.identity_residual.abs().max())


main()
