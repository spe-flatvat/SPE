# Interface — M23 補完候補（既定OFF）

全スイッチ既定OFF。OFF出力は前納品・CR0と85/85バイト一致。変更：`tax_policy.py`、`AgentYear.py`（evaluate内の4行）のみ。

| 環境変数 | 値 | 内容 |
|---|---|---|
| SPE_M23_FOOD_VAT | LAW／LAW_YEAR | 先行M23（54ac96cf）の食料品時限措置。本候補の前提 |
| SPE_M23_LTG | ON（要 SPE_M23_FOOD_VAT） | 地方消費税減収補塡特例交付金。交付金＝0.22×（食料品家計基礎の8%課税額−法定率での課税額）。国（CENTRAL）の `transfer_out` と地方（LOCAL）の `transfer_in` に同額を計上（対称・連結消去）。F自身の低い税率による追加減収は補塡しない |
| SPE_M23_LTG_COST | 0〜1未満（既定0） | 徴収取扱費仮算定額の控除割合。**値は未確認の未特定パラメータ**（既定0は値ではなく「未控除」）。0以上1未満以外は例外 |

不正値・LAW無しのLTGは例外。期間外（2027-04〜2029-03以外）は0。
**支援金（就業者負担軽減支援金）は実行系に接続しない（限定STOP）**。`Code/support_ledger.py` が台帳（国→市町村、都道府県→市町村、市町村→家計）を作る会計オーバーレイ（Results/Support_Ledger_Annual.csv）。重複キー（年・制度・受取区分・支払・受取）の二重記録は例外。制度は LAW_SUPPORT と F_REBATE を別記録とし、相殺しない。
