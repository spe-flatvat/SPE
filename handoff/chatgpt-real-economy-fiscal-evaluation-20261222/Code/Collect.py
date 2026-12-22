"""Read frozen annual series, append verified native runs, and build the comparison."""
import json
from pathlib import Path
import re
import sys

import numpy as np
import pandas as pd

fixed, runs, out = map(Path, sys.argv[1:4])
prior_runs = Path(sys.argv[4]) if len(sys.argv) > 4 else None
tags = ("SQ", "F", "N3", "N3_BOTH")


def read(root, name):
    return pd.read_csv(root / (name + ".csv"), float_precision="round_trip", low_memory=False)


legacy = read(fixed, "Annual")
fiscal = read(fixed, "Fiscal_Annual")
keys = ["series", "year"]
frames = [legacy]
fiscals = [fiscal]
aux = []
invoices = []
checks = []


def check(series, name, values, tol=1e-8):
    a = np.abs(np.asarray(values, dtype=float))
    ok = bool(a.size and np.isfinite(a).all() and a.max() <= tol)
    checks.append(dict(series=series, check=name, maximum=a.max(), tolerance=tol, passed=ok))


def take_aux(folder, label):
    annual = read(folder, "Kernel_ON_Annual")
    fields = ["year", "defl", "desired_real", "labor", "ss_cash", "ss_inkind_market",
              "ss_inkind_nonmarket", "imputed_contrib", "C_hh", "C_npish",
              "b10_technology", "b10_labor", "b10_labor_index", "b10_disruption", "b10_damage", "b10_skill_factor"]
    records = annual[[key for key in fields if key in annual]].set_index("year")
    # Baseline demand fields on the anchor row are placeholders if omitted.
    for filename, mapping in [
        ("Underwriting_Accepted", {"net_need":"market_net_need", "offer":"market_offer",
         "frame":"market_frame", "settled":"market_settled", "unraised":"market_unraised",
         "above_frame":"market_above_frame"}),
    ]:
        ledger = read(folder, filename).set_index("year")
        records = records.join(ledger[list(mapping)].rename(columns=mapping))
    cash = read(folder, "Native_Government_Cash")
    cash = cash[cash.account.isin(["GOV_CENTRAL_LOCAL_POOL", "SOCIAL_SECURITY"])]
    if not cash.empty:
        g = cash.groupby("year")
        assert g.account.nunique().eq(2).all()
        fields = {"current_disbursements":"public_cash_current_out", "payables_open":"public_payables_open",
                  "payables_close":"public_payables_close", "old_cash_net":"public_prior_cash_net"}
        records = records.join(g[list(fields)].sum(min_count=2).rename(columns=fields))
    native = annual.set_index("year")
    records["government_consumption_nominal"] = (native.G_cash + native.G_noncash_cfc).where(native.index > 2026)
    records["public_investment_order_nominal"] = native.I_gg.where(native.index > 2026)
    trade = read(folder, "Trade_Invoices")
    public = trade[trade.item.str.startswith("capex_purchase") & trade.payer.eq("GOV")]
    cut = (public.identified_unfulfilled + public.supply_short).groupby(public.year).sum()
    records["public_investment_nominal"] = (native.I_gg - cut.reindex(native.index, fill_value=0)).where(native.index > 2026)
    records["service_output_cost_nominal"] = native.gov_output_cost.where(native.index > 2026)
    return records.reset_index().assign(series=label)


assert len(legacy) == 2490 and legacy.series.nunique() == 83
if prior_runs:
    for label in legacy.series.unique():
        folder = prior_runs / label
        if not (folder / "Kernel_ON_Annual.csv").is_file():
            continue
        frozen = legacy[legacy.series.eq(label)].set_index("year")
        native = read(folder, "Kernel_ON_Annual").set_index("year")
        for metric in ("real_gdp", "gdp_nominal", "capacity", "HH_disposable"):
            if metric in frozen and metric in native:
                mask = frozen[metric].notna()
                check(label, "fixed auxiliary provenance " + metric, frozen.loc[mask, metric] - native.loc[mask, metric])
        aux.append(take_aux(folder, label))

for tag in tags:
    label = f"BI_R0_{tag}_ANCHOR"
    folder = runs / label
    if not (folder / "Bank_Interest_Invoices.csv").is_file():
        if "--partial" in sys.argv:
            continue
        raise FileNotFoundError(folder / "Bank_Interest_Invoices.csv")
    a = read(folder, "Kernel_ON_Annual")
    assert a.year.tolist() == list(range(2026, 2056)), label
    check(label, "2026 anchor", a.loc[0, ["real_gdp", "gdp_nominal"]].to_numpy(float) - [580, 600], 0)
    frame = a[[key for key in legacy.columns if key in a]].copy()
    frame = frame.assign(series=label, comparator=f"FR_{tag}_ANCHOR", origin="R0_NATIVE")
    f = read(folder, "Kernel_ON_Fiscal").query("scope == 'GENERAL_GOVERNMENT'").assign(series=label)
    frames.append(frame)
    fiscals.append(f)
    aux.append(take_aux(folder, label))
    inv = read(folder, "Bank_Interest_Invoices")
    invoices.append(inv.assign(series=label))
    assert len(inv) == 116 and not inv.duplicated(["year", "payer", "payee", "kind"]).any()
    expected_rates = read(prior_runs / f"FR_{tag}_ANCHOR", "Direct_Interest_Basis") if prior_runs and (prior_runs / f"FR_{tag}_ANCHOR" / "Direct_Interest_Basis.csv").is_file() else None
    if expected_rates is not None:
        joined = inv.merge(expected_rates.rename(columns={"instrument":"kind"}), on=["year","payer","payee","kind"], validate="one_to_one")
        assert len(joined) == len(inv)
        check(label, "fixed OFF interest rates", joined.rate_x - joined.rate_y, 0)
    items = ["direct_loan_interest", "direct_deposit_interest"]
    ledger = read(folder, "ledger").query("item in @items and year > 2026").copy()
    ledger["kind"] = ledger.item.map(dict(zip(items, ("loan", "deposit"))))
    group = ["year", "payer", "payee", "kind"]
    li = ledger.groupby(group)[["accrued", "paid"]].sum().reindex(inv.set_index(group).index, fill_value=0)
    check(label, "bilateral accrual", li.accrued - inv.accrued.to_numpy())
    check(label, "bilateral payment", li.paid - inv.cash.to_numpy())
    check(label, "interest potential basis", inv.potential - inv.stock_open * inv.rate)
    check(label, "interest unpaid", inv.unpaid - inv.accrued + inv.cash)
    reserve = read(folder, "Bank_Reserve_Entries")
    check(label, "direct interest excluded from reserve proxy", [reserve.item.isin(items).sum()], 0)
    rep = read(folder, "Financial_Reproduction")
    for item in ["deposit_roll_residual", "reserve_roll_residual"]:
        check(label, item, rep[item])
    for item in ["deposits", "reserves", "equity", "insurer_custody"]:
        check(label, item + " year carry", rep[item+"_open"].iloc[1:].to_numpy() - rep[item+"_close"].iloc[:-1].to_numpy())
    cr = read(folder, "Credit_Annual").query("year > 2026")
    check(label, "equity roll", cr.equity_open + cr.retention_for_equity - cr.provision - cr.equity_close)
    check(label, "no duplicate credit interest", cr.net_interest_new, 0)
    bs = read(folder, "Balance_Sheets")
    for inst in ("DEP", "LOAN", "BOND", "FUND"):
        book = bs[bs.instrument.eq(inst)].groupby("year")[["close_asset", "close_liability"]].sum()
        check(label, "counterpart " + inst, book.close_asset - book.close_liability)
    iterations = read(folder, "Iterations").groupby("year").tail(1)
    from ast import literal_eval
    assert iterations.year.tolist() == list(range(2027, 2056))
    check(label, "convergence", iterations.residual_vector.map(lambda v: max(map(abs, literal_eval(v)))))
    check(label, "price identity", iterations.price_identity_residual, 1e-12)
    check(label, "capital year carry", a.capital_open.iloc[1:].to_numpy() - a.capital_close.iloc[:-1].to_numpy())

data = pd.concat(frames, ignore_index=True)
assert not data.duplicated(keys).any() and data.groupby("series").size().eq(30).all()
if aux:
    data = data.merge(pd.concat(aux, ignore_index=True), on=keys, how="left", suffixes=("", "_aux"), validate="one_to_one")
    for key in [v[:-4] for v in data if v.endswith("_aux")]:
        data[key] = data[key].combine_first(data.pop(key+"_aux"))

budget = pd.concat(fiscals, ignore_index=True)
fiscal_fields = ["primary_expenditure", "primary_revenue", "debt_open", "debt_close", "net_issuance",
                 "interest_paid", "interest_received", "need", "frame_cap_nominal", "uncovered_need",
                 "asset_drawdown", "asset_acquisition", "unallocated_cash"]
assert not budget.duplicated(keys).any()
data = data.merge(budget[keys + fiscal_fields].rename(columns={x:"fiscal_"+x for x in fiscal_fields}),
                  on=keys, how="left", validate="one_to_one")
data["debt_bridge_residual"] = data.fiscal_debt_close - data.fiscal_debt_open - data.fiscal_net_issuance
data["debt_funding_bridge_residual"] = (data.fiscal_debt_close - data.fiscal_debt_open + data.gg_pb
    - data.fiscal_interest_paid + data.fiscal_interest_received + data.fiscal_asset_drawdown
    - data.fiscal_asset_acquisition + data.fiscal_uncovered_need - data.fiscal_unallocated_cash)

price = data.defl.where(data.defl.gt(0)).combine_first(data.gdp_nominal.div(data.real_gdp.where(data.real_gdp.gt(0))))
base_price = 600 / 580
data["gdp_price_index_2026_100"] = 100 * price / base_price
data["purchasing_power_index_2026_100"] = 100 * base_price / price
metrics = {"hh_disposable_real_2026":"HH_disposable", "hh_cash_consumption_real_2026":"cash_delivery_household_consumption",
           "hh_cash_resource_real_2026":"HH_cash_resource"}
for target, source in metrics.items():
    data[target] = data[source] * base_price / price
    mask = data[target].notna()
    check("ALL", "conversion "+target, (data[target] * price / base_price - data[source])[mask])

gap = data.desired_real - data.capacity
data["demand_excess_real"] = gap.clip(lower=0)
data["capacity_slack_real"] = (-gap).clip(lower=0)
data["gdp_constraint"] = pd.Series(None, index=data.index, dtype=object)
anchor = data.year.eq(2026)
known = gap.notna() & ~anchor
data.loc[known, "gdp_constraint"] = np.where(gap[known] >= 0, "CAPACITY", "DEMAND")
inferred_demand = data.capacity.sub(data.real_gdp).gt(1e-8) & data.capacity.notna() & ~anchor
data.loc[~known & inferred_demand, "gdp_constraint"] = "DEMAND_INFERRED"
equal = data.capacity.sub(data.real_gdp).abs().le(1e-8) & ~anchor
data.loc[~known & equal, "gdp_constraint"] = "CAPACITY_OR_TIE"
data.loc[anchor, ["gdp_constraint", "demand_excess_real", "capacity_slack_real"]] = None
data["gdp_min_residual"] = (data.real_gdp - np.minimum(data.capacity, data.desired_real)).where(known)
for label in data.loc[data.origin.eq("R0_NATIVE"),"series"].unique():
    ix = data.series.eq(label) & known
    check(label, "GDP min(capacity, desired real)", data.loc[ix, "gdp_min_residual"])

comparison = data.set_index(keys)
diffs = []
for tag in tags:
    sequence = [f"FR_{tag}_ANCHOR"] + [f"BI_R{i}_{tag}_ANCHOR" for i in range(3)]
    columns = ["real_gdp","gdp_nominal","HH_disposable","hh_disposable_real_2026",
        "cash_delivery_household_consumption","hh_cash_consumption_real_2026","gg_pb","gg_debt",
        "nominal_tax","I_firm","fiscal_uncovered_need","market_settled"]
    for a,b in zip(sequence[1:],sequence):
        if a not in comparison.index.get_level_values("series") or b not in comparison.index.get_level_values("series"):
            continue
        delta = comparison.loc[a, columns] - comparison.loc[b, columns]
        for field in columns:
            data.loc[data.series.eq(a),"paired_delta_"+field] = data.loc[data.series.eq(a),"year"].map(delta[field])
        diffs.append(delta.reset_index().assign(series=a, comparator=b))

for cond in ("FR", "BI_R0", "BI_R1", "BI_R2"):
    for scope in ("ANCHOR", "BS"):
        tag = f"{cond}_SQ_{scope}"
        if tag not in comparison.index.get_level_values("series"):
            continue
        sq = comparison.loc[tag]
        selected = data.series.str.startswith(cond+"_") & data.series.str.endswith("_"+scope)
        for target in [*metrics, *metrics.values(), "gdp_price_index_2026_100"]:
            data.loc[selected, "sq_delta_"+target] = data.loc[selected,target] - data.loc[selected,"year"].map(sq[target])

price_rows = []
for scope in ("ANCHOR","BS"):
    f, sq = (comparison.loc[f"FR_{s}_{scope}"] for s in ("F","SQ"))
    pf, ps = (x.gdp_price_index_2026_100/100 for x in (f,sq))
    for target, source in list(metrics.items())[:2]:
        nominal = f[source] - sq[source]
        q = (f[target] - sq[target]) * ps
        p = sq[target] * (pf - ps)
        interaction = (f[target] - sq[target]) * (pf - ps)
        residual = nominal - q - p - interaction
        check(scope, "F nominal decomposition " + target, residual.dropna())
        price_rows.append(pd.DataFrame(dict(year=f.index,scope=scope,metric=source,nominal_delta=nominal,
                    quantity_proxy=q,price_component=p,interaction=interaction,residual=residual)).reset_index(drop=True))

out.mkdir(parents=True, exist_ok=True)
data.to_csv(out/"Annual.csv", index=False)
back = read(out,"Annual")
# Original fields may be supplemented where the fixed record was empty.
pd.testing.assert_frame_equal(back.iloc[:len(legacy)][legacy.columns].where(legacy.notna()),
                              legacy, check_exact=True, check_dtype=False)
pd.testing.assert_frame_equal(back, data.replace({None: np.nan}), check_exact=True, check_dtype=False)
budget.to_csv(out/"Fiscal_Annual.csv", index=False)
pd.concat(price_rows).to_csv(out/"F_Price_Decomposition.csv",index=False)
if diffs:
    pd.concat(diffs).to_csv(out/"R0_Differences.csv",index=False)
if invoices:
    pd.concat(invoices).to_csv(out/"R0_Interest_Invoices.csv",index=False)

html = (fixed/"Comparison_Standalone.html").read_text()
fields = json.loads(re.search(r"Object\.fromEntries\((\[.*?\])\.map",html)[1])
extra = {"hh_disposable_real_2026":"家計可処分所得・2026年価格代理",
         "hh_cash_consumption_real_2026":"家計現金消費・2026年価格代理",
         "hh_cash_resource_real_2026":"家計現金資源・2026年価格代理",
         "gdp_price_index_2026_100":"GDP価格指数（2026年＝100）",
         "purchasing_power_index_2026_100":"購買力代理指数（2026年＝100）",
         "desired_real":"潜在実質需要","capacity":"実質供給能力","gdp_constraint":"GDP拘束",
         "demand_excess_real":"需要超過（実質兆円）","capacity_slack_real":"供給余裕（実質兆円）",
         "market_offer":"引受提示","market_settled":"引受実現","market_unraised":"未調達",
         "debt_bridge_residual":"債務と純発行の残差","debt_funding_bridge_residual":"債務・資金橋渡し残差"}
extra.update({"government_consumption_nominal":"政府最終消費・名目",
              "public_investment_nominal":"公共投資・履行調整後・名目",
              "public_investment_order_nominal":"公共投資・発注・名目",
              "service_output_cost_nominal":"政府サービス産出・費用評価・名目",
              "public_cash_current_out":"政府・社保の当年現金支払",
              "public_payables_close":"政府・社保の期末未払",
              "ss_cash":"社会保障現金給付（モデル計上）",
              "ss_inkind_market":"社会保障現物・市場",
              "ss_inkind_nonmarket":"社会保障現物・非市場",
              "imputed_contrib":"帰属社会負担"})
extra.update({k:k for k in data if k.startswith(("fiscal_","paired_delta_","sq_delta_"))})
fields = list(dict.fromkeys([*fields, *extra]))
values = [[None if pd.isna(v) else v for v in row] for row in back[fields].itertuples(index=False,name=None)]
payload = json.dumps(values,ensure_ascii=False,allow_nan=False,separators=(",",":")).replace("<",r"\u003c")
pd.testing.assert_frame_equal(pd.DataFrame(json.loads(payload),columns=fields),back[fields],
                              check_exact=True,check_dtype=False)
content = f"const data={payload}.map(row=>Object.fromEntries({json.dumps(fields)}.map((key,i)=>[key,row[i]])));\n"
html, count = re.subn(r"const data=.*?;\n",lambda _:content,html,count=1)
assert count == 1
html = re.sub(r"<header>.*?</header>", f"""<header><h1>SPE 実質家計・GDP拘束・財政支出</h1>
<p>{back.series.nunique()}系列・{len(back):,}年次。2026–2055年。金額は兆円。家計実質値と購買力はGDPデフレータによる代理です。空欄は未取得または未同定です。</p>
<p>FRは固定OFF。R0は金利据置の決済区分修正。R1は貸出利率1.24%、R2はR1に預金費用率上限0.287%を適用します。paired_deltaはR0−OFF、R1−R0、R2−R1を表示します。</p></header>""",html,count=1,flags=re.S)
html = html.replace("==='BANK_INCOME_NATIVE'","==='R0_NATIVE'")
html = html.replace("const names={","const names="+json.dumps(extra,ensure_ascii=False)[:-1]+",")
html = html.replace("const stock=/_close", "const stock=/index|price|constraint|paired_delta|sq_delta/.test(k)||/_close")
(out/"Comparison_Standalone.html").write_text(html)
verification = pd.DataFrame(checks)
verification.to_csv(out/"Checks.csv",index=False)
assert verification.passed.all(), verification.loc[~verification.passed].to_string(index=False)
print(f"{back.series.nunique()} series, {len(back)} annual records, {len(checks)} checks")
