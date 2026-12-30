"""Compare accepted annual paths, preserving missing values in fixed aggregate controls."""
import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd

METRICS = {
    "real_gdp": "実質GDP", "nominal_gdp": "名目GDP", "real_market_hh_consumption": "実質市場消費",
    "real_firm_formation": "企業実質投資", "formation": "総実質資本形成",
    "real_capital_close": "期末実質資本", "real_capacity": "生産能力",
    "household_income": "家計発生可処分所得", "price": "固定価格GDPデフレーター",
    "saving": "家計貯蓄", "nfc_credit_execution": "企業貸出実行",
    "government_debt": "政府債務", "government_unpaid": "政府未払",
    "hh_deposits": "家計預金", "real_desired": "希望需要",
    "market_price": "市場消費価格指数", "income_at_market_prices": "市場消費価格で換算した所得",
    "hh_cash_receipts": "家計現金受取", "hh_cash_living": "現金生活支出",
    "hh_cash_saving": "家計純現金貯蓄", "hh_principal_paid": "家計の元本返済",
    "hh_financial_acquisition": "家計の金融資産取得実行",
    "replacement_shift": "消費から更新投資に振り替えた名目注文",
}
FIELDS = {
    "Kernel_ON_Annual": {"real_gdp": "real_gdp", "nominal_gdp": "gdp_nominal",
        "real_firm_formation": "capital_firm_real", "formation": "formation_real",
        "real_capital_close": "capital_close", "real_capacity": "capacity", "household_income": "HH_disposable",
        "saving": "HH_saving", "hh_deposits": "DEP_HH", "government_debt": "gg_debt",
        "government_unpaid": "AP_GOV", "real_desired": "desired_real", "capital_open": "capital_open",
        "depreciation": "depreciation_real", "real_volume": "real_volume",
        "replacement_shift": "native_replacement_transfer"},
    "Volume_Measure_Annual": {"real_gdp": "real_gdp_constant_price",
        "real_market_hh_consumption": "market_volume_constant_price", "price": "gdp_deflator_constant_price", "market_price":"market_price_index"},
    "HH_Asset_Annual": {"hh_cash_receipts":"cash_receipts","hh_cash_saving":"net_cash_saving",
        "hh_cash_living":"cash_living","hh_principal_paid":"principal_paid","hh_equity":"equity_executed",
        "hh_foreign":"foreign_executed","hh_bond":"bond_executed"},
    "Credit_Annual": {"nfc_credit_execution": "executed_nfc"},
    "Risk_Events": {"damage": "applied_damage_real", "repair": "applied_repair_real"},
}
YEARS = list(range(2026, 2076))


def extract(path):
    annual = pd.DataFrame(index=pd.Index(YEARS, name="year"))
    for file, columns in FIELDS.items():
        table = pd.read_csv(path/(file+".csv")).set_index("year")
        for dst, src in columns.items():
            if src in table:
                annual[dst] = table[src].reindex(YEARS).combine_first(
                    annual.get(dst, pd.Series(index=annual.index, dtype=float)))
    annual["income_at_market_prices"] = annual.household_income/annual.market_price
    annual["hh_financial_acquisition"] = annual[["hh_equity","hh_foreign","hh_bond"]].sum(axis=1,min_count=3)
    return annual


def audit(path, annual, stock):
    iterations = pd.read_csv(path/"Iterations.csv")
    if "phase" in iterations:
        iterations = iterations[iterations.phase.isna()]
    terminal = iterations.groupby("year").tail(1)
    residual = max(terminal.residual_vector.map(lambda x: max(map(abs, json.loads(x)))))
    volumes = pd.read_csv(path/"Volume_Measure_Annual.csv")
    capital = annual.real_capital_close - annual.capital_open + annual.depreciation - annual.formation + annual.damage - annual.repair
    carry = annual.capital_open - annual.real_capital_close.shift(1)
    carry.loc[2035] -= stock
    return dict(years=annual.real_gdp.count(), last_year=terminal.year.max(),
        accepted_residual_max=residual, capital_roll_max=capital.abs().max(),
        capital_carry_max=carry.abs().max(), nominal_identity_max=volumes.gdp_components_residual.abs().max())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("runs", "logs", "fixed", "output"):
        p.add_argument(arg,type=Path)
    a=p.parse_args()
    fixed=pd.read_csv(a.fixed)
    fixed["price"]=fixed.nominal_gdp/fixed.real_gdp
    for key, prior in (("depreciation","capital_depreciation"),("damage","capital_damage"),("repair","capital_repair")):
        fixed[key]=fixed[prior]
    fixed["capital_open"]=fixed.groupby("case").real_capital_close.shift()
    fixed["formation"]=fixed.real_capital_close-fixed.capital_open+fixed.depreciation+fixed.damage-fixed.repair
    data={name:g.set_index("year").drop(columns="case") for name,g in fixed.groupby("case") if name in ("JOIN_SQ","JOIN_F","JOIN_N3")}
    mechanical = []
    for key, baseline in data.items():
        depreciation = 0.0734790496342681
        for year in (2035, 2036, 2040, 2045):
            row = baseline.loc[year]
            delta_stock = (1-depreciation)**(year-2035)
            productive = row.capital_open-row.damage
            d_capacity = row.real_capacity*((1+delta_stock/productive)**0.35-1)
            mechanical.append(dict(case=key, year=year, delta_open_stock=delta_stock,
                delta_capacity=d_capacity, held_fixed="formation, damage, repair, labor, technology, operation"))
    pd.DataFrame(mechanical).to_csv(a.output/"Mechanical_Response.csv",index=False)
    checks, files, cash, diffs, stocks = [], [], [], [], []
    fresh = {}
    for path in sorted(a.runs.glob("X_GROWTH_*")):
        for file in sorted(path.glob("*.csv")):
            body=file.read_bytes()
            files.append(dict(case=path.name, path=file.relative_to(a.runs).as_posix(),
                bytes=len(body), sha256=hashlib.sha256(body).hexdigest()))
        if not (path/"Kernel_ON_Annual.csv").is_file():
            continue
        key=path.name.removeprefix("X_GROWTH_")
        annual=extract(path)
        check=audit(path,annual,1. if key.startswith(("STOCK_", "SHORT_STOCK_")) else 0.)
        check["case"]=key
        check["stop"]=any("STOP" in f.read_text(errors="replace") for f in path.glob("job/staged/*/Execution.log"))
        checks.append(check)
        check["additional_identity_pass"] = all(pd.notna(check[k]) and check[k] <= 1e-8
            for k in ("accepted_residual_max", "capital_roll_max", "capital_carry_max", "nominal_identity_max"))
        last = 2045 if key.startswith(("INCOME20_", "ORDER20_")) else 2055 if key.startswith(("SHORT_", "ORDER30_")) else 2075
        if check["years"] != last-2025 or check["last_year"] != last or check["stop"]:
            continue
        fresh[key]=annual
        data[key]=annual
        ledger=pd.read_csv(path/"ledger.csv")
        y=ledger[ledger.year.isin((2034,2035,2036,2040,2045))]
        cash.append(y.groupby(["year","payer","payee","item"],as_index=False)[["accrued","paid"]].sum().assign(case=key))
    short=a.runs/"X_GROWTH_SHORT_STOCK_SQ"
    long=a.runs/"X_GROWTH_STOCK_SQ"
    if (short/"Kernel_ON_Annual.csv").is_file() and (long/"Kernel_ON_Annual.csv").is_file():
        period=[]
        for file in ("Kernel_ON_Annual","Credit_Annual","ROW_Funding","Volume_Measure_Annual"):
            source=[pd.read_csv(folder/(file+".csv")).query("year <= 2055").reset_index(drop=True) for folder in (short,long)]
            period.append(dict(file=file,rows_30=len(source[0]),rows_50_prefix=len(source[1]),exact_match=source[0].equals(source[1])))
        pd.DataFrame(period).to_csv(a.output/"Period_Check_New.csv",index=False)
    for key, annual in fresh.items():
        policy=key.split("_")[-1]
        reference=fresh.get("CONTROL_SQ",data["JOIN_SQ"]) if policy=="SQ" and key!="CONTROL_SQ" else data["JOIN_"+policy]
        active=annual.index[annual.real_gdp.notna()]
        diff=annual.reindex(index=active,columns=METRICS)-reference.reindex(index=active,columns=METRICS)
        diff["case"]=key
        diff["reference"]="CONTROL_SQ" if reference is fresh.get("CONTROL_SQ") else "JOIN_"+policy
        diffs.append(diff.reset_index())
        channels=["capital_open","real_capital_close","formation","depreciation","damage","repair","real_capacity"]
        capital=annual.loc[active,channels]-reference.reindex(active)[channels]
        capital["case"]=key
        capital["other_volume_change"] = 0.
        if key.startswith(("STOCK_", "SHORT_STOCK_")):
            capital.loc[2035,"other_volume_change"]=1.
        stocks.append(capital.reset_index())
    exported=pd.concat({k:v.reindex(columns=METRICS) for k,v in data.items()},names=["case","year"]).reset_index().dropna(subset=["real_gdp"])
    exported.to_csv(a.output/"Annual.csv",index=False)
    exported[exported.year.le(2055)].to_csv(a.output/"Annual_30.csv",index=False)
    pd.DataFrame(checks).to_csv(a.output/"Checks.csv",index=False)
    pd.DataFrame(files).to_csv(a.output/"Raw_Index.csv",index=False)
    if stocks:
        pd.concat(stocks,ignore_index=True).to_csv(a.output/"Capital_Channel.csv",index=False)
    if diffs:
        delta=pd.concat(diffs,ignore_index=True)
        delta.to_csv(a.output/"Annual_Differences.csv",index=False)
        delta[delta.year.isin([2034,2035,2036,2040,2045,2055,2075])].to_csv(a.output/"Response.csv",index=False)
    if "CONTROL_SQ" in fresh:
        funding=[]
        for key in ("CONTROL_SQ","INCOME_SQ","INCOME20_SQ","ORDER20_SQ","ORDER30_SQ","ORDER_SQ"):
            if key not in fresh:
                continue
            folder=a.runs/("X_GROWTH_"+key)
            fiscal=pd.read_csv(folder/"Kernel_ON_Fiscal.csv")
            central=fiscal.loc[(fiscal.year.eq(2035)) & fiscal.scope.eq("CENTRAL")].iloc[0]
            market=pd.read_csv(folder/"Government_Market.csv").set_index("year").loc[2035]
            fields=("primary_expenditure","primary_revenue","asset_drawdown","assets_close","net_issuance","debt_close","arrears_financing","uncovered_need")
            record={name:central.get(name) for name in fields}
            record.update({f"market_{name}":market.get(name) for name in
                           ("settled","fin_actual","hh_actual","nfc_actual","ins_actual","unraised")})
            funding.append(dict(case=key,**record))
        fiscal=pd.DataFrame(funding).set_index("case")
        pd.concat({"level":fiscal,"delta_vs_CONTROL_SQ":fiscal-fiscal.loc["CONTROL_SQ"]},names=["view"]).to_csv(a.output/"Funding_2035.csv")
    if cash:
        accounts=pd.concat(cash,ignore_index=True)
        accounts.to_csv(a.output/"Cash_Routes.csv",index=False)
        if "CONTROL_SQ" in fresh:
            cols=["year","payer","payee","item"]
            base=accounts[accounts.case.eq("CONTROL_SQ")].set_index(cols)[["accrued","paid"]]
            flows=[]
            for key in ("INCOME_SQ","INCOME20_SQ","ORDER20_SQ","ORDER30_SQ","ORDER_SQ"):
                if key in fresh:
                    trial=accounts[accounts.case.eq(key)].set_index(cols)[["accrued","paid"]]
                    flows.append(trial.subtract(base,fill_value=0).reset_index().assign(case=key))
            if flows:
                pd.concat(flows).to_csv(a.output/"Cash_Route_Differences.csv",index=False)
    html=(Path(__file__).parent/"Comparison.template.html").read_text()
    payload=exported.to_json(orient="split",index=False)
    (a.output/"Comparison.html").write_text(html.replace("/* METRICS */",json.dumps(METRICS,ensure_ascii=False)).replace("/* DATA */",payload))

if __name__=="__main__":
    main()
