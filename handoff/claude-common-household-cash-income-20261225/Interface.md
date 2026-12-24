# Interface（共通家計所得・現金・債権の診断）

## 挙動変更
なし（欠陥未確認のため）。追加は検証専用フラグのみ：`SPE_F_REBATE_TEST_ANY_POLICY=ON`（基準 `TEST_POOL` のときだけ有効、他の基準では例外）。F還元（d26200dc）で導入した「規定プール→還元（GOV→HH、エンジンの`extra_transfers`経由）」を SQ・N3 でも動かし、共通経路を検証する。既定は不変（フラグ未設定なら従来と85/85一致）。
差分：`Code/native_overlay/Overlay.patch`（`AgentYear.py` のエンジン原本パッチ条件、`NativeRebate.py` の有効条件）。適用前後のSHA256検査付き。

## 診断コード
`Code/diag.py RUNS OUT`：各ケースの Kernel_ON_Annual、HH_Asset_Annual、unpaid_lines、repayments、Credit_Annual、Cash_Annual、Native_Government_Scopes、Government_Market から、年次の家計所得・現金・未払・回収・債権・信用・預金の表（`Results/Income_Cash_Claims.csv`）、恒等式（`Identities.csv`）、検証移転の差（`Verification_Transfer_Differences.csv`）、検査（`Checks.csv`）を生成。
