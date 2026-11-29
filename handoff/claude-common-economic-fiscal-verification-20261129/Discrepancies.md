# 不一致・補正必要箇所（DRAFT 2026-11-29）

対象: `235d6e78e4c57d5335a26d8abe0da9429b3462a8`。検算コード: `Independent_Check.py`（732項目、FAIL 0）。

## 結論
数値不一致（FAIL）は 0 件。以下は「補正が望ましい表示・定義上の事項」であり、PB・GDP・債務等の数値には影響しない。補正実装は今回の対象外。

| ID | 重大度 | 内容 | 影響 | 推奨 |
|---|---|---|---|---|
| D1 | 低 | F/N3 の SOCIAL_SECURITY（および GG）`other_revenue` は SQ の未分類額（0.0070〜0.0131兆円、PBに中立）を内包する。F/N3 では収入が完全に項目化される（未分類額0）一方、SQ は未分類額を残す。このため `other_revenue_delta_vs_SQ` は政策効果のみではない | 項目別差分の解釈。PB・総収入は不変 | 項目別差分に「SQ未分類額の再分類」を注記、または SQ 側も other_revenue に統合 |
| D2 | 低 | `Sensitivity_Robustness.csv` の `conditional_assets` 36行は comparable_years=0（F/N3 感度の資産がN/A）なのに `terminal_main_gap=0.0`（N/A でない） | 表示のみ。0.0 を「差なし」と誤読する恐れ | comparable_years=0 のとき N/A を出力 |
| D3 | 情報 | `Policy_Flow_Mapping.csv`（N3）に branch=N3（4,320行）と branch=R100_I（2,940行）が同一 condition/year で同居 | branch 未フィルタで集計すると二重計上（例: 2055 C VAT 67.554 → 137.2）。本検算は branch で分離して一致を確認 | 利用側ドキュメントに必須フィルタ列を明記 |
| D4 | 情報 | `Improvement_Diagnostics.csv` の `pb_improvement_to_SQ` / `pb_improvement_to_zero` は 0 で下側クリップ（改善不要なら0） | 黒字年は差分の大きさが現れない | 定義をレポートに明記（本検算では max(0,·) として一致） |
| D5 | 情報 | 累積差（Sensitivity_Robustness）は流量系（実質GDP・PB・収支・純利払）のみ。債務・資産・財源残余は N/A | 設計どおり | 変更不要 |
| D6 | 情報 | 利払・年金・医療・介護の年齢構造依存項目と条件A（A経路）の SQ 税収は、固定出力に年齢別人口等の入力が無く独立再構築不可。会計恒等式・結合・11/23 検算の再利用で確認 | 検算範囲の限定 | 年齢別入力を固定成果に同梱すれば再構築可能 |

## 検算者側の訂正（Work 不備ではない）
検算作成中、回復年・順位・資産/債務連結・支出分類・F mapping 列名・丸め許容に関し検算側仮説の誤りが出たが、すべて定義の確認で解消した。Work 成果の不備ではない。
