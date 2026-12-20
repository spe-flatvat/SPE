# Interface｜公的社会保障基金（制度別）
## 1. 状態（State，兆円）
制度s∈{PEN,MED,LTC,OTH}別：dep[s]（制度預金）、unpaid[s]（繰越未払＝残高）、reserve[s]（確認済み積立金：PEN=260.0757のみ特定、法的利用可否は未確認＝既定0）、unidentified_reserve=121.330（制度未特定・利用不可）。管理者（GPIF型）はタグで、所有は制度側に一つだけ。
## 2. 入力
年次：家計保険料、企業・政府事業主負担、政府移転、受取運用収入、現金給付発生、現物給付購入（NFC/ROW/UNID）、その他支払。条件：流動性下限、reserve_usable（既定0）、buyer_budget（既定0）。
## 3. 年次の順序
①受取（保険料・事業主負担・政府移転・運用収入）→制度預金に入金 ②期首未払＋当年発生（現金給付・現物購入・管理費）を支払対象 ③制度内預金＋受取で支払（期首未払優先）④不足は reserve_usable と buyer_budget の小さい方まで取崩（既定0）⑤残りは未払として繰越（不足を消さない）⑥余剰は制度預金に残す（他制度へ流用しない）⑦評価損益は非現金。
## 4. 既存取引の置換点
- ledger item：employer_contribution, household_contribution, gov_to_ss_transfer, ss_cash_benefits, ss_inkind_market_purchases(_import_content), ss_inkind_nonmarket_provision_*, gg_interest_received/paid → ss_funds.scheme_year の入出力に1対1で接続。
- Balance_Sheets SS：DEP（制度別へ分割）、OTHER 381.406 → reserve(260.0757)＋未特定121.330に分離。
- Cash_Annual：dep_SS_*, unpaid_SS_*（年次新規フロー。残高は累計）, cash_in/out_SS_*。
## 5. 比較ケース
C1/C2×J2（採用）、J2b（制度上未確認の相殺、不採用、比較のみ）。
## 6. 未特定
非年金積立金121.330の制度別内訳と法的利用条件、GPIF型管理者の構成、買い手・決済経路、制度別管理費、SS_OTH→UNID現物提供の帰属、FY/CY換算。
## 7. 禁止・拒否
制度間流用、現物給付の家計現金化、二重計上、自動借入、日銀自動引受、新規準備供給、架空資金、制度資産の自由資金化、評価益の現金化、重複確定。
