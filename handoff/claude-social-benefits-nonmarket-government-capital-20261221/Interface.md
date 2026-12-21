# Work接続仕様（gov_social.py）

## 置換点（実在）
- 最新Work `Code/NativeAnchorTransfer.py` が2026年に確定した S3a の直後。残る行は `GOV→UNID gov_expenditure_unclassified_payee`（診断値 53.369332、現金＝発生）、`SS_OTH→UNID ss_inkind_nonmarket_provision_unclassified`（発生17.830356／現金14.918025／未払2.912331）。非税収は S1 で性質分類済み（支払元UNID維持）。
- 入力列: `Anchor_Fiscal_Rules.csv` の public_imputed_held、foreign_or_unmapped_supplies_held、public_domestic_supplies（輸入係数＝unmapped/(unmapped+domestic)=0.192829）、anchor_demand_residual（188.596963）。資本形成の金額は2026年の固定予算に資本項目がないため、通常年台帳 `Government_Upstream.gross_capital`（2027: 25.288188）×給与比（0.990893）の推計（根拠: `Evidence_Regular_Rule_Tie.csv`、範囲25.058–25.137）。2026年の資本予算が入手できればその値を優先する。
- 関数: `producer_aggregate_split`／`capex_split`（輸入係数で NFC と ROW に分割。係数 None なら None＝UNID維持）、`remove_noncash`（帰属・CFCは現金0、除去は両側）、`split_txn(txn, parts, existing_keys, removed_cash)`、`deposit_effects`、`demand_remainder_after`、`carry_forward`、`gov_cash_effect`、`gap_decomposition`、`FormationLedger(enabled=False).trial(year).add_split(...)→commit()/discard()`。part = {party, nature, accrued, cash, key}。

## 年内順序
1) Workの発生・清算（FCE_CASH/FCE_UNPAID/FCE_NONCASH）→ 2) S3a確定 → 3) trial: C1（帰属0.233758→非現金。現金0.233758を政府・UNID双方から除く）→ C2（輸入分4.745569→ROW）→ C3（総資本の国内分→NFC、輸入分→ROW）→ （C4は重複判定が決まるまで追加しない）→ 4) 需要残余から国内分のみを同額減額（`demand_remainder_after`、輸入分は国内需要でない）→ 5) 政府現金増（C1）を財政資金調達の再導出へ渡す（上書き・補正しない）→ 6) commit(year)（年次一回、証拠キー重複拒否）→ 7) 期末預金は保有者間移動のみ（FIN預金負債＝保有者合計、新規預金なし）→ 8) 2027年期首BSへ一回受領、未払は相手別に繰越。

## 出力列（Results）
`Candidates_2026.csv`（id, party, accrued, cash, nature, cash_removed_two_sided）、`Scenario_Deposit_Effects_2026.csv`（保有者別預金効果、効果合計0、需要残余）、`Cash_Financing_BS_Link.csv`。

## OFF回帰
`enabled=False`（既定）では commit は何も返さず committed は空。Work 固定出力（Annual等）とバイト一致を維持する（試験 T09）。

## 限定ネイティブ比較条件（次回Work）
2026名目600／実質580のアンカー、税・政策・投資財価格の維持。需要（残余≥0）・所得（家計現金所得に現物給付を入れない）・資本（総資本は購入、CFC非現金除去と混同しない）・財政（C1後の資金調達再導出、未充足需要の上限規則は変更しない）・BS（保有者合計と期首BS）の整合。比較は SQ・F・N3・N3置換100%、C−0.5%平時、2026–2055。ROW預金は輸入支払で増えるが、BOP残差の自動補填は禁止（ROWの閉鎖を別途確認）。

## 採用しない・未実施
C3（資本の推計）、C4（社保非市場給付のNFC・ROW支払、重複未解決）、重複除去感度は採用していない。S2/S3b/S3c（先行）は撤回または置換。43系列再計算・ネイティブ30年統合・HTML更新は次回Work。
