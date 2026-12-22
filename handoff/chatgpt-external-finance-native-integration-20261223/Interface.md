# 観測・会計接続

SPE_EXTERNAL_FINANCE_OBSERVE=1 は既存ROW現金観測が有効な年次経路で使う。追加台帳は試行採択後に書き出す。期首預金と既存債権、信用要求・審査、既存決済、確定時の保有者を関連づける。期待・資金計画と新たな契約は未接続。

企業営業現金は既存 D_nfc_operating_cash_raw。企業返済資金R2は期末評価預金に元本返済を加え、当年の粗貸出実行を差し引いて下限ゼロとした指標。審査時の準備は既存信用コードの準備代理、預金は銀行側のモデル預金負債。買い手の未使用預金と同一視しない。

Export_Claim_Journal.csv の net_transaction は新規未収−旧債現金回収＋保有者変更。ROW負債側の集計では保有者変更を相殺する。fx_valuation と other_change は未同定の空欄。JPY_MODEL はモデル表示単位で、契約通貨は未特定。対象は識別済み輸出債権。

Scenario_Annual.csv、Scenario_Summary.csv、Ledger_Replay.csv、Contract_Stage_Order.csv はClaudeの固定観測に人工条件を適用した再現結果。Annual.csv はネイティブ観測の6系列。
