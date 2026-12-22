# Work接続仕様（Interface.md）

## 1. 置換点（現行固定コードに対する接続候補。本納品では本体未変更）
| 箇所 | 現状 | 診断用接続 |
|---|---|---|
| AgentYear.patch `avail_n = max(0, avail_n - credit_repay_nfc)` | 元本が投資より先に営業現金から控除 | `waterfall.waterfall(op_cash,due,funds,wanted,credit_cap,mode)` を `mode="EXISTING"`（既定・現行と一致）で呼び、`MAINTENANCE_FIRST` は診断のみ |
| fin_credit.py 与信スクリーン | min(需要, 借手上限, 資本上限, 流動性上限) を按分 | `waterfall.credit_screen(demand,cap_liq,cap_cap,cap_borrower)`（現行と同一規則・参照用） |
## 2. 入出力（純関数、None/未同定は例外で拒否せず呼出側で保持）
入力: op_cash, due, funds, wanted, credit_cap（名目）。出力: paid, deferred, internal, request, approved, investment, shortfall。負値はValueError。
## 3. OFF回帰
既定は現行規則と同一。`Firm_Funds_Chain.csv` の waterfall_residual（EXISTING）最大2.8e-9で現行予算と一致。既存95系列は再計算していない。本体は無変更のためバイト一致が自明（コード未接続）。
## 4. 限定ON比較
未実施（ネイティブ再実行不可）。実施する場合は、(a) EXISTINGで現行再現、(b) MAINTENANCE_FIRSTを診断列として別出力、(c) 銀行・NFC預金のON-1整合拡張は別承認事項。
## 5. 追加出力の要請（CAP系列）
inc_nfc, arrears_nfc（期首・期末）, scheduled_nfc, 期首NFC預金（返済資金）, 銀行準備・預金・自由流動性（スクリーン時点）, 預金取崩し, credit_request_nfc, 反復回数・収束残差、試行/確定/破棄の別。
## 6. 未同定
元本91.538の内訳、NFC期首預金、銀行準備残高、延滞残高（CAP系列）、反復履歴。いずれもNone/UNIDのまま、ゼロ扱いしない。
