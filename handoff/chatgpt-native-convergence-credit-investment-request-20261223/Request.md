# SPE｜共通年次求解・企業資金配分のネイティブ診断・限定改善・30年実計算

Status: OWNER-AUTHORIZED / LIMITED IMPLEMENTATION AND EXECUTION（Owner発出時に有効）
Repository: spe-flatvat/SPE
納品先: work/chatgpt-handoff

## 固定入力
- Work: e2046ec0dfcecdb30b1658727e81b274acef1efd / handoff/chatgpt-operating-cash-working-capital-native-20261223/
- Claude: 8a1cc21850d76c5e114eb4a0c9ead1ff16f25712 / handoff/claude-native-convergence-credit-investment-20261223/
- Claude Interface.md、Native_Requests.csv、convdiag.py、Manifest、試験を固定版から回収し、必要原本を実バイト照合する。既存依存関係・固定基準を再利用する。

## 目的
SQ・ROWなし2042年の未収束（元本支払残差1.1311e-4）をネイティブで特定し、経済規則を変えずに解消可能なら実装・30年実計算まで進める。N3置換100%の2041年三枝と2044年現物交換の経済的投資停止を区別する。

## 実行
1. Claude診断を既定OFFで接続。名前付き28残差、金融ベクトル、有効制約・射影、ステップ種別を記録。停滞点の同一evaluateによる有限差分ヤコビ、特異値、階数、零方向、境界の片側差分を取得。元本・投資の実行可能配分区間と既存規則の確定点を示す。階数欠損・不整合・境界不連続を区別し、仮説を確定扱いしない。
2. SQ・ROWなし2041–42を同一固定入力でOFF／EXPECTのみ／BOTH比較。各経路の期首状態差も明示し、必要なら同一期首状態から局所比較。2041年N3置換100%現金15の倍率1.0/0.8/0.9について残差・制約・配分区間を比較。2044年現物交換の投資停止は資金制約として別掲。
3. 原因に対応する数値解法のみ限定改善。元のevaluateの残差 TOL=CASH_TOL=1e-8、PRICE_TOL=1e-12、元の需要／供給拘束枝、会計恒等式、同一入力再実行一致を維持。反復上限増加、許容緩和、信用緩和、高GDP枝選択、架空資金、契約順位・投資下限変更は禁止。解集合が非一意なら区間を報告し、任意選択を正式解としない。
4. 条件を満たせばSQ・ROWなし2026–55を完走させ、SQ/F/N3共通個人税/N3置換100% × ROWなし/現金15の8条件を同一改善版で30年内生実行。固定版との差、GDP・投資・資本・信用・元本・営業現金・資金床・ROW資金配分を年次比較。未収束なら確定年まで保存し30年値を捏造しない。他の実行可能条件は継続。既存140系列を保持し全系列再計算は不要。比較単体HTMLに新規完走経路と未完了状態を明示。
5. Claude固定714試験、接続試験、代表OFF生CSV回帰、代表ON再実行、会計・資金制約検査、HTMLとCSV照合・表示試験を実施。既存PASSは再利用し、未実施は明示。初期不合格と修正を記録。

## 納品
新規ディレクトリ handoff/chatgpt-native-convergence-credit-investment-20261223/ にコード、診断CSV、年次結果、比較HTML、試験・実行ログ、Report.md、Manifest、SHA256SUMSを個別原本で格納。固定納品Commitを空bareへ事後取得し集合・サイズ・実バイトSHA-256照合、保全記録を納品。実行時間と未達範囲を報告。追加開始承認不要。原因未確定・数値候補不合格の場合は限定STOPとし、経済規則変更は別Owner裁定。既存140系列・固定基準・M21 COMPLETED・RP-023/M19–25 HOLD・RP-024 PENDING・B12-7保留を維持。main変更、正式採用、Finding Close、DL更新、Freezeは禁止。ZIP不要。
