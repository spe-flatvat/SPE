# Interface（Work接続の最小仕様）
- `ext_claims`：`new_claim(origin_year,item,holder,face,due_year=None)`、`due_status`、`transfer`、`recover(claim, funds)`、`recover_portfolio(claims, funds)`、`set_provision`、`write_off`、`revalue`、`accrue_interest(claim, rate, basis)`、`summary`。
- `fin_liq`：`capacity`、`shared_allocate`、`create_deposits(kind, amount)`、`receive_recovery`、`sell_securities`、`fund`、`provision_expense`、`pay_dividend`、`year_roll`、`hh_position`、`Session`(trial/commit/discard)。
- 接続点（Work側、未改変）：credit_engine の cap_liquidity 計算を `capacity` に、External の bank_acquired を `shared_allocate`＋`create_deposits(EXTERNAL_PURCHASE)` に、回収を `recover`＋`receive_recovery` に、家計余力を `hh_position` に差し替える。フラグOFFで既存結果を完全保存（試験で確認）。
- 保証：二重commit拒否、共有容量の二重使用なし、相手勘定なき準備取崩し・中銀補填・無制限売却は拒否。
