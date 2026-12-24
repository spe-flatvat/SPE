"""Extract a narrow, non-transactional model summary for the comparison UI."""
import argparse
import csv
import json
import math
from pathlib import Path

INDICATORS = {
    "real_gdp": ("実質GDP", "兆円・2026年価格", "Kernel_ON_Annual", "real_gdp"),
    "gdp_nominal": ("名目GDP", "兆円・当年価格", "Kernel_ON_Annual", "gdp_nominal"),
    "hh_income": ("家計可処分所得", "兆円・発生ベース", "Kernel_ON_Annual", "HH_disposable"),
    "hh_consumption": ("家計消費", "兆円・現金決済後", "Kernel_ON_Annual", "cash_delivery_household_consumption"),
    "firm_investment": ("企業投資", "兆円・当年価格", "Kernel_ON_Annual", "I_firm"),
    "credit": ("企業向け貸出実行", "兆円・当年", "Credit_Annual", "executed_nfc"),
    "debt": ("政府債務", "兆円・期末", "Kernel_ON_Annual", "gg_debt"),
    "pb": ("政府基礎的財政収支", "兆円・当年", "Kernel_ON_Annual", "gg_pb"),
    "unraised": ("政府資金未調達", "兆円・当年", "Government_Market", "unraised"),
    "labor": ("有効労働指標", "モデル単位", "Kernel_ON_Annual", "labor"),
    "population": ("人口", "万人", "Kernel_ON_Annual", "population_10k"),
    "quote": ("新規企業貸出提示金利", "率・1＝100%", "Credit_Annual", "cr_quote"),
    "billed_nfc_rate": ("企業貸出の請求加重金利", "率・1＝100%", "NFC_Interest_Invoice", "rate"),
    "expected_loss": ("年率期待信用損失", "率・1＝100%（人工仮定）", "Credit_Annual", "cr_el"),
    "bank_profit": ("金融の企業所得", "兆円・発生ベース", "Bank_Income_Annual", "fin_profit"),
    "bank_bonds": ("銀行の国債引受", "兆円・当年", "Government_Market", "fin_actual"),
    "capital_ratio": ("銀行自己資本比率", "率・1＝100%", "Credit_Annual", "capital_ratio"),
    "row_unpaid": ("ROW未払", "兆円・期末", "Kernel_ON_Annual", "AP_ROW"),
    "investment_price": ("投資財価格代理", "指数", "Investment_Price_Annual", "investment_price"),
}
LABELS = {"OFF":"基準・追加候補OFF","E":"期待形成・過去3年","A":"銀行配分・比例",
          "B":"銀行評価・帳簿利率","CRR":"信用リスクのみ","CRP":"信用リスクと新規貸出金利",
          "CR":"信用リスク・金利・借入判断","INTEGRATED":"暫定統合候補"}

def load_file(directory, name):
    filtered = name == "NFC_Interest_Invoice"
    path = directory/(("Bank_Interest_Invoices" if filtered else name)+".csv")
    if not path.is_file():
        return {}
    with path.open(newline="") as stream:
        rows={}
        for row in csv.DictReader(stream):
            if filtered and (row["payer"] != "NFC" or row["kind"] != "loan"):
                continue
            year=int(row["year"])
            if year in rows:
                raise ValueError((path, "duplicate annual key", year))
            rows[year]=row
        return rows

def value(row, name):
    try:
        number = float(row.get(name, ""))
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None

def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("runs", type=Path)
    cli.add_argument("out", type=Path)
    cli.add_argument("--commit", required=True)
    cli.add_argument("--date", required=True)
    args = cli.parse_args()
    cases = []
    for tag, label in LABELS.items():
        directory = args.runs/tag
        tables = {t: load_file(directory, t) for _,_,t,_ in INDICATORS.values()}
        years = tables["Kernel_ON_Annual"]
        if not years:
            continue
        last = max(years)
        annual = [{"year": y, **{k: value(tables[t].get(y, {}), col)
                   for k, (_,_,t,col) in INDICATORS.items()}} for y in sorted(years)]
        cases.append(dict(id=tag, label=label, policy="SQ", scenario="ROW債なし",
                          status="30年確定" if last == 2055 else "限定STOP",
                          last=last, stop=None if last == 2055 else last+1,
                          assumption="固定基準" if tag=="OFF" else ("基準と同構成・未正式採用" if tag=="INTEGRATED" else "人工仮定を含む検証候補"),
                          annual=annual))
    metrics = {k: dict(label=v[0], unit=v[1]) for k,v in INDICATORS.items()
               if any(r.get(k) is not None for c in cases for r in c["annual"])}
    for c in cases:
        c["annual"] = [{k:v for k,v in r.items() if k=="year" or k in metrics} for r in c["annual"]]
    payload = dict(schema=1, date=args.date, model="M22＋Claude累積差分・独立検算",
                   commit=args.commit, cases=cases, metrics=metrics)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, allow_nan=False), encoding="utf-8")

if __name__ == "__main__":
    main()
