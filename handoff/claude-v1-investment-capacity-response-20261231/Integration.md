# 統合手順（研究差分）

基底：`a3338be820bc0351e76911c44515684b8db2b2eb` の `handoff/claude-v1-initial-accounts-utilization-20261231/`（同じ研究ステージ）。

## 変更箇所

| ファイル | 変更 | スイッチ | 既定 |
|---|---|---|---|
| `InvestmentResponse.py` | 収益係数の適用を1回にする。診断用の無効化 | `SPE_INVEST_RETURN=ONCE` / `UNGATED` | 未設定＝変更なし |
| `NativeCredit.py` | 審査用の営業資金を前年確定値にする | `SPE_SCREEN_CASH=PRIOR` | 未設定＝変更なし |
| `NativeChoice.py` | 上の値を審査に渡し、`screen_cash_prior` 列を記録 | 同上 | 同上 |

差分は `code/*.diff`、変更後の全文は `code/` にあります。

## 依存

- `SPE_INVEST_RETURN` は `SPE_DEMAND_INVESTMENT_WEIGHT`>0 のときだけ働きます。
- `SPE_SCREEN_CASH=PRIOR` は `SPE_BANK_STRUCT`（L1/L3）の審査と `SPE_CORPORATE_FUNDING_PLAN` の記録（`CFP_expected_operating_cash_lagged`）が必要です。2028年度以降にこの値がなければ停止します。
- 非労働成長0%は `SPE_AC_GROWTH=0`。比較用の研究条件で、正式の既定値ではありません。

## 競合の可能性

- Plus統合研究（`00f6ea50`、`handoff/chatgpt-v1-integrated-research-plus-20261231/`）は、同じ投資需要・信用の経路を含みます。今回は突き合わせて実行していません。統合時は3ファイルの差分を手で確認してください。
- 一時被害を投資目標から除く修正（`SPE_TARGET_CAPACITY=EX_DISRUPTION`、前回）は基底に含まれ、重複して適用しません。

## 推奨

- `ONCE`：統合候補。元の式の意図の確認が前提。
- `PRIOR`：研究候補のまま。延滞の副作用があるため、統合版の既定にしないでください。
- `UNGATED`：診断専用。
