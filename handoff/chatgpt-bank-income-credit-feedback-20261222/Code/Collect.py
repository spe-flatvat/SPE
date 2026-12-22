"""Collect only confirmed annual solver results and compare with frozen OFF."""
from ast import literal_eval
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

import pandas as pd

runs, fixed, fixed_runs, out = map(Path, sys.argv[1:])
metrics = ["real_gdp", "gdp_nominal", "HH_disposable", "HH_cash_resource", "cash_delivery_household_consumption",
           "I_firm", "formation_real", "nominal_tax", "gg_pb", "gg_debt", "uncovered_need",
           "bank_placement", "insurance_placement", "central_unraised"]
credit_fields = ["demand_hh", "demand_nfc", "approved_hh", "approved_nfc", "executed_hh", "executed_nfc",
                 "reserves_close", "deposits_close", "equity_close", "cap_capital", "signed_liquidity_at_screen",
                 "bank_cash_flow", "net_interest_new", "retention_for_equity", "provision"]
income_fields = ["fin_profit", "fin_tax", "fin_retention", "fin_dividend_declared", "fin_dividend_cash",
                 "net_direct_cash", "required_reserve_release_direct", "required_reserves_close",
                 "capital_ratio_close", "capital_headroom_close"]
invoice_fields = ["accrued", "cash", "unpaid", "prior_cash"]
stats, checks, reports = [], [], defaultdict(list)


def read(folder, key):
    return pd.read_csv(folder / (key + ".csv"), float_precision="round_trip",low_memory=False)


def append(name, data, label):
    reports[name].append(data.assign(series=label))


def verify(label, name, residual, tolerance=1e-8):
    residual = pd.Series(residual, dtype=float).abs()
    checks.append(dict(series=label, check=name, maximum=residual.max(), tolerance=tolerance,
                       passed=bool(len(residual) and residual.notna().all() and residual.max() <= tolerance)))


def collect(folder, label, live):
    annual = read(folder,"Kernel_ON_Annual").set_index("year")
    assert annual.index.to_list() == list(range(2026, 2026 + len(annual)))
    verify(label, "2026 GDP anchor", annual.loc[2026,["real_gdp","gdp_nominal"]]-[580.,600.], 0.)
    fiscal = read(folder,"Kernel_ON_Fiscal").query("scope == 'GENERAL_GOVERNMENT'").set_index("year")
    under = read(folder,"Underwriting_Accepted").set_index("year")
    candidates = read(folder,"Underwriting_Candidates")
    credit = read(folder,"Credit_Annual").query("year > 2026").set_index("year")
    reproduction = read(folder,"Financial_Reproduction").set_index("year")
    profit = read(folder,"enterprise_profit").query("sector == 'FIN'").set_index("year")
    money = annual[[f for f in metrics if f in annual]].copy()
    money["uncovered_need"] = fiscal.uncovered_need
    money["bank_placement"] = under.fin_actual
    money["insurance_placement"] = under.ins_actual
    money["central_unraised"] = under.unraised
    money["bank_free_liquidity"] = candidates.query("id=='GOV'").set_index("year").free_liquidity_before
    for k in credit_fields:
        money["bank_"+k] = credit[k]
    money["investment_price"] = read(folder,"Investment_Price_Annual").set_index("year").investment_price
    money["hh_consumption_nominal"] = money.cash_delivery_household_consumption
    money["hh_consumption_real_gdp_price_proxy"] = money.hh_consumption_nominal / annual.defl
    for f in ("defl", "capacity", "capital_open", "capital_close", "depreciation_real", "D_nfc_operating_cash_raw",
              "D_nfc_investment_budget", "F_room"):
        money[f] = annual[f]
    alias = {"retention_for_equity":"retention", "signed_liquidity_at_screen":"free_liquidity_signed"}
    for k in credit_fields:
        key = "reproduction_"+alias.get(k,k)
        money[key] = credit[k]
    for k in ("insurer_custody_close","current_interest_in_fin_cash","current_interest_out_fin_cash","principal"):
        money["reproduction_"+k] = reproduction[k]

    ledger = read(folder,"ledger")
    paid_prior = read(folder,"repayments")
    items = {"direct_loan_interest":"loan", "direct_deposit_interest":"deposit"}
    rows = ledger[ledger.item.isin(items) & ledger.year.gt(2026)].copy()
    rows["kind"] = rows.item.map(items)
    prior = paid_prior[paid_prior.item.isin(items) & paid_prior.year.gt(2026)].copy()
    prior["kind"] = prior.item.map(items)
    group = ["year","payer","payee","kind"]
    actual = rows.groupby(group)[["accrued","paid"]].sum().rename(columns={"paid":"cash"})
    actual["prior_cash"] = prior.groupby(group).paid.sum().reindex(actual.index,fill_value=0.)
    actual["unpaid"] = actual.accrued - actual.cash
    if live:
        inv = read(folder,"Bank_Interest_Invoices").set_index(group)
        income = read(folder,"Bank_Income_Annual").set_index("year")
        actual = actual.reindex(inv.index,fill_value=0.)
        for f in invoice_fields:
            verify(label,"claim agrees to native ledger "+f,inv[f]-actual[f])
        matches = inv.xs("loan",level="kind")
        verify(label,"loan interest is on gross opening stock", matches.accrued-matches.stock_open*.0124)
        for borrower in ("HH","NFC"):
            opening = matches.xs(borrower,level="payer").droplevel("payee").stock_open
            verify(label,"total opening loan basis "+borrower,opening-credit["loans_open_"+borrower.lower()])
        if label.startswith("BI_R2_"):
            verify(label,"R2 deposit ceiling", (inv.xs("deposit",level="kind").rate-.00287).clip(lower=0.),0.)
        verify(label,"one annual interest commit",income.committed-1.,0.)
        verify(label,"no direct profit reserve creation",income.reserve_proxy_created,0.)
        verify(label,"no separate new interest",credit.net_interest_new,0.)
        reserves = read(folder,"Bank_Reserve_Entries")
        verify(label,"no direct interest in reserve proxy", [reserves.item.isin(items).sum()],0.)
        append("Interest_Invoices",inv.reset_index(),label)
    else:
        frozen_credit = read(fixed,"Credit_Annual").query("series == @label and year > 2026").set_index("year")
        for f in credit_fields:
            verify(label,"fixed credit replay "+f,credit[f]-frozen_credit[f],0.)
        frozen_reserve = read(fixed,"Reserve_Cash_Ledger").query("series == @label and phase == 'CURRENT'").copy()
        selected = frozen_reserve[frozen_reserve.item.isin(items)].copy()
        selected["payer"] = selected.counterparty.where(selected.item.eq("direct_loan_interest"),"FIN")
        selected["payee"] = selected.counterparty.where(selected.item.eq("direct_deposit_interest"),"FIN")
        selected["kind"] = selected.item.map(items)
        expected_cash = selected.groupby(group).signed_proxy_flow.sum().abs()
        verify(label,"fixed direct interest cash", actual.cash.reindex(expected_cash.index,fill_value=0.)-expected_cash,0.)
        basis = read(folder,"Direct_Interest_Basis").rename(columns={"instrument":"kind"}).set_index(group)
        verify(label,"fixed direct interest accrual",actual.accrued.reindex(basis.index,fill_value=0.)-basis.matched)
        inv = actual
        income = pd.DataFrame(index=credit.index)
        income["fin_profit"] = profit.entrepreneurial_profit
        income["fin_tax"] = profit.tax_accrued
        income["fin_retention"] = profit.retention_accrual
        income["fin_dividend_declared"] = profit.dividend_declared
        income["fin_dividend_cash"] = credit.dividends_paid
        income["required_reserves_close"] = credit.liq_min_parameter * credit.deposits_close
        income["capital_ratio_close"] = credit.capital_ratio
        append("Interest_Invoices",actual.reset_index(),label)
    for f in income_fields:
        if f in income:
            money["bank_"+f] = income[f]
    for kind,direction in (("loan","payer"),("deposit","payee")):
        for sector in ("HH","NFC"):
            temp = inv.reset_index()
            for f in invoice_fields:
                money[f"bank_{kind}_{sector}_{f}"] = temp[(temp.kind==kind)&(temp[direction]==sector)].set_index("year")[f]
    append("Bank_Income",income.reset_index(),label)
    append("Credit_Annual",credit.reset_index(),label)
    append("Candidates",candidates,label)
    append("Fiscal_Annual",fiscal.reset_index(),label)
    if live:
        iterations = read(folder,"Iterations").groupby("year").tail(1).copy()
        iterations["max_residual"] = iterations.residual_vector.map(lambda v: max(map(abs,literal_eval(v))))
        iterations["committed"] = iterations.year.isin(credit.index)
        append("Convergence",iterations[["year","iteration","max_residual","cash_fiscal_delta",
                                         "expenditure_residual","price_identity_residual","committed"]],label)
        accepted = iterations[iterations.committed]
        assert accepted.year.to_list() == credit.index.to_list()
        for f in ("max_residual","cash_fiscal_delta","expenditure_residual","price_identity_residual"):
            verify(label,"convergence "+f,accepted[f],1e-12 if f=="price_identity_residual" else 1e-8)
        for stock in ("reserves","deposits","equity","insurer_custody"):
            verify(label,"continuous "+stock,reproduction[stock+"_open"].iloc[1:].to_numpy() -
                   reproduction[stock+"_close"].iloc[:-1].to_numpy())
        verify(label,"deposit roll",reproduction.deposit_roll_residual)
        verify(label,"reserve roll",reproduction.reserve_roll_residual)
        verify(label,"equity roll",credit.equity_open + credit.retention_for_equity - credit.provision-credit.equity_close)
        verify(label,"private custody roll",reproduction.insurer_custody_open+reproduction.insurer_coupon-
               reproduction.insurer_purchase-reproduction.insurer_custody_close)
        for instrument, balances in read(folder,"Balance_Sheets").groupby("instrument"):
            if instrument in ("LOAN","DEP","BOND","FUND"):
                total=balances.groupby("year")[["close_asset","close_liability"]].sum()
                verify(label,"matched "+instrument,total.close_asset-total.close_liability)
        cb = read(folder,"BOJ_Annual")
        verify(label,"no reserve issuance",cb.new_reserves,0.)
        verify(label,"no automatic BOJ takeup",cb.automatic_underwriting,0.)
        verify(label,"no facilities",credit.facility_draw,0.)
        verify(label,"no BOP plug",read(folder,"Cash_Annual").bop_ca_financed,0.)
        verify(label,"no automatic market funding",under.automatic_funding,0.)
        verify(label,"no reserves added through issue",under.reserves_added,0.)
        verify(label,"market placement balances",under.settled-under[["fin_actual","hh_actual","nfc_actual","ins_actual"]].sum(axis=1))
        verify(label,"bounded placement",(under.settled-under.offer).clip(lower=0.))
    return money


legacy = read(fixed,"Annual")
assert len(legacy)==2010 and legacy.groupby("series").size().eq(30).all()
all_frames, compare = [], {}
for policy in ("SQ","F","N3","N3_BOTH"):
    for scope in ("ANCHOR","BS"):
        tag = f"{policy}_{scope}"
        off = "FR_"+tag
        compare[off] = collect(fixed_runs/off,off,False)
        for mode in ("R1","R2"):
            label = f"BI_{mode}_{tag}"
            path = runs/label
            if not (path/"Bank_Interest_Invoices.csv").is_file():
                stats.append(dict(series=label,years=0,last_year=None,status="NO_ACCEPTED_OUTPUT"))
                continue
            data = collect(path,label,True)
            compare[label] = data
            stats.append(dict(series=label,years=len(data),last_year=int(data.index.max()),
                              status="COMPLETE" if len(data)==30 else "PARTIAL"))
            all_frames.append(data.reset_index().assign(series=label,comparator=off,origin="BANK_INCOME_NATIVE"))

pd.DataFrame(stats).to_csv(out/"Completion.csv",index=False)
for name, books in reports.items():
    pd.concat(books,ignore_index=True).to_csv(out/(name+".csv"),index=False)

annual = pd.concat([legacy,*all_frames],ignore_index=True)
compare_columns = sorted({k for label,df in compare.items() for k in df if k.startswith("bank_")})
for label, data in compare.items():
    if label.startswith("FR_"):
        mask = annual.series.eq(label)
        for k in compare_columns:
            if k not in legacy and k in data:
                annual.loc[mask,k] = annual.loc[mask,"year"].map(data[k])
annual.to_csv(out/"Annual.csv",index=False)
back = read(out,"Annual")
pd.testing.assert_frame_equal(back.iloc[:2010][legacy.columns],legacy,check_exact=True,check_dtype=False)

all_diffs = []
for label, a in compare.items():
    if not label.startswith("BI_"):
        continue
    _,mode,tag = label.split("_",2)
    for base in ["FR_"+tag] + (["BI_R1_"+tag] if mode=="R2" and "BI_R1_"+tag in compare else []):
        b = compare[base]
        overlap = a.index.intersection(b.index)
        common = [f for f in a if f in b and (f in metrics or f.startswith("bank_"))]
        all_diffs.append((a.loc[overlap,common]-b.loc[overlap,common]).reset_index()
                         .assign(series=label,comparator=base))
if all_diffs:
    diff=pd.concat(all_diffs,ignore_index=True)
    diff.to_csv(out/"Effects_Annual.csv",index=False)
    diff[diff.year.eq(2055)].to_csv(out/"Effects_2055.csv",index=False)
    stock_names = {"gg_debt","bank_cap_capital","bank_capital_ratio_close","bank_capital_headroom_close",
                   "bank_signed_liquidity_at_screen","bank_required_reserves_close","bank_free_liquidity"}
    flow = [c for c in diff if c not in stock_names and not c.endswith("_close") and c not in ("year","series","comparator")]
    diff[diff.year>2026].groupby(["series","comparator"])[flow].sum(min_count=29).to_csv(out/"Effects_Cumulative.csv")
    read(out,"Candidates").query("2044 <= year <= 2047").to_csv(out/"Candidate_Competition_2044_2047.csv",index=False)

identity = []
for label,a,b in (("OFF",runs/"BI_OFF",fixed_runs/"FR_SQ_BS"),
                  ("REPEAT",runs/"BI_REPEAT",runs/"BI_R2_N3_BOTH_ANCHOR")):
    for name in sorted({p.name for path in (a,b) for p in path.glob("*.csv")}):
        def digest(folder):
            p=folder/name
            return sha256(p.read_bytes()).hexdigest() if p.is_file() else None
        first,second=digest(a),digest(b)
        identity.append(dict(check=label,file=name,sha256=first,reference_sha256=second,match=first is not None and first==second))
id_frame=pd.DataFrame(identity)
id_frame.to_csv(out/"Byte_Identity.csv",index=False)

html=(fixed/"Comparison_Standalone.html").read_text()
fields=json.loads(re.search(r"Object\.fromEntries\((\[.*?\])\.map",html)[1])
fields=list(dict.fromkeys([*fields,*compare_columns]))
payload=annual[fields].to_json(orient="values",double_precision=15,force_ascii=False)
inline="const data="+payload+".map(row=>Object.fromEntries("+json.dumps(fields,ensure_ascii=False)+".map((key,i)=>[key,row[i]])));\n"
html,n=re.subn(r"const data=.*?;\n",lambda _:inline,html,count=1)
assert n==1
html=re.sub(r"<header>.*?</header>", """<header><h1>SPE 金融利息と信用供給</h1>
<p>2026–2055年、C−0.5%平時。R1は貸出利率1.24%、R2はR1に預金費用率上限0.287%を適用。金額は兆円。</p></header>""",html,count=1,flags=re.S)
html=html.replace(".origin==='FIN_REPRODUCTION_NATIVE'",".origin==='BANK_INCOME_NATIVE'")
html=html.replace("k==='capital_open';","k==='capital_open'||/ratio|headroom|free_liquidity|liquidity_at_screen|cap_capital/.test(k);")
names = {"bank_fin_profit":"FIN企業家利益","bank_fin_tax":"FIN法人税発生",
         "bank_fin_retention":"FIN留保","bank_fin_dividend_cash":"FIN配当現金",
         "bank_required_reserve_release_direct":"利息決済による必要準備解放",
         "bank_required_reserves_close":"期末必要準備","bank_capital_headroom_close":"期末資本余地",
         "bank_signed_liquidity_at_screen":"審査時の符号付き自由流動性"}
for kind,label in (("loan","貸出利息"),("deposit","預金利息")):
    for sector,name in (("HH","家計"),("NFC","企業")):
        for f,suffix in (("accrued","発生"),("cash","現金"),("unpaid","当年未払"),("prior_cash","旧年分現金")):
            names[f"bank_{kind}_{sector}_{f}"]=f"{name}の{label}・{suffix}"
html=html.replace("const names={","const names="+json.dumps(names,ensure_ascii=False)[:-1]+",")
assert not re.search(r'<(?:script|img)[^>]+src=|<link\b',html)
pd.testing.assert_frame_equal(pd.DataFrame(json.loads(payload),columns=fields).fillna(float("nan")),back[fields],
                               check_dtype=False,atol=1e-12,rtol=1e-12)
(out/"Comparison_Standalone.html").write_text(html)
audit=pd.DataFrame(checks)
audit.to_csv(out/"Checks.csv",index=False)
print(pd.DataFrame(stats).status.value_counts())
print("HTML/CSV",len(back),"rows;",int(audit.passed.sum()),"/",len(audit),"checks")
print(audit[~audit.passed].to_string(index=False))
print(id_frame.groupby("check").match.agg(["sum","count"]).to_string())
assert audit.passed.all() and id_frame.match.all()
