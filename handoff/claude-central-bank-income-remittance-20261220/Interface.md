# Interface｜Work向け接続点

## A. 状態（BOJ部門、期首確定値の複製で試行）
BOND（394.859）、RESERVES（負債394.859、付利対象の確認済み残高）、CUSTODY（Work既存の保管請求＝受取クーポン）、COUPON_RECV（未収クーポン）、INT_PAYABLE（未払付利）、EQ（自己資金＝−繰越損失）、LEGAL_RES、REMIT_PAYABLE（納付債務）。期首の通貨・政府預金・引当金・自己資本は未識別でゼロ。
## B. 入力
Work既存の日銀向けクーポン発生・実払（`Sector_Coupons.csv`）、観測パラメータ（`Observed_BOJ_Rates_Ratios.csv`：付利率0.5475％、税率2.36％、法定準備金5％）、納付時差（既定1年）、他収益・他費用（既定0＝未識別）。
## C. 年次順序（`central_bank.py`）
1. 発生クーポン→未収（`coupon_accrual_entries`）、実払→保管請求（`coupon_cash_entries`、Work既存の経路）。2. 付利発生（`reserve_interest_accrual`、確認済み残高のみ）と`interest_accrual_entries`（日銀費用・銀行未収利息）。3. 付利決済は既定で未決済。選択可：保管請求との相殺（`settle_interest_setoff`）。準備振込は`allow_new_reserves=True`の人工試験のみ。4. `income_statement`（繰越損失→税→剰余金）。5. `appropriation`（法定準備金→納付）。6. 税の支払（`pay_tax_entries`）と納付の宣言（`declare_remittance_entries`、政府は未収）。7. `remittance_step`（時差・現金制約、未納は保持）→`pay_remittance_entries`（政府預金へ）。8. 評価損益は`valuation_entries`（非現金、剰余金外）。
## D. 既存取引の置換箇所
- 日銀向け利払い（現状：保管請求に積むだけ）→ 1の受取と6〜7の税・納付で政府へ還流する経路に置換。政府歳入に日銀納付の行は現状なし（`Fiscal_Scope`/`Cash_Annual`に該当列なし）。追加する場合は、同一項目をWorkの利払い・歳入に重複登録しないよう`FlowRegister`で拒否する。
- 付利：Workは0。付利を入れる場合は銀行側の未収利息と銀行所得を同額計上し、決済は上記3の選択に従う。準備供給が増える決済は主診断にしない。
## E. 比較ケース
J0（現行）／J1（識別済み入力のみ）／J2（付利発生、決済ゼロ）／J2b（相殺決済）／J2c（準備振込、条件付き）／J3（付利率・時差・費用の限定感度）。C1/C2 P2の固定年次入力。
## F. 未識別事項
日銀の他収益・費用の内訳、引当金・準備金、銀行券・政府預金の期首、階層別付利、実決済日、日銀国債保有の会計基準差、365.26兆円の対向負債。
## G. 禁止（実装済み拒否）
日銀自動引受、準備預金の無条件補充（許可フラグなしの準備振込）、赤字時の架空納付・自動財政補填、同一項目の二重計上、制度間流用、未識別準備への付利。
