# 年次曲線と数値根拠

図：`Curves_M24t.png`（主な5ケース、`Code/curves.py`）。

| 系列 | ファイル・列（Data/Annual_Comparison_M24t.csv） | 式 |
|---|---|---|
| 実質GDP / 名目GDP | real_gdp / nominal_gdp | 数量指数（固定価格） / 当年価格 |
| 家計消費・可処分所得 | household_consumption / household_disposable_income | モデルの年次値 |
| 保険料 | premium_household + premium_employer | 台帳の発生額 |
| 公費 | public_funding | 台帳の政府→基金（発生） |
| 給付 | benefit_total（年金現金は pension_cash） | 基金の支出（発生） |
| 当年未払・残高 | social_funds_new_unpaid / social_funds_payables_close | 残高＝前期＋当年未払−返済 |
| 政府側 | gov_general_payables_close / central_local_debt_close | 政府現金勘定・債務 |
| 年金資産 | pension_domestic_bond_pool_close / social_funds_deposits_close | 識別済み国内債券の残り / 基金預金 |

- 全ケース・制度別：`Data/Scheme_Annual_Tracking_M24t.csv`。政府と基金の対比：`Data/Gov_Versus_Funds_Balance_M24t.csv`。
- 寄与分解：`Data/Contribution_Decomposition_M24t.csv`（当該−比較。加法ではありません）。
- 未払の要因分解：`Data/Unpaid_Decomposition_M24t.csv`。
- 年ごとの改定係数・受給率・軽減額：`Data/Policy_Rules_Annual_M24t.csv`。
- 出典・式・単位・仮定：`Data/Evidence_M24t.csv`。
- 年金積立資産と運用収入はM24qの機構を再利用し、新しい積立は加えていません。
