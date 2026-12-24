# Interface（共通主体間未払の診断）

## 挙動変更
なし（欠陥未確認のため）。ステージ・エンジン・環境変数の追加なし。実行系は先行納品 2d14a183 と同一（AgentYear.py SHA256 da8977f7…、NativeRebate.py 1f1ea770…）。

## 診断コード `Code/arrears.py RUNS OUT`
入力（各ケースの出力CSV）：Claim_Roll（債務者×保有者×種別×原年の期首・発生・回収・消滅・期末・延滞）、Cash_Annual、Kernel_ON_Annual、ROW_Capacity、repayments、Credit_Annual、External_Finance_Annual、Native_Government_Scopes、Government_Market。
出力（`Results/`）：
- `Debtor_Roll.csv`：債務者×区分の年次ロール（期首・発生・回収・消滅・期末・延滞）
- `Debtor_Holder_Matrix.csv`：債務者×保有者の期末残高（2030・2040・2055）
- `Liquidity_vs_Overdue.csv`：債務者別の預金・制約（ROWの使途限定／NFCの運転現金下限）・自由預金・延滞・回収
- `Causal_Chain_2030_2042.csv`：2030–2042年の資金不足・貸出停止・回収停滞の因果表
- `Balance_Definitions.csv`：残高定義（ROW未払＝Claim_Roll債務者ROW、家計債権＝保有者HH）
- `Constraint_Checks.csv`、`Checks.csv`
