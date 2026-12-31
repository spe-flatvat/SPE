# 統合手順（研究差分）

基底：`61a3f00f8ee95399297d28e61a6447db31baab57` の `handoff/claude-v1-investment-capacity-response-20261231/`（同じ研究ステージ。MANIFESTは訂正版 `MANIFEST_2.csv`）。

## 変更箇所

| ファイル | 変更 | スイッチ | 既定 |
|---|---|---|---|
| `AgentYear.py`（`struct_orders`） | 目標の資本／産出比を、相対価格の比のσ乗にする | `SPE_INVEST_SUBSTITUTION`（0超1.5以下） | 未設定＝変更なし |
| `CapitalPrice.py` | 相対価格の伸びを1994〜2024暦年の値にする選択肢 | `SPE_CAPITAL_RELATIVE=LONG` | `SNA`＝変更なし |

差分は `code/*.diff`、変更後の全文は `code/` にあります。

## 依存

- `SPE_INVEST_SUBSTITUTION` は `SPE_STRUCT_CAPITAL=USER_COST` の目標資本だけに効きます。生産能力の式（コブ・ダグラス）は変えていません。
- `SPE_CAPITAL_RELATIVE=LONG` は `SPE_CAPITAL_PRICE=COMMON_RELATIVE` のときだけ効きます。
- 候補の条件は `SPE_INVEST_SUBSTITUTION=0.199` と `SPE_INVEST_RETURN=ONCE` の併用です。

## 競合の可能性

- Plus統合研究（`00f6ea50`）は同じ投資需要の経路を含みます。今回は突き合わせて実行していません。2055年度の値を参照しただけです。

## 推奨

- `SPE_INVEST_SUBSTITUTION`：SQ・Fの研究候補。生産関数との整合を確認するまで統合版の既定にしないでください。
- N3：併用しないでください（延滞・償却の副作用）。
- `SPE_CAPITAL_RELATIVE=LONG`：感度専用。
