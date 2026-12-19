# Interface｜法人利益形成ブリッジ（profit_bridge.step）

## 関数
`step(x, params, state) -> (out, new_state)` 純関数（I/Oなし、入力・状態を変更しない）。単位は名目兆円・年次。契約は `Data/Profit_Bridge_Contract.json`、試験ベクタは `Data/Profit_Bridge_Test_Vectors.json`（期待値は独立の手計算式で作成）。

## 差し替え点（既存モデル側）
1. 法人営業余剰 `os_net`（os_nfc+os_fin。2027年以降は純、CFC控除後）。
2. 受取・支払財産所得（外部取引のみ）と配当分 `div_existing`（支払財産所得×SNA配当比）。
3. 既存法人税 `tax_existing`（名目GDP×0.06198175。既存式は置換しない）。診断税は `tax_mode="diagnostic"` の別系列。
4. 配当宣言ルール `dist_mode`（existing / profit_linked）。
5. 現金CFC `cfc_cash`、投資 `capex`、非現金所得 `noncash_in/out`。

## 試行・確定・破棄
`Session(params)`: `trial(year,x)`で状態を変えず計算、`commit()`で確定、`discard()`で破棄。同一年の二重確定は RuntimeError。年次反復では各反復で `trial` を呼び、収束後に1回だけ `commit` する。

## 戻り条件（他モジュールへ）
- 財政へ: `tax_paid`（支払済み現金）と `tax_new_arrears/tax_arrears_close`。診断税との差は `compare()` の `to_fiscal_delta_tax_paid`（固定入力の差であり財政の再計算ではない）。
- 決済へ: `dividends_paid`（支払済み）と `dividends_payable_close`（宣言済み未払）。受取側への配賦は根拠のある保有構造が必要で、本ブリッジは未配賦（CLR保有者）として返す。
- 投資へ: `investable_funds`（符号付き。0へ丸めない）と `funding_gap = investable_funds - capex`。非現金所得は含まない。
- 破棄条件: KeyError/ValueError（必須入力欠落・負の非負項目）は確定せず呼び出し側へ返す。

## 禁止事項（実装で守られていること）
外国企業利益を国内全企業利益で代用しない（外国企業利益の入力を持たない）／非現金所得を現金化しない／内部留保を預金とみなさない／残差を利益に算入しない／既存法人税式を置換しない。
