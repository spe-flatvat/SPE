"""Check the common-job runs and derive comparable annual and cumulative outputs."""
import sys
from pathlib import Path
import hashlib

import pandas as pd

ROOT = Path(sys.argv[1])
D = ROOT / "delivery"
TOL = 1e-8
PRICE_TOL = 1e-12
CASES = ("CONTROL", "PROFIT", "DIV", "TAX", "JOINT", "WIDE")
YEARS = list(range(2026, 2056))
checks = []


def check(label, values, tol=TOL):
    maximum = pd.Series(values).abs().max()
    assert maximum <= tol, (label, maximum, tol)
    checks.append((label, maximum, tol))


def read(folder, name):
    return pd.read_csv(folder / (name + ".csv"))


def net(frame, value):
    return frame[value].where(frame.payer.eq("ROW"), -frame[value]).groupby(frame.year).sum()


def gain(frame, p, q, col):
    return frame[frame[p].eq(q)].groupby("year")[col].sum().reindex(YEARS, fill_value=0.)


old = read(ROOT / "inputs/handoff/chatgpt-claude-property-income-native-integration-20261220/Results", "Annual_Comparison")
old = old.query("case=='JOINT'").set_index("year")
corporate, annual, iteration, recipient = [], [], [], []
for case in CASES:
    d = ROOT / "runs" / case
    k = read(d, "Kernel_ON_Annual").set_index("year")
    cash = read(d, "Cash_Annual").set_index("year")
    f = read(d, "Kernel_ON_Fiscal").query("scope=='GENERAL_GOVERNMENT'").set_index("year")
    fisc_components = read(d, "Fiscal_Source_Components").groupby("year").corporate_tax.sum()
    enterprise = read(d, "enterprise_profit")
    e = enterprise.groupby("year").sum(numeric_only=True)
    l = read(d, "ledger")
    n = read(d, "noncash")
    r = read(d, "repayments")
    m = read(d, "memo_closure_residual")
    it = read(d, "Iterations").groupby("year").tail(1)
    assert k.index.tolist() == YEARS, (case, k.index.tolist())
    assert it.year.tolist() == YEARS[1:]
    for col in it:
        if col.endswith("residual") or col == "cash_fiscal_delta":
            check(case + " " + col, it[col].dropna(), PRICE_TOL if col == "price_identity_residual" else TOL)
    check(case + " anchor", [k.gdp_nominal.iloc[0] - 600., k.real_gdp.iloc[0] - 580.])
    check(case + " no BOP financing", cash.bop_ca_financed)
    tax = l.query("item=='corporate_tax'")
    tax_old = r.query("item=='corporate_tax'")
    check(case + " tax fiscal to claims", fisc_components - tax.groupby("year").accrued.sum().loc[2027:])
    check(case + " tax cash counterpart", e.tax_current_paid - gain(tax, "payee", "GOV", "paid"))
    check(case + " paid old tax counterpart", e.tax_old_paid - gain(tax_old, "payee", "GOV", "paid"))
    check(case + " tax arrears roll", e.tax_close - e.tax_close.shift(fill_value=0.) - e.tax_current_unsettled + e.tax_old_paid)
    check(case + " capital carry", k.capital_open.iloc[1:].values - k.capital_close.iloc[:-1].values)
    check(case + " capital identity", k.capital_close - k.capital_open + k.depreciation_real - k.formation_real)
    if case in ("TAX", "JOINT", "WIDE"):
        rate = .292 if case == "WIDE" else .218
        check(case + " diagnostic tax equation",
              e.tax_accrued.loc[2027:] - rate * e.entrepreneurial_profit.loc[2027:].clip(lower=0.))
    else:
        check(case + " original GDP-linked tax",
              e.tax_accrued.loc[2027:] - k.gdp_nominal.loc[2027:] * (e.tax_accrued.loc[2026] / 600.))
    dl = l.query("item=='profit_linked_dividend'")
    dr = r.query("item=='profit_linked_dividend'")
    ds = gain(dl, "payee", "CLR", "accrued")
    check(case + " dividend cash counterpart", e.explicit_dividend_paid - gain(dl, "payee", "CLR", "paid"))
    if case in ("DIV", "JOINT", "WIDE"):
        check(case + " dividend accrual counterpart", e.dividend_declared.loc[2027:] - ds.loc[2027:])
        assert (enterprise.dividend_declared <= enterprise.dividend_proxy + TOL).all()
    check(case + " dividend arrears roll", e.explicit_dividend_close - e.explicit_dividend_close.shift(fill_value=0.)
          - ds + e.explicit_dividend_paid + gain(dr, "payee", "CLR", "paid"))
    rec = pd.DataFrame({"accrued_CLR": ds, "paid_CLR": gain(dl, "payee", "CLR", "paid"),
                        "old_paid_CLR": gain(dr, "payee", "CLR", "paid")})
    recipient.append(rec.reset_index().assign(case=case))
    ext_l = l[l.item.str.startswith("property_income_external_") & (l.payer.eq("ROW") | l.payee.eq("ROW"))]
    ext_n = n[n.item.str.startswith("property_income_external_") & (n.payer.eq("ROW") | n.payee.eq("ROW"))]
    k["net_external_property_accrual"] = net(ext_l,"accrued") + net(ext_n,"amount")
    k["net_external_property_cash"] = net(ext_l,"paid")
    k["gni_property_diagnostic"] = k.gdp_nominal + k.net_external_property_accrual
    k["payables_close"] = cash.payables_close
    k["receivables_close"] = k.filter(regex="^AR_").sum(axis=1)
    check(case + " arrears counterpart", k.receivables_close - k.payables_close)
    k["new_unpaid"] = cash.new_unpaid
    k["repaid"] = cash.repaid
    k["closure_memo"] = cash.memo_closure_residual
    k["unid_cash"] = cash.dep_UNID
    k["fiscal_gap"] = f.uncovered_need
    k["cum_fiscal_gap"] = f.uncovered_need.cumsum()
    for label in ["gg_pb", "nominal_tax"]:
        if pd.isna(k[label].iloc[0]):
            k.loc[2026,label] = f.loc[2026,{"gg_pb":"pb","nominal_tax":"tax"}[label]]
    select = """real_gdp gdp_nominal gni_property_diagnostic net_external_property_accrual net_external_property_cash
        HH_consumption HH_cash_resource F_fund F_IF I_firm capital_close nominal_tax gg_pb
        fiscal_gap cum_fiscal_gap payables_close receivables_close new_unpaid repaid closure_memo unid_cash""".split()
    annual.append(k[select].join(e).reset_index().assign(case=case))
    k["F_fund_NFC"] = k.F_fund
    corp = enterprise.merge(k[["F_fund_NFC", "F_IF"]], left_on="year", right_index=True)
    corp["os_basis"] = corp.year.map(lambda y: "gross_anchor" if y==2026 else "net")
    corp.loc[corp.year.eq(2026), "os_net"] = float("nan")
    corp.loc[corp.sector.eq("FIN"), ["F_fund_NFC","F_IF","deposits_open","deposits_close"]] = float("nan")
    corp["after_tax_profit"] = corp.entrepreneurial_profit - corp.tax_accrued
    corporate.append(corp.assign(case=case))
    iteration.append(it.assign(case=case))
    if case == "CONTROL":
        for col in ("real_gdp", "gdp_nominal", "gni_property_diagnostic", "payables_close", "I_firm"):
            check("fixed Work JOINT reproduction "+col, k[col]-old[col])
    if case == "PROFIT":
        ctl = ROOT / "runs/CONTROL"
        for name in ("Kernel_ON_Annual.csv","ledger.csv","Transactions.csv","enterprise_profit.csv"):
            assert (ctl/name).read_bytes() == (d/name).read_bytes(), name

a = pd.concat(annual, ignore_index=True)
tables = {"Annual_Comparison":a,"Corporate_Sectors":pd.concat(corporate),
          "Dividend_Recipient":pd.concat(recipient),"Convergence":pd.concat(iteration)}
panel = a.set_index(["case","year"])
b, div, tax, joint, wide = (panel.loc[k] for k in ("CONTROL","DIV","TAX","JOINT","WIDE"))
effects = {"div":div-b,"tax":tax-b,"joint":joint-b,"interaction":joint-tax-div+b,"wide_vs_joint":wide-joint}
tables["Effect_Decomposition"] = pd.concat([v.reset_index().assign(effect=k) for k,v in effects.items()])
flow_fields = """fiscal_gap entrepreneurial_profit tax_accrued tax_current_paid tax_old_paid dividend_declared
    explicit_dividend_paid retention_accrual HH_consumption I_firm new_unpaid repaid""".split()
tables["Cumulative"] = a.query("year>=2027").groupby("case")[flow_fields].sum().reset_index()
repeat_rows = []
for p in sorted((ROOT/"runs/JOINT").glob("*.csv")):
    repeat = ROOT/"runs/REPEAT"/p.name
    assert p.read_bytes() == repeat.read_bytes(), p
    repeat_rows.append((p.name,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest(),"PASS"))
tables["Repeat_Identity"] = pd.DataFrame(repeat_rows,columns=["path","bytes","sha256","status"])
tables["Checks"] = pd.DataFrame(checks,columns=["check","max_abs","tolerance"])
for name, table in tables.items():
    table.to_csv(D/"Results"/(name+".csv"),index=False)
print(a.query("year==2055")[["case","real_gdp","gdp_nominal","gni_property_diagnostic","tax_accrued",
                            "dividend_declared","retention_accrual","HH_consumption","I_firm","gg_pb",
                            "cum_fiscal_gap","payables_close"]].to_string(index=False))
print(f"PASS: {len(checks)} checks, {len(repeat_rows)} repeated files")
