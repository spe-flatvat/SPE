# 重点年の因果経路

列の対応は以下。金額は兆円。

| 経路 | 生台帳 |
|---|---|
| 家計の期首注文→円現金支払→債権回収 | ROW_Funding の hh_demand_prior、hh_bid、hh_issue、row_cash_receipt、nfc_cash_credit。NFC自身の取得分は純受取から除外 |
| 輸出新規未収と回収・残高 | External_Finance_Annual の opening_export_claim、export_new_unpaid、export_old_recovery、export_assigned_face、closing_export_claim |
| 配当制約・受取 | Research_Div_Rule の declaration_cap と Credit_Annual の dividends_declared、dividends_paid、dividends_payable_close |
| 与信・保全 | Credit_Annual の refi_nfc、arrears_nfc_close、rescheduled_not_due_nfc、cap_capital、cap_borrower_nfc、signed_operating_cash。借換え後も条件変更元本が残る |
| 消費と供給配分 | Kernel_ON_Annual の HH_disposable、capital_firm_real、capacity、X と Volume_Measure_Annual の market_volume_constant_price |

## N3の30年重点比較

V1→対外単独→統合の2055年輸出未収は933.61→814.20→782.64。円建て資産の当年取得は9.76→11.08→10.99。2055年の取得増加だけで輸出未収差を説明できない。過年度の取引・回収と投資・所得経路の変化が累積する。企業投資は0→18.11→41.28。統合の期末年次信用は需要160.20に対して69.53、企業枠69.53と銀行資本枠4907.97で、残る貸出縮小は企業側の枠にある。同期の資本枠は貸出可能量換算。

N3統合では2052年に借換元本157.58、2054年に95.12、2055年に19.05。2055年の延滞289.03と条件変更元本を足した392.86を別掲する。延滞差119.58の全額を信用損失低下と解釈しない。2051年に新規配当ゼロ、2052年に1.58を宣言したため、未払があった局面でも資力条件の回復により配当が再開した。2055年の新規宣言0.68、未払0.18。

2027–55年累計でN3の実質市場消費はV1 4871.12、対外単独4851.31、統合4842.93。同期の名目家計可処分所得累計は8802.34→8830.88→8834.31。消費縮小を名目所得合計の減少で説明できない。価格と供給配分の寄与を量として比較するための系列は含むが、独立分解は未実施。

## Fの30年統合

2055年は家計需要71.66から実際の家計取得37.43、NFC自身の取得8.85。成立46.28と企業現金純受取37.43の差は自己購入。輸出未収266.20、企業投資99.71、信用承認168.57。2054年に企業元本延滞7.59が発生し、2055年に同額を条件変更した後にも延滞43.25が残る。2055年に配当未払7.32が残るため、残高の全解消は実現していない。
