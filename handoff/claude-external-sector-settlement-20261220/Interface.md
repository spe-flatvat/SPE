# Interface｜海外部門（ROW）
## 1. 状態（兆円）
ROW預金（JPY）dep_ROW、国内の対ROW未収 stock（ROW payables）とROW未収、項目別未払（貿易/第一次/第二次）、NIIP（期首・取引・評価・その他・期末・差異）、通貨別残高簿 (主体,通貨)、非現金所得の対向資産負債（DIRECT）。通貨未識別の請求は“UNIDENTIFIED”で保持。
## 2. 入力
年次：ROW払い側の発生（exports, property_income_from_abroad, other_current_transfers_from_abroad）、ROW受け側の発生（*_import_content, property_income_to_abroad, other_current_transfers_to_abroad, gov_current_transfer_abroad_identified）、同期の国内側実払受取、期首ROW預金、確認済み相手先/契約/経路フラグ。
## 3. 年次順序
①発生を項目別に分類 ②ROW支払能力＝期首預金＋その年のROW実払受取−下限 ③旧未払優先、当年は比例（または診断で優先順位）で支払、不足は未払繰越 ④同一相手先・通貨・契約が確認できる場合のみ相殺 ⑤非現金所得（再投資収益）は現金に加えず、対向資産負債を一度だけ記帳 ⑥NIIP＝期首＋取引＋評価＋その他、差異・誤差脱漏は保持 ⑦外貨交換・資産売却は確認済み相手先・資金・契約・経路が揃う場合のみ（既定は拒否）。
## 4. 既存取引の置換点
- ledger item: exports, *_import_content, property_income_*, other_current_transfers_*, gov_current_transfer_abroad_identified → ext_sector.classify / arap / settle_by_priority。
- Balance_Sheets ROW DEP, External_Recognized_Bridge（ROW payables/receivables）, NIIP_Observed_Opening_Plus_Model_Changes → iip_reconcile / bop_identity。
- trade_offset（symmetric_setoff）→ authorized_setoff（同一相手先・通貨・契約が条件）。
- accounting_journal ROW（noncash_removed）→ reinvested_earnings_entries（非現金・一度だけ）。
## 5. 比較ケース
C1/C2（S1=S2）、E0再導出、E1整合化、E2確認済み資金のみ（追加回収0）、E3感度（優先順位・期首預金・FX人工試験）。
## 6. 未特定
請求通貨・相手国・満期、評価/その他変動、直接投資の国内保有主体、相殺の法的根拠、移転の決済経路、2026年の貿易行。
## 7. 禁止・拒否
無条件相殺、円換算値の外貨残高化、自動BOP補完、残差資金・架空資金、日銀引受、準備資産売却による決済、再投資収益の家計現金化・二重計上、権限のない決済、重複確定。
