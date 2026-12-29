"""Markdown result and causal tracking tables from out/{Summary,Annual,Residuals,Claim_Decomposition,Claim_Identity}.csv. usage: tables.py OUT_DIR TABLES_MD"""
import sys
from pathlib import Path
import pandas as pd
out = Path(sys.argv[1])
s = pd.read_csv(out / "Summary.csv").set_index(["case", "year"])
a = pd.read_csv(out / "Annual.csv").set_index(["case", "year"])
P = ("SQ", "F", "N3")
NAMES = {"V1": "正式V1対照", "CA": "対外資産取得枠=経常黒字", "CAP1": "同+家計需要100%", "P100": "家計需要100%のみ",
         "CCB": "資本保全バッファー(Basel四分位)", "CCB2": "同(バッファー=最低比率)", "NA": "未払配当中は宣言停止", "RET50": "常時50%留保",
         "CANA": "黒字枠+未払停止", "L50": "正式設定の延長(人口トレンド)", "L50H": "正式設定の延長(人口固定)", "L50X": "黒字枠+未払停止の延長"}
def fmt(v, d=1):
    if pd.isna(v): return "―"
    return f"{v:,.{d}f}"
def table(cases, year, cols):
    head = "| 系列 | 政策 | " + " | ".join(c[1] for c in cols) + " |"
    lines = [head, "|---|---|" + "---:|" * len(cols)]
    for v in cases:
        for p in P:
            r = s.loc[(f"{v}_{p}", year)]
            lines.append(f"| {v} | {p} | " + " | ".join(fmt(r[c[0]], c[2]) for c in cols) + " |")
    return "\n".join(lines)
M = []
def h(t): M.append("\n## " + t + "\n")
M.append("# SPE 対外資金循環・長期制約・配当抑制：結果表と因果追跡表\n\n単位は兆円(比率は%)。実質値はモデルの実質系列。累計は2027年から当該年。全て研究計算であり正式結果ではない。\n\n系列：\n")
M.append("\n".join(f"- {k}：{v}" for k, v in NAMES.items()))
real = [("real_gdp", "実質GDP", 1), ("real_gdp_cum", "実質GDP累計", 1), ("real_cons_cum", "実質市場消費累計", 1),
        ("household_income", "家計所得", 1), ("firm_inv", "企業投資", 1), ("firm_inv_cum", "企業投資累計", 1)]
fin = [("credit_appr", "融資承認", 1), ("credit_demand", "融資需要", 1), ("bank_ratio_pct", "銀行資本比率%", 1),
       ("bank_equity", "銀行資本", 1), ("bank_div_payable", "未払配当", 1), ("nfc_loan_arrears", "企業延滞", 1)]
ext = [("export_claim", "輸出未収", 1), ("row_arrears_all", "対外未収全体", 1), ("foreign_assets", "居住者の対外証券", 1),
       ("hh_deposit", "家計預金", 1), ("gov_unpaid", "政府未払", 1)]
short = ["V1", "CA", "CAP1", "P100", "CCB", "CCB2", "NA", "RET50", "CANA"]
h("表1 2055年：実体経済"); M.append(table(short, 2055, real))
h("表2 2055年：銀行・企業"); M.append(table(short, 2055, fin))
h("表3 2055年：対外・家計・政府"); M.append(table(short, 2055, ext))
for y, n in ((2065, 4), (2075, 5)):
    h(f"表{n} {y}年：延長計算(境界感応度。予測ではない)")
    M.append(table(["L50", "L50H", "L50X"], y, real[:1] + real[3:5] + fin[:4] + fin[5:] + ext[:1] + ext[-1:]))
h("表6 融資が最初にゼロになる年と投資ゼロ年数(2075年まで)")
rows = ["| 系列 | 政策 | 初回年 | 投資ゼロ年数 |", "|---|---|---:|---:|"]
for v in ("L50", "L50H", "L50X"):
    for p in P:
        r = s.loc[(f"{v}_{p}", 2075)]
        rows.append(f"| {v} | {p} | {'なし' if pd.isna(r.first_zero_credit) else int(r.first_zero_credit)} | {int(r.zero_inv_years)} |")
M.append("\n".join(rows))
d = pd.read_csv(out / "Claim_Decomposition.csv").set_index("case")
h("表7 対外未収の累計分解(2027〜2055年)")
rows = ["| 系列 | 期首未収 | 輸出請求 | 財産所得請求 | 移転請求 | 利息 | 日本からの支払(−) | 対外証券取得(−) | ROW預金増減 | 2055年未収 | 残差 |",
        "|---|" + "---:|" * 10]
for c in [f"{v}_{p}" for v in ("V1", "CA", "CAP1") for p in P]:
    r = d.loc[c]
    rows.append(f"| {c} | " + " | ".join(fmt(r[k]) for k in ("opening_arrears_2027", "exports_billed", "property_billed", "transfers_billed", "coupons",
                "japan_paid_to_row", "foreign_assets_bought", "row_deposit_change", "row_arrears_2055")) + f" | {r.identity_residual:.1e} |")
M.append("\n".join(rows))
def path(title, cases, cols, years):
    h(title)
    for c in cases:
        M.append(f"\n**{c}**\n")
        rows = ["| 年 | " + " | ".join(x[1] for x in cols) + " |", "|---:|" + "---:|" * len(cols)]
        for y in years:
            r = a.loc[(c, y)]
            rows.append(f"| {y} | " + " | ".join(fmt(r[x[0]] * (100 if x[0] == "bank_capital_ratio" else 1), x[2]) for x in cols) + " |")
        M.append("\n".join(rows))
Y = [2030, 2035, 2038, 2040, 2045, 2050, 2052, 2054, 2055]
path("表8 因果追跡：対外未収→企業資金→融資→銀行", [f"{v}_{p}" for v in ("V1", "CA") for p in P],
     [("row_current_account_gap", "対外黒字(発生)", 1), ("foreign_assets_bought", "対外証券取得", 1), ("export_claim_close", "輸出未収", 1),
      ("export_cash", "輸出の当年入金", 1), ("nfc_credit_demand", "融資需要", 1), ("nfc_credit_approval", "融資承認", 1),
      ("nfc_loan_arrears", "企業延滞", 1), ("bank_capital_ratio", "資本比率%", 1)], Y)
path("表9 因果追跡：配当の宣言・支払・未払と銀行資本", [f"{v}_{p}" for v in ("V1", "NA", "CCB") for p in P],
     [("bank_div_declared", "宣言", 1), ("bank_div_paid", "支払", 1), ("bank_div_payable", "未払残", 1), ("bank_equity", "銀行資本", 1),
      ("bank_capital_ratio", "資本比率%", 1), ("nfc_credit_approval", "融資承認", 1)], [2036, 2038, 2040, 2045, 2050, 2052, 2054, 2055])
h("表10 副作用の経路：対照との差(NA − V1)")
for p in P:
    cols = [("real_market_hh_consumption", "実質市場消費"), ("household_income", "家計所得"), ("real_firm_formation", "実質企業投資"),
            ("exports", "輸出"), ("real_gdp", "実質GDP"), ("bank_div_paid", "配当支払"), ("nfc_loan_arrears", "企業延滞")]
    d_ = a.loc[f"NA_{p}"][[c for c, _ in cols]] - a.loc[f"V1_{p}"][[c for c, _ in cols]]
    rows = [f"\n**{p}**\n", "| 期間 | " + " | ".join(n for _, n in cols) + " |", "|---|" + "---:|" * len(cols)]
    for label, sel in (("2027〜2053累計", d_.loc[2027:2053].sum()), ("2054", d_.loc[2054]), ("2055", d_.loc[2055])):
        rows.append(f"| {label} | " + " | ".join("―" if (label.endswith("累計") and c == "nfc_loan_arrears") else fmt(sel[c]) for c, _ in cols) + " |")
    M.append("\n".join(rows))
r = pd.read_csv(out / "Residuals.csv").set_index("case")
i = pd.read_csv(out / "Claim_Identity.csv").set_index("case")
h("表11 会計照合(全系列の最大値)")
rows = ["| 項目 | 値 |", "|---|---:|"]
for c in r.columns:
    v = r[c].min() if c.startswith("min_") else r[c].max()
    rows.append(f"| {c} | {int(v) if float(v).is_integer() else format(v, '.3g')} |")
for c in i.columns:
    rows.append(f"| claim_{c} | {i[c].max():.1e} |")
rows.append(f"| claim_decomposition_residual_max | {d.identity_residual.abs().max():.1e} |")
M.append("\n".join(rows))
Path(sys.argv[2]).write_text("\n".join(M) + "\n", encoding="utf-8")
