"""Collect solved native years, run conservation checks and update the standalone UI."""
import hashlib
import json
import re
import sys
from pathlib import Path

import pandas as pd

runs, fixed, out = map(Path, sys.argv[1:])
branches = ("C12", "C123")
policies = ("SQ", "F", "N3", "N3_BOTH")
cases = {f"{p}_{b}": (f"{p}_ANCHOR", b) for b in branches for p in policies}
checks = []


def read(folder, name):
    return pd.read_csv(folder / (name + ".csv"), float_precision="round_trip")


def check(series, name, residual, limit=1e-8):
    x = pd.Series(residual, dtype=float).abs()
    passed = bool(len(x) and x.notna().all() and (x <= limit).all())
    checks.append(dict(series=series, check=name, max_abs=x.max(), limit=limit, passed=passed))


def emit(name, rows):
    pd.concat(rows, ignore_index=True).to_csv(out / (name + ".csv"), index=False)


def settlement_lines(path, trace, series):
    cash = read(path, "ledger").query("year==2026").copy()
    nc = read(path, "noncash").query("year==2026").copy()
    nc["accrued"], nc["paid"] = nc.amount, 0.
    nc["noncash"] = nc.amount
    cash["noncash"] = 0.
    ab = pd.concat([cash, nc.drop(columns="amount")], ignore_index=True)
    ab["unpaid"] = ab.accrued - ab.paid - ab.noncash
    ab["series"] = series
    expected = {
        ("GOV","HH","government_imputed_compensation"): (trace.imputed_noncash, 0., trace.imputed_noncash),
        ("GOV","ROW","gov_supplies_via_producer_aggregate_import_content"): (trace.supplies_imports, trace.supplies_imports, 0.),
        ("GOV","NFC","capex_purchase"): (trace.capital_domestic, trace.capital_domestic, 0.),
        ("GOV","ROW","capex_purchase_import_content"): (trace.capital_imports, trace.capital_imports, 0.),
        ("UNID","NFC","demand_remainder_unidentified"): (trace.demand_after_capital, 0., trace.demand_after_capital),
    }
    remaining = 53.36933182572656 - trace.imputed_noncash - trace.supplies_imports - trace.capital_proxy
    expected["GOV","UNID","gov_expenditure_unclassified_payee"] = (remaining, remaining, 0.)
    check(series, "fixed pre-settlement parent", [trace.parent_before_capital - 63.555835963941334])
    for (p, q, item), expected_values in expected.items():
        x = ab[ab.payer.eq(p) & ab.payee.eq(q) & ab.item.eq(item)]
        check(series, item + " amount", x[["accrued","paid","noncash"]].sum().to_numpy() - expected_values)
        check(series, item + " count", [len(x) - (1 if expected_values[0] else 0)], 0.)
    check(series, "no invoice overpayment", ab.unpaid.clip(upper=0))
    check(series, "gross capital proxy by hand", [trace.capital_proxy -
        (25.288188308507337 * 0.9908933896274533 if trace.capital_branch=="C123" else 0.)])
    check(series, "domestic-only demand displacement",
          [trace.demand_before_capital-trace.demand_after_capital-trace.capital_domestic])
    check(series, "C1 cash financing requirement decrease",
          [trace.GOV_financing_need_delta+trace.imputed_noncash])
    return ab


def cap_table(path, series, annual):
    f = read(path,"Kernel_ON_Fiscal")
    center = f[f.scope.eq("CENTRAL")].set_index("year")
    market = read(path,"Government_Market").set_index("year")
    center = center.join(market[["net_need","offer","above_frame","settled","unabsorbed","unraised","fin_actual","hh_actual",
                                 "nfc_actual","ins_actual","confirmed_hh_cash","bank_deposit_creation",
                                 "reserves_added","boj_underwriting"]], how="left")
    center["nominal_gdp"] = annual.gdp_nominal
    center["previous_backlog_input"] = 0.
    center["frame_regime"] = "REF_FY19"
    center["frame_binds"] = (center.above_frame > 1e-8).where(center.above_frame.notna())
    center["cap_ratio"] = center.frame_cap_nominal / center.nominal_gdp
    center["gg_primary_balance"] = annual.gg_pb
    center["gg_debt"] = annual.gg_debt
    center["gg_debt_change"] = annual.gg_debt.diff()
    center["net_interest"] = center.interest_paid - center.interest_received
    gg = f[f.scope.eq("GENERAL_GOVERNMENT")].set_index("year")
    center["gg_net_interest"] = gg.interest_paid-gg.interest_received
    center["gg_uncovered_need"] = gg.uncovered_need
    choice = read(path,"Credit_Choice").query("kind=='GOV_BOND_BUY'").set_index("year")
    if not choice.empty and choice.index.is_unique:
        center = center.join(choice[["requested","screened","approved","reason"]].add_prefix("bank_choice_"))
    check(series,"frame at fixed GDP ratio",center.frame_cap_nominal-center.nominal_gdp*0.06569993)
    live = center.loc[2027:]
    check(series,"ordinary offer bounded by fixed frame",live.offer-live[["frame_cap_nominal","net_need"]].min(axis=1))
    check(series,"unmet funds from cap plus placement",live.unraised-live.above_frame-live.unabsorbed)
    check(series,"new issuance received",live.settled-live.net_issuance.clip(lower=0))
    return center.reset_index().assign(series=series)


prior = read(fixed,"Annual")
assert len(prior) == 1290 and prior.groupby("series").size().eq(30).all()
data, traces, ledger, stocks, journals, scopes, frames = [], [], [], [], [], [], []
for series, (reference, branch) in cases.items():
    path = runs / series
    a = read(path,"Kernel_ON_Annual").set_index("year")
    assert a.index.tolist() == list(range(2026,2056)), series
    t = read(path,"Anchor_Formation")
    assert len(t) == 1 and t.iloc[0].capital_branch == branch
    tr = t.iloc[0]
    traces.append(t.assign(series=series))
    check(series,"model GDP anchor",a.loc[2026,["real_gdp","gdp_nominal"]]-[580.,600.],0.)
    check(series,"opening transaction committed once",[tr.commits-1],0.)
    cash = settlement_lines(path,tr,series)
    ledger.append(cash)
    j = read(path,"accounting_journal")
    journals.append(j.assign(series=series))
    opening = read(path,"Opening_BS_Native")
    stocks.append(opening.assign(series=series))
    close = opening.query("stage=='2026_CLOSE_SETTLED'").set_index(["sector","instrument"])
    start = opening.query("stage=='2027_OPENING_COMMITTED'").set_index(["sector","instrument"])
    for col in ("model_asset","model_liability"):
        check(series,"2027 opening balances "+col,close[col]-start[col])
    bs = read(path,"Balance_Sheets")
    for instr in ("DEP","LOAN","FUND","BOND"):
        s = bs[bs.instrument.eq(instr)].groupby("year")[["close_asset","close_liability"]].sum()
        check(series,instr+" annual counterparty",s.close_asset-s.close_liability)
    gov = read(path,"Native_Government_Scopes")
    scopes.append(gov.assign(series=series))
    g = read(path,"Native_Government_Cash")
    check(series,"scope cash identity",g.cash_identity)
    check(series,"FIN deposit identity",g.fin_deposit_counterparty_residual)
    u = read(path,"UNID_Native_Annual").set_index("year")
    check(series,"UNID cash identity",u.residual)
    check(series,"capital roll forward",a.capital_close-a.capital_open-a.formation_real+a.depreciation_real)
    check(series,"fixed capital level at anchor",
          [a.loc[2026,"capital_close"]-prior.query("series==@reference and year==2026").capital_close.iloc[0]])
    columns = """real_gdp gdp_nominal capacity HH_cash_resource HH_disposable formation_real I_firm defl
                 cash_delivery_household_consumption capital_open capital_close depreciation_real nominal_tax gg_pb gg_debt""".split()
    v = a[columns].copy()
    v["hh_consumption_nominal"] = v.cash_delivery_household_consumption
    v["hh_consumption_real_gdp_price_proxy"] = v.hh_consumption_nominal/v.defl
    p = read(path,"Investment_Price_Annual").set_index("year")
    v = v.join(p[["investment_price","nominal_formation","firm_real_financed","firm_real_formation",
                  "replacement","expansion","shortfall"]])
    v["capital_conversion_price"] = v.investment_price
    v.loc[2026,"capital_conversion_price"] = 600/580
    v["investment_nominal"] = v.nominal_formation
    for metric, source in (("deposit_open","deposit_open"),("deposit_close","deposit_close"),
                           ("cash_net","cash_net"),("old_cash_net","cash_old"),("financing_net","financing_net")):
        v["UNID_"+metric] = u[source]
    govcash = g.query("account=='GOV_CENTRAL_LOCAL_POOL'").set_index("year")
    v["gov_cash_receipts"] = govcash.current_receipts
    v["gov_cash_paid"] = govcash.current_disbursements
    v["gov_cash_financing"] = govcash.financing_net
    v.loc[2026,"gov_cash_receipts"] = cash.loc[cash.payee.eq("GOV"),"paid"].sum()
    v.loc[2026,"gov_cash_paid"] = cash.loc[cash.payer.eq("GOV"),"paid"].sum()
    v.loc[2026,"gov_cash_financing"] = tr.gov_fixed_financing
    stock = bs.set_index(["year","sector","instrument"])
    for s in ("HH","NFC","ROW","GOV","SS","NPISH","UNID","FIN"):
        v[s+"_dep"] = stock.xs((s,"DEP"),level=("sector","instrument")).close_asset
        v[s+"_payables_close"] = a["AP_"+s]
    v["gov_deposit_close"] = v.GOV_dep
    v["ss_deposit_close"] = v.SS_dep
    v["fin_deposit_liability_close"] = stock.xs(("FIN","DEP"),level=("sector","instrument")).close_liability
    v["local_surplus_memo"] = gov.query("scope=='LOCAL'").set_index("year").memo_close
    v["uncovered_need"] = gov.groupby("year").funding_uncovered.sum()
    tax = read(path,"Tax_Sources")
    for source in ("income_tax","corporate_tax","consumption_tax"):
        v = v.join(tax[tax.source.eq(source)].groupby("year")[["accrued","cash","unpaid","old_cash"]].sum().add_prefix(source+"_"))
    v["origin"] = "GOV_CAPITAL_PROXY" if branch == "C123" else "GOV_NONCASH_IMPORT"
    for label in ("imputed_noncash","supplies_imports","capital_proxy","capital_domestic","capital_imports",
                  "demand_after_capital","gov_financing_to_hold_opening_cash"):
        v.loc[2026,label] = tr[label]
    data.append(v.reset_index().assign(series=series,comparator=reference))
    frames.append(cap_table(path, series, a))

for folder, series in (("SQ_OFF_FIXED","SQ_ANCHOR"),("SQ_BS_OFF","SQ_BS")):
    path = runs / folder
    a = read(path,"Kernel_ON_Annual").set_index("year")
    baseline = prior.query("series==@series").set_index("year")
    for col in ("gg_debt","gg_pb","real_gdp","gdp_nominal","formation_real"):
        published = baseline[col].dropna()
        check(series,"fixed baseline "+col,a.loc[published.index,col]-published,0.)
    for table, rows in ((ledger,"ledger"),):
        lc=read(path,rows).query("year==2026")
        nc=read(path,"noncash").query("year==2026").assign(paid=0.)
        nc["accrued"],nc["noncash"]=nc.amount,nc.amount
        lc["noncash"]=0.
        base_rows=pd.concat([lc,nc.drop(columns="amount")],ignore_index=True)
        base_rows["unpaid"]=base_rows.accrued-base_rows.paid-base_rows.noncash
        table.append(base_rows.assign(series=series))
    frames.append(cap_table(path,series,a))

row_cash=[]
for label, series in [*((x,x) for x in cases),("SQ_OFF_FIXED","SQ_ANCHOR"),("SQ_BS_OFF","SQ_BS")]:
    path=runs/label
    cash=read(path,"Cash_Annual")
    book=read(path,"Balance_Sheets").query("sector=='ROW' and instrument=='DEP'").set_index("year")
    row=read(path,"accounting_journal").query("sector=='ROW'").set_index("year")
    cash=cash.set_index("year").join(book[["open_asset","close_asset"]]).join(row[["cash_net","repayment_net","financing_net"]])
    check(series,"no BOP automatic financing",cash.bop_ca_financed)
    check(series,"ROW deposit roll",cash.close_asset-cash.open_asset-cash.cash_net-cash.repayment_net-cash.financing_net)
    row_cash.append(cash[["cash_in_ROW","cash_out_ROW","open_asset","close_asset","cash_net","repayment_net",
                         "financing_net","unpaid_ROW","dep_ROW","bop_ca_financed"]].reset_index().assign(series=series))
emit("ROW_Cash_Annual",row_cash)
for name, rows in (("Government_Formation",traces),("Transactions_2026",ledger),("Opening_BS",stocks),
                   ("Sector_Cash_Journal",journals),("Government_Scopes",scopes),("Fiscal_Cap_Annual",frames)):
    emit(name,rows)
allrows = pd.concat([prior,*data],ignore_index=True)
assert len(allrows)==1530 and not allrows.duplicated(["series","year"]).any()
allrows.to_csv(out/"Annual.csv",index=False)
back = read(out,"Annual")
pd.testing.assert_frame_equal(back.iloc[:1290][prior.columns],prior,check_exact=True,check_dtype=False)
annual = back.set_index(["series","year"])
metrics = ["real_gdp","gdp_nominal","hh_consumption_nominal","formation_real","nominal_tax","gg_pb","gg_debt",
           "uncovered_need","HH_dep","NFC_dep","ROW_dep","GOV_dep","UNID_dep","fin_deposit_liability_close"]
emit("Effects_Annual",[(annual.loc[s,metrics]-annual.loc[r,metrics]).reset_index().assign(series=s,comparator=r)
                       for s,(r,_) in cases.items()])

html = (fixed/"Comparison_Standalone.html").read_text()
oldcols = json.loads(re.search(r"Object\.fromEntries\((\[.*?\])\.map",html)[1])
extras = {"imputed_noncash":"政府帰属非現金","supplies_imports":"政府仕入輸入",
          "capital_proxy":"政府資本診断代理額","capital_domestic":"政府資本国内分",
          "capital_imports":"政府資本輸入分","demand_after_capital":"基準年需要残余",
          "gov_financing_to_hold_opening_cash":"期首預金維持に必要な純調達"}
cols = list(dict.fromkeys([*oldcols,*extras]))
payload = allrows[cols].to_json(orient="values",double_precision=15,force_ascii=False)
line = "const data="+payload+".map(row=>Object.fromEntries("+json.dumps(cols,ensure_ascii=False)+".map((key,i)=>[key,row[i]])));\n"
html, n = re.subn(r"const data=.*?;\n",lambda _:line,html,count=1)
assert n==1
html = re.sub(r"<header>.*?</header>", """<header><h1>SPE 政府非現金帰属・輸入決済・資本形成</h1>
<p>2026–2055年、C−0.5%平時。固定43系列、C1・C2の4系列、C3追加診断の4系列。単位は兆円。</p>
<p>C3総資本は2027年からの代理推計。消費の実質値はGDP価格代理。欠損は「—」。</p></header>""",
              html,count=1,flags=re.S)
html = html.replace("r.origin==='ANCHOR_TRANSFER_DIAGNOSTIC'","r.origin==='GOV_NONCASH_IMPORT'")
html = html.replace("const names={","const names="+json.dumps(extras,ensure_ascii=False)[:-1]+",")
assert not re.search(r'<(?:script|img)[^>]+src=|<link\b',html)
pd.testing.assert_frame_equal(pd.DataFrame(json.loads(payload),columns=cols).fillna(float("nan")),back[cols],
                              check_dtype=False,atol=1e-12,rtol=1e-12)
(out/"Comparison_Standalone.html").write_text(html)
q = pd.DataFrame(checks)
q.to_csv(out/"Checks.csv",index=False)
print(f"{q.passed.sum()}/{len(q)} native checks, {len(allrows)} HTML/CSV matched rows")
print(q[~q.passed].to_string(index=False))

def hashes(folder):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.glob("*.csv")}

match = []
a, b = hashes(runs/"N3_BOTH_C123"), hashes(runs/"N3_BOTH_REPEAT")
for name in sorted(a.keys() | b.keys()):
    match.append(dict(check="ON_REPEAT",file=name,first=a.get(name),second=b.get(name),passed=a.get(name)==b.get(name)))
ref = read(fixed,"Byte_Identity").query("comparison=='OFF'").set_index("file").first_sha256.to_dict()
off = hashes(runs/"SQ_BS_OFF")
for name in sorted(ref.keys()):
    match.append(dict(check="FIXED_SQ_OFF",file=name,first=ref[name],second=off.get(name),passed=ref[name]==off.get(name)))
m = pd.DataFrame(match)
m.to_csv(out/"Byte_Identity.csv",index=False)
print(m.groupby("check").passed.agg(["sum","count"]).to_string())
assert q.passed.all() and m.passed.all()
