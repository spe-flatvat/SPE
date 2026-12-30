"""Summarize observed endpoints, mechanism contrasts, and model limitations."""
from pathlib import Path
import sys
import pandas as pd

root = Path(sys.argv[1])
annual = pd.read_csv(root / "Annual.csv").set_index(["case", "year"])
checks = pd.read_csv(root / "Checks.csv")
period = pd.read_csv(root / "Period_Check.csv")
metrics = {
    "real_gdp": "実質GDP", "household_income": "家計所得", "real_market_hh_consumption": "実質消費",
    "real_firm_formation": "実質企業投資", "real_capacity": "生産能力",
    "government_unpaid": "政府未払", "export_claim_close": "輸出未収", "nfc_loan_arrears": "企業延滞",
}
policies = ("SQ", "F", "N3")


def fmt(value):
    return f"{value:,.2f}" if pd.notna(value) else "—"


def endpoint(case, year):
    return annual.loc[(case, year)] if (case, year) in annual.index else pd.Series(dtype=float)


def row(values):
    return "| " + " | ".join(map(str, values)) + " |"


def header(*values):
    return [row(values), row(["---"] * len(values))]


out = [
    "# 国債市場・国際決済・企業金融の持続的循環統合研究",
    "",
    "非労働成長−0.5%、複合リスク、対日支払50%、R100の研究計算。2026年度を基準とし、"
    "2055年度と2075年度を比較した。旧正式V1の2056年度以降には先行研究の参考延長を用いた。",
    "",
    "## 実計算と検証",
    "",
    "作業領域の自動整理後、固定版から起動環境を再構成し、前回の資金化率・債券満期の修正を復元した。"
    "Claude固定納品の台帳53点は、固定版取得後の実バイトSHA-256とサイズが一致した。",
    "",
    f"統合ケースの年度検証は{int(checks.case.str.startswith('JOIN').sum())}/6件、"
    f"単独比較の年度検証は{int(checks.case.str.startswith(('LIQ','FX')).sum())}/6件を本納品に収録した。",
    "",
    *header("ケース", "最終受理年度", "受理年度数", "最大受理残差", "最大年評価回数", "会計検査"),
]
for _, r in checks.iterrows():
    out.append(row([r["case"], r.last_year, r.accepted_years, f"{r.accepted_residual_max:.3g}",
                    r.evaluations_max_year, "一致" if r.accounting_pass else "要確認"]))
out.extend(["", f"30年と50年の共通期間は5表×3政策のうち"
            f"{int(period.exact_common_values.sum())}/{len(period)}表で共通部分の値が完全一致した。"
            f"列構成と読込型も含めた一致は{int(period.exact_nonempty_match.sum())}/{len(period)}表。"
            "差は Period_Check.csv に記録した。",
            "評価回数・会計残差は Checks.csv、実行時間・終了コードは Execution.log に記録。",
            "", "## 2055年度・2075年度の比較", "",
            "名目金額は兆円。実質値はモデルの基準年価格単位。「—」は比較上の欠測。",
            "", *header("年", "版", "政策", *metrics.values())])
for year in (2055, 2075):
    for policy in policies:
        for name in ("V1" if year == 2055 else "V1EXT", "SAFE", "CLAUDE", "JOIN30" if year == 2055 else "JOIN"):
            data = endpoint(f"{name}_{policy}", year)
            out.append(row([year, name, policy, *(fmt(data.get(k)) for k in metrics)]))

contrast = ("real_firm_formation", "government_unpaid", "export_claim_close", "nfc_loan_arrears")
out += ["", "## 2075年度の単独効果", "",
        "表は各ケースの水準から先行Claude複合改善版の水準を引いた差。未収録ケースは「—」。",
        "", *header("政策", "変更", *[metrics[k] for k in contrast])]
for policy in policies:
    base = endpoint(f"CLAUDE_{policy}", 2075)
    for name in ("LIQ", "FX", "JOIN"):
        diff = endpoint(f"{name}_{policy}", 2075) - base
        out.append(row([policy, name, *(fmt(diff.get(k)) for k in contrast)]))
fx_n3 = endpoint("FX_N3", 2075)
if not fx_n3.empty:
    liq_n3 = endpoint("LIQ_N3", 2075)
    joined_n3 = endpoint("JOIN_N3", 2075)
    out += ["", "2075年度のN3の実質企業投資は"
            f"資金化率のみ {fmt(liq_n3.get('real_firm_formation'))}、"
            f"外貨契約のみ {fmt(fx_n3.get('real_firm_formation'))}、"
            f"統合 {fmt(joined_n3.get('real_firm_formation'))}。輸出未収は同順に"
            f"{fmt(liq_n3.get('export_claim_close'))}、{fmt(fx_n3.get('export_claim_close'))}、"
            f"{fmt(joined_n3.get('export_claim_close'))}兆円。"]
out += ["", "## 国債・国際決済・信用の年次経路", "",
        *header("年", "政策", "HQLA適格額", "審査資金化額", "政府未払（内部移転控除）", "外貨債権",
                "満期超過外貨元本", "企業信用需要", "承認", "実行", "企業延滞")]
for year in (2045, 2055, 2065, 2075):
    for policy in policies:
        data = endpoint(f"JOIN_{policy}", year)
        out.append(row([year, policy, *(fmt(data.get(k)) for k in (
            "bank_bonds_eligible_face", "bank_bonds_liquid_at_screen", "government_unpaid_ex_internal",
            "fx_face", "fx_principal_overdue", "nfc_credit_demand", "nfc_credit_approval",
            "nfc_credit_execution", "nfc_loan_arrears"))]))

out += ["", "### 2040年度以降の実質GDP変化", "",
        *header("政策", "最大下落年度", "実質GDP前年差率（%）", "実質企業投資前年差",
                "生産能力前年差", "政府未払前年差", "企業延滞前年差")]
for policy in policies:
    key = f"JOIN_{policy}" if f"JOIN_{policy}" in annual.index else f"JOIN30_{policy}"
    if key not in annual.index:
        continue
    series = annual.loc[key].sort_index()
    growth = series.real_gdp.pct_change(fill_method=None).loc[2040:] * 100
    if growth.dropna().empty:
        continue
    year = int(growth.idxmin())
    delta = series.diff().loc[year]
    out.append(row([policy, year, fmt(growth.loc[year]), *(fmt(delta.get(k)) for k in (
        "real_firm_formation", "real_capacity", "government_unpaid", "nfc_loan_arrears"))]))

n3 = endpoint("JOIN30_N3", 2055)
old_n3 = endpoint("CLAUDE_N3", 2055)
out += ["", "### 国債市場", "",
        *header("2075年度", "銀行国債期首残高", "政府債務", "市場発行実行"),
        *(row([policy, *(fmt(endpoint(f"JOIN_{policy}", 2075).get(key)) for key in (
            "bank_gov_bonds_open", "government_debt", "government_market_issued"))]) for policy in policies),
        "",
        "担保差引後の国債額面と、審査に算入する資金化可能額を分けた。50%の資金化率は年次モデルの感度設定。"
        "現金は既存の決済経路で移動する。レポ市場での資金調達は未実装。"
        "バーゼルLCR30.14–17は、担保設定の有無に加え、売却・レポによる実際の資金化能力を要件とする。",
        "[BIS Basel Framework LCR30](https://www.bis.org/committees/bcbs/basel-framework/standard/lcr?allChapters=true)",
        "",
        "財務省によれば2025年度末の普通国債の平均残存期間は9年5か月、2025年9月末の海外投資家保有割合は12%。"
        "個別銀行の資産・負債の金利感応度には別途データが必要で、Claudeの3年・5年は感度設定として扱う。"
        "国内金融機関・家計の既存注文を使用した。非居住者の新規注文、市場清算利回り、銀行資産負債の金利リスク、"
        "満期償還不払い処理は未実装。NativeDebtRoll.py の通常借換は同一保有者が同額を買い直す設計。"
        "追加償還は政府預金の範囲で支払うが、予定と実績の差は AgentYear.py の照合で停止する。"
        "この研究の未払低下だけから、巨額保有の市場吸収可能性は確定できない。",
        "[財務省 債務管理リポート2026](https://www.mof.go.jp/jgbs/publication/debt_management_report/2026/saimu2026.pdf)",
        "",
        "先行Claudeの5年金利リスク感度では、2075年度の政府未払がSQ 2,614.83兆円、F 3,107.49兆円となり、"
        "両ケースの実質企業投資はゼロ。N3は満期償還検査で停止した。3年設定のFは未払20.12兆円で、"
        "N3の実質企業投資は32.62だった。3年設定は配当制限・銀行増資の実装段階が異なり、"
        "3年と5年の差全体を期間の効果とは解釈できない。",
        "[先行Claude固定感度表](https://github.com/spe-flatvat/SPE/blob/979a95e870f936aeb3afc7bda0715726617519d4/handoff/claude-v1-stock-flow-closure-research-20261230/data/Sensitivity_Annual.csv)",
        "",
        "政府未払の連結参考額は識別済みの政府から社会保障基金への移転未払を控除した。未特定債権者の内訳は未確定。",
        "", "### 国際決済", "",
        "外貨債権の新規契約に年1%・15年を設定し、既存の相手勘定付き支払順序に契約利息と元本を載せた。"
        "この条件は較正前の感度設定で、支払いはモデル既存の円換算決済帳簿を通る。"
        "外貨現金枠の補充、輸入支払い順序の再構築、満期資金の外貨再投資、為替・輸入物価連動、"
        "制度保有者の対外資産注文に残るGDP比2.3%由来の配分枠の置換は未実装。先行WorkのORDERSは、"
        "2.3%由来の注文代理額に家計の預金制約付き追加注文を加える。"
        "輸出請求の発生年を追跡した。契約期限は不明。",
        "", f"2055年度のN3では外貨債権の元本返済が{fmt(n3.get('fx_principal_paid'))}兆円実行され、"
        f"外貨現金の期末残高は{fmt(n3.get('row_fx_cash_close'))}兆円、当年の外貨換金は{fmt(n3.get('fx_converted'))}兆円だった。"
        f"過年度輸出の現金回収は{fmt(old_n3.get('export_old_cash_recovery'))}兆円から"
        f"{fmt(n3.get('export_old_cash_recovery'))}兆円へ、"
        f"円建て対外資産購入は{fmt(old_n3.get('foreign_assets_bought'))}兆円から"
        f"{fmt(n3.get('foreign_assets_bought'))}兆円へ変化した。"
        f"期末輸出未収は{fmt(old_n3.get('export_claim_close'))}兆円から"
        f"{fmt(n3.get('export_claim_close'))}兆円へ増えた。"
        "輸出請求の発生、現金回収、円建て債券購入、外貨換金の経路は NativeROWFunding.py の finish と照合した。",
        "", "### 企業・実体経済", "",
        "先行Claudeの配当制約・家計預金を原資とする銀行増資、先行Workの借換えと償却上限を使用した。"
        "企業増資・株式化・退出による設備毀損の追加実装は未達。"
        "投資と減耗から期末資本に至る経路、生産能力と希望需要を年次表に収録した。"
        "実質消費差には既存の供給制約下での需要配分が含まれる。",
        "", "N3の信用停止と再開は、同じ承認・実行基準で年度ごとに追跡した。"
        "信用需要が正で承認がほぼゼロの年度を停止として記録した。",
        "",
        *header("年度", "営業資金収支", "元本現金返済", "信用需要", "承認", "実行", "企業延滞", "実質企業投資"),
        *(row([year, *(fmt(endpoint("JOIN_N3", year).get(key)) for key in (
            "nfc_cash_operating", "nfc_principal_cash", "nfc_credit_demand", "nfc_credit_approval",
            "nfc_credit_execution", "nfc_loan_arrears", "real_firm_formation"))])
          for year in (2065, 2066, 2067, 2072, 2073, 2075)),
        "",
        "2066・2073・2075年度は既存の返済能力審査が否決し、営業資金収支も負。2067年度は営業収支が正に戻り、"
        "承認と実行が再開した。2075年度には借り手枠が残っていたが実行はゼロで、正の希望需要がある中で生産能力も低下した。"
        "この経路は NativeChoice.py が呼ぶ bank_credit.py の返済能力審査、Corporate_Funding_Plan.csv の投資資金、"
        "AgentYear.py の期末資本・翌年度生産能力と照合した。",
        "", "### 解釈の範囲", "",
        "資金化率と外貨債権の契約条件を変えたシナリオ内の比較。政策順位の確定と経済的妥当性の検証は未達。"
        "国債利回り1.047%での先行SQ停止とN3償還不払いは、今回の条件では原因修正を実証していない。",
        "", "## 原本", "",
        "生CSVは実行先に保持し、パス・サイズ・SHA-256を Raw_Index.csv に記録した。固定保全は後続工程。", ""]
(root / "Report.md").write_text("\n".join(out))
