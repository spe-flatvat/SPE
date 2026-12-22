# Interface（Work接続仕様）
## 置換点（既定OFF。環境変数例 SPE_OPCASH=OFF）
1. 営業現金: `operating_cash = IF + firm_cash_gap`（同一年試行値）は計画用に使わない。計画は `expected_operating_cash(...)`（期首の請求残高・履歴率・計画値）、実行は同年の確定現金（`staged_funding` の realised）。
2. 資金連鎖: `CorporateFunding.plan` ＝ `staged_funding(expected=…, realised=…, opening, restricted, floor, commitments, maintenance, expansion, legacy_room, approval)`。executed 側は `workingcap.fund_chain` と同一（OFFで従来と差0。台帳1092行で確認）。
3. 決済: 実現現金の範囲で支払い、不足は未払として繰越（`settle_year`、PRO_RATAがネイティブ方式。ORDERは診断のみ）。
## 時点別入出力
期首: opening, restricted, floor（前年名目GDP）、期首請求残高（売掛・買掛）、履歴率。期待値は期首のみで形成。年中: 試行値（反復）は確定時に破棄、確定営業現金のみ支出。期末: 期待誤差＝確定−期待、請求残高ロール `roll_claims`（収集は残高を超えない）、未払繰越。
## 台帳対応
追加列案: expected_operating_cash、realised_operating_cash、revision、overcommit、accrual_income(IF)、cash_gap、gap_export_unpaid、gap_old_collection、gap_unidentified、ar_open、ar_close。既存列（operating_floor、contract_commitments、credit_request、credit_approval、investment_budget）は同名。
## 次Workで必要なネイティブ出力
cash_trial result["ledger"] のNFC行（payer、payee、item、accrued、paid）と result["repayments"]、IFの構成（減価償却・税・利息）。これで gap_unidentified を取引別に分解し、橋渡しを閉じる。
## OFF回帰
OFFでは本モジュールは呼ばれない。staged executed ＝ 従来の台帳値（差0）。
## 限定ON事前判定基準（案）
(a) 未来情報遮断（摂動で期待不変）、(b) 実現現金のみ支出・負値なし・信用は申請以下（承認は外部入力）、(c) 保存則（現金・請求残高）、(d) 係数は人工感度として明示し、採用基準にGDP・税・利益増、延滞減、信用拡大、正の戻し資金を用いない、(e) 銀行承認・供給制約・契約優先順位は変更しない。
## 次Workの4政策30年実行条件
SQ／F／N3共通個人税／N3置換100%を2026–55で、ROWなしと現金15を主、現物交換2044、現金5/30、2041三枝を必要に応じ。比較: 現行／期待のみ／橋渡し出力のみ／両方。出力: 年別の営業現金（確定・期待・誤差）、ギャップ構成、自己資金、契約不足、信用申請、投資予算、未同定残余。固定承認額の診断は内生効果と呼ばない。
## 未同定
Unidentified.csv 参照。
