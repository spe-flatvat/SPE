# Work接続仕様（gov_funds.py）

## 接続点（実コード）
- 入力: Work `Fiscal_Scopes.csv` の scope行（pb, net_interest, balance, net_financing, net_issuance, net_redemption, unallocated_cash, surplus_unallocated, uncovered_need, assets_open/close, asset_acquisition/drawdown, surplus_memo_open/close, cash_receipts/disbursements〔SS行のみ〕）と `Fiscal_Cash_GOV.csv`（gov_cash_current_in/out, gov_cash_financing_net, gov_old_cash_net, gov_deposit_open/close）。
- 関数: `funding_position(balance, net_financing)`／`scope_year(open_cash, receipts, payments, acquisition, drawdown, financing_net, old_cash_net)`／`deposit_posting(scope, delta, counter, already_in_clearing)`／`eliminate_internal(transfers)`／`reclassify_total(total, shares)`／`reject_new_asset(basis)`／`unmatched(memo, account_change)`／`GovFunds(opening, enabled=False).trial().post(year, scope, key, cash_change, memo_surplus)` → `.commit(year)`／`.discard()`。
- 状態: GovFunds.stock[scope], memo[scope], years（commit済み年）。

## 年内順序
1) 既存の財政台帳でスコープ別balance・純財務を確定 → 2) `funding_position` で余剰/未充足に分離 → 3) `scope_year` で現金（不足は未払）→ 4) 内部移転があれば `eliminate_internal`（連結0） → 5) 預金増減は `deposit_posting`（金融部門側負債と複式、既存清算台帳計上済みは拒否）→ 6) trialにpostし年末に1回だけ commit。

## 保存則
スコープ別: 期末=期首+流入−支払+財務純額+取崩（資産取得は支払側）。連結: 内部移転の合計0。預金: 資産増=金融部門負債増。再分類: 総額保存（合計差1e-9以内）。未同定入力はNone→None、0にしない。残差の穴埋め取引は作らない。

## OFF回帰
`enabled=False`（既定）ではcommitは何も記録せず、期首ストックが不変（テストV21）。既存Work出力は変更しない。

## 限定ネイティブ比較の条件（未承認・未実施）
GOV口座境界（中央+地方一体か）の確定、2024CY末のスコープ別預金（SNA ss3 DR16〜DT16）を期首観測に採用する承認、金融部門側対応負債の同定、地方余剰使途の承認。未充足の間は台帳をメモ専用で維持。CF4は保留、投資価格仮定・税率・政策条件は不変。
