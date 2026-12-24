# 接続点と切替（既定OFF）

| 環境変数 | 値 | 接続先 | 効果 |
|---|---|---|---|
| `SPE_EXPECT_FORM` | 未設定／LAST（既存）、MEAN3 | AgentYear `opening_application` 呼び出し → StagedNFC.opening_application(rule) | 期首の期待営業現金を、前年実績／直近3年の受理済み実績平均にする。期首時点で確定済みの過去年のみ。非有限値は除外 |
| `SPE_BANK_ALLOC` | 未設定／SCORE（既存）、PRORATA | NativeBank.portfolio（銀行L3配分） | 審査通過後の同一の流動性・資本上限を要求額比例で按分。上限・要求は超えない。逐次充当の産業内整合チェック（ENABLED）は按分時のみ外す |
前提: `SPE_COMMON_FINANCIAL_MARKET=ON`、家計資産選択ON、候補A・S1・ROW識別会計（M22 Representative と同じ）。`SPE_WORKINGCAP=BOTH` が候補Eの前提。
変更しないもの: 許容誤差 1e-8／1e-12、反復上限1800、貸出・国債の要求額と審査（スコア・除外・借り手上限）、政府発行枠、既発国債の移転、日銀自動引受0、BOP補填0。
追加列・追加出力: なし（OFFのバイト一致を守るため）。期待値は `Corporate_Funding_Plan.csv` の operating_cash 履歴から再計算できる。
限定ON事前判定案: OFF回帰が全CSVでバイト一致、30年完走、Checks の C05–C07・C12 がPASS、再実行がバイト一致。これは採用基準ではない。
