# Work接続仕様（gov_transfer.py）

## 接続点（実在の項目）
- 入力: Workの `UNID_2026_Transactions.csv`（stage=NATIVE_ACCRUAL／FCE_CASH／FCE_NONCASH、payer, payee, item, amount, cash, evidence, code_location）と `Common_Anchor_Event_Ledger.csv`。対象取引: GOV→UNID `gov_expenditure_unclassified_payee`（spe_agents/model.py:117, fce.py:_transform）、SS_OTH→UNID `ss_inkind_nonmarket_provision_unclassified`（fce.py:_split_ss）、UNID→GOV `other_revenue_unclassified_payer`（CashBridge.py）。
- 関数: `split_txn(txn, parts, existing_keys, removed_cash)`／`deposit_effects(items)`／`unpaid(items)`／`consolidate(items, gg)`／`inkind_split(total, share)`／`TransferLedger(enabled=False).trial().add_split(year, txn, parts, removed_cash)` → `.commit(year)`／`.discard()`。txn/part = {payer, payee, nature, accrued, cash, key}。

## 年内順序
1) 既存の発生・清算（FCE_CASH/FCE_UNPAID/FCE_NONCASH）を確定 → 2) 置換対象を trial に `add_split`（同定部分には証拠キー、残りはUNID）→ 3) 重複・二重計上（NFC→HH賃金、需要残余240、既存の社会扶助・海外移転の同定行）を検査 → 4) 内部移転は両側記録で `consolidate` → 5) `commit(year)`（年次一回）→ 6) 預金は `deposit_effects` で保有者間移動のみ（新規預金なし）。

## 置換対象と保存則
置換対象: 上記3取引のみ（既存の同定行は対象外）。保存: 発生合計・現金合計（現金除去は明示し payer と payee の双方を同額減らす）、預金効果の合計0、非現金性質（CFC・帰属）は現金0。未同定は None→UNID を維持。

## OFF回帰・限定ネイティブ実行案
`enabled=False`（既定）では commit は元の取引を保持し、証拠キーを消費しない（試験V17）。限定ネイティブ実行案（次回Work・未承認）: (i) S1 非税収の性質分類のみ（預金効果0）を先に適用して2027年以降の分類と整合、(ii) 非現金除去（S3c）は政府の資金調達再計算とセットでのみ、(iii) 給与分離（S3a）はNFC→HH賃金の同額分離と需要残余240の同額減額を条件に。いずれも本体変更・再計算は本成果の範囲外。CF4保留、政策条件・税率・投資価格・資金利用規則は不変。
