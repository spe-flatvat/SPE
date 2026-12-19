"""Audit native outputs and write compact, year-resolved delivery tables."""
from pathlib import Path
import sys

import pandas as pd

from ext_income import Params, load_table, run

TOL = 1e-8
root = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()
baseline = root / "inputs/handoff/chatgpt-asset-linked-property-income-20261220"
checks = []


def near(label, values, tolerance=TOL):
    peak = pd.Series(values).abs().max()
    assert peak <= tolerance, (label, peak, tolerance)
    checks.append((label, peak, tolerance, "PASS"))


def read(folder, name, **kwargs):
    return pd.read_csv(folder / (name + ".csv"), **kwargs)


def external_rows(folder, table):
    frame = read(folder, table)
    frame = frame[frame.item.str.startswith("property_income_external_")].copy()
    frame = frame[frame.payer.eq("ROW") | frame.payee.eq("ROW")].copy()
    frame["side"] = frame.payer.map(lambda p: "credit" if p == "ROW" else "debit")
    if table == "ledger":
        frame["unpaid_new"] = frame.accrued - frame.paid
    return frame


def annual_net(frame, column):
    return frame[column].where(frame.side.eq("credit"), -frame[column]).groupby(frame.year).sum()


years = list(range(2026, 2056))
W = baseline / "Results"
base = read(W, "Kernel_ON_Annual").set_index("year")
tax = read(W, "Transactions").query("item=='corporate_tax'").groupby("year").amount_nominal_trn.sum()
os_total = base.os_nfc + base.os_fin
table = load_table(baseline / "Data/External_Yields.csv")
rep = pd.DataFrame(run(years, table, Params(), os_total.to_dict(), (os_total - tax).to_dict()))
basis = read(W, "external_asset_income_basis")
match = rep.merge(basis, on=["year", "payer", "payee", "item"], validate="1:1", suffixes=("_api", "_work"))
assert len(match) == 240
for key in ("principal_open", "accrual"):
    near("Work pure formation reproduction " + key, match[key + "_api"] - match[key + "_work"], 1e-9)
rep.to_csv(out / "Work_Formation_Reproduction.csv", index=False)

annual_rows, life_rows, eq_rows, residual_rows, sector_rows = [], [], [], [], []
for case in ("WORK", "CAP", "HOLDER", "JOINT", "LOW"):
    d = W if case == "WORK" else root / ("run-" + case)
    k = read(d, "Kernel_ON_Annual").set_index("year")
    assert k.index.to_list() == years, (case, k.index.to_list())
    a = read(d, "Cash_Annual").set_index("year")
    f = read(d, "Kernel_ON_Fiscal").query("scope=='GENERAL_GOVERNMENT'").set_index("year")
    l = external_rows(d, "ledger")
    n = external_rows(d, "noncash")
    r = external_rows(d, "repayments")
    u = external_rows(d, "unpaid_lines")
    m = external_rows(d, "memo_closure_residual")
    ext = read(d, "external_asset_income_basis")
    near(case + " anchor GDP", [k.gdp_nominal[2026]-600., k.real_gdp[2026]-580.])
    near(case + " anchor eight accruals", ext.query("year==2026").accrual - basis.query("year==2026").accrual)
    near(case + " automatic BOP", a.bop_ca_financed)
    ap = k.filter(regex="^AP_").sum(axis=1)
    ar = k.filter(regex="^AR_").sum(axis=1)
    near(case + " mapped arrears pairing", ap - ar)
    settlement_open = -12.0506
    settlement_position = (a.get("pay_ROW", 0.) - a.get("recv_ROW", 0.) - a.dep_ROW)
    e = read(d, "reinvest_equity").set_index("year")
    fixed_open = ext.query("year==2026 and item=='direct_reinvested'").set_index("payer").principal_open
    external_position = settlement_position + e.assets_close - e.liabilities_close
    identified_position = external_position + fixed_open["ROW"] - fixed_open["CLR"]
    for side, payer, stock in (("credit", "ROW", "assets"), ("debit", "CLR", "liabilities")):
        accrued = ext.query("item=='direct_reinvested' and payer==@payer").set_index("year").accrual
        noncash = n[n.side.eq(side)].groupby("year").amount.sum().reindex(years, fill_value=0.)
        near(case + " retained accrual vs noncash " + side, accrued - noncash)
        near(case + " equity formation " + side, e[{"assets":"asset_addition", "liabilities":"liability_addition"}[stock]] - accrued)
        near(case + " equity carry " + side, e[stock + "_open"] - e[stock + "_close"].shift(fill_value=0.))
    j = read(d, "accounting_journal").query("sector=='ROW'").set_index("year")
    near(case + " identified settlement flow identity",
         settlement_position - settlement_position.shift(fill_value=settlement_open) + j.transformed_net - j.closure_memo_net)
    if case != "WORK":
        h = read(d, "holder_equity")
        near(case + " holder roll-forward", h.closing - h.opening - h.addition)
        for holder, g in h.groupby("holder"):
            near(case + " same holder next year " + holder, g.opening.iloc[1:].values - g.closing.iloc[:-1].values)
        assets = h.query("issuer=='ROW'").groupby("year").closing.sum()
        liabilities = h.query("holder=='ROW'").set_index("year").closing
        near(case + " owner partition of external assets", assets - fixed_open["ROW"] - e.assets_close)
        near(case + " ROW ownership of inward equity", liabilities - fixed_open["CLR"] - e.liabilities_close)
        eq_rows.append(h.assign(case=case))
    cash_net = annual_net(l, "accrued")
    k["net_external_property_accrual"] = cash_net + annual_net(n, "amount")
    k["net_external_property_new_cash"] = annual_net(l, "paid")
    k["net_external_property_old_repayment"] = annual_net(r, "paid").reindex(years, fill_value=0.)
    k["gni_property_diagnostic"] = k.gdp_nominal + k.net_external_property_accrual
    k["net_external_property_noncash"] = annual_net(n, "amount")
    k["net_selected_eight_accrual"] = ext.accrual.where(ext.payer.eq("ROW"), -ext.accrual).groupby(ext.year).sum()
    k["di_asset_close"] = fixed_open["ROW"] + e.assets_close
    k["di_liability_close"] = fixed_open["CLR"] + e.liabilities_close
    k["identified_position_to_gdp"] = identified_position / k.gdp_nominal
    k["identified_position_close"] = identified_position
    k["settled_position_plus_equity_growth_to_gdp"] = external_position / k.gdp_nominal
    k["cum_fiscal_gap"] = f.uncovered_need.cumsum()
    k["fiscal_gap"] = f.uncovered_need
    for name in ("payables_close", "repaid", "new_unpaid"):
        k[name] = a[name]
    k["receivables_close"] = ar
    select = """real_gdp gdp_nominal gni_property_diagnostic net_external_property_accrual
        net_selected_eight_accrual net_external_property_new_cash net_external_property_old_repayment
        net_external_property_noncash HH_disposable HH_cash_resource HH_consumption HH_market_consumption
        F_IF F_fund I_firm capital_close nominal_tax gg_pb fiscal_gap
        cum_fiscal_gap payables_close receivables_close repaid new_unpaid di_asset_close di_liability_close
        identified_position_close identified_position_to_gdp settled_position_plus_equity_growth_to_gdp""".split()
    annual_rows.append(k[select].reset_index().assign(case=case))
    dims = ["year", "side", "payer", "payee", "item"]
    cols = [(l, "accrued", "cash_accrued"), (l, "paid", "cash_paid"), (u, "unpaid", "new_arrears"),
            (m, "amount", "memo_residual"), (r, "paid", "old_repayment"), (n, "amount", "noncash")]
    life = pd.concat([df.groupby(dims)[v].sum().rename(label) for df, v, label in cols], axis=1).fillna(0.)
    near(case + " cash claim lifecycle", life.cash_accrued - life.cash_paid - life.new_arrears - life.memo_residual)
    assert life.index.get_level_values("item")[life.noncash.ne(0)].str.endswith("direct_reinvested").all()
    life_rows.append(life.reset_index().assign(case=case))
    it = read(d, "Iterations").groupby("year").tail(1)
    assert it.year.to_list() == years[1:]
    for col in it:
        if col.endswith("residual") or col == "cash_fiscal_delta":
            near(case + " " + col, it[col], 1e-12 if col == "price_identity_residual" else TOL)
    residual_rows.append(it.assign(case=case))
    journal = read(d, "accounting_journal")
    journal["cash_operating_gap_including_orders"] = journal.accrual_net - journal.cash_net - journal.repayment_net
    sides = ("HH", "NFC", "FIN", "GOV", "ROW", "CLR", "UNID")
    for col in ("AP", "AR", "DEP", "NW"):
        journal[col] = [k.at[y, col + "_" + s] if s in sides else None for y, s in zip(journal.year, journal.sector)]
    sector_rows.append(journal.assign(case=case))

annual = pd.concat(annual_rows, ignore_index=True)
annual.to_csv(out / "Annual_Comparison.csv", index=False)
for name, rows in (("External_Income_Lifecycle", life_rows), ("Holder_Equity", eq_rows),
                   ("Convergence", residual_rows), ("Sector_Ledger", sector_rows)):
    pd.concat(rows, ignore_index=True).to_csv(out / (name + ".csv"), index=False)
panel = annual.set_index(["case", "year"])
work, cap, holder, joint, low = (panel.loc[x] for x in ("WORK", "CAP", "HOLDER", "JOINT", "LOW"))
effects = {
    "cap": cap - work, "holder": holder - work, "joint": joint - work,
    "interaction": joint - cap - holder + work, "low_yield_given_joint": low - joint,
}
pd.concat([v.assign(effect=k) for k, v in effects.items()]).to_csv(out / "Effect_Decomposition.csv")
compare = work.loc[2055]
summary = pd.DataFrame([("selected_eight", compare.net_selected_eight_accrual),
                        ("remaining_external_accrual", compare.net_external_property_accrual-compare.net_selected_eight_accrual),
                        ("all_classified_property_accrual", compare.net_external_property_accrual),
                        ("nominal_gdp", compare.gdp_nominal), ("property_GNI_diagnostic", compare.gni_property_diagnostic)],
                       columns=["component", "trn_JPY"])
summary.to_csv(out / "GNI_Definition_2055.csv", index=False)
for file in sorted((root / "run-JOINT").glob("*.csv")):
    assert file.read_bytes() == (root / "run-REPEAT" / file.name).read_bytes(), file
    checks.append(("Joint repeat byte match " + file.name, 0, 0, "PASS"))
pd.DataFrame(checks, columns=["test", "maximum_abs_error", "tolerance", "status"]).to_csv(out / "Integration_Checks.csv", index=False)
print(annual.query("year==2055")[["case", "real_gdp", "gdp_nominal", "gni_property_diagnostic", "I_firm",
                                 "gg_pb", "cum_fiscal_gap", "payables_close"]].to_string(index=False))
print(summary.to_string(index=False))
print(f"PASS checks = {len(checks)}")
