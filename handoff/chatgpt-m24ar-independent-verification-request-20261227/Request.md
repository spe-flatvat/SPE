# SPE M24ar｜Business Work 独立検算・公開候補検証
Status: OWNER-AUTHORIZED / INDEPENDENT VERIFICATION / NO FORMAL ACCEPTANCE
Repository: spe-flatvat/SPE
基準日: 2026-12-27 JST
対象固定Commit: f3bdfe37b500424b39c769cb84410a768531dd45
対象ディレクトリ: handoff/claude-m24ar-final-comparison-20261227/
M24ar依頼: cd3d31bfc9ccf0e6d3302dfa30be7fd53f72870b
M24aq裁定: cd26b8e74c86a367a5201983998e3180b59f03e4
M24ap裁定: 3ae7017f8139fb7ae0aa3c0899f7f9c08545d876
並行M24as依頼: 0b9c4a9fe6339486e1a6cc46980f094cb57f29e7

## 目的・制約
初夢版の最終比較候補を独立に検算し、公開判断に必要な証拠を提出する。Claude自己検査を独立PASSとしない。Businessの既存利用枠・クレジット内で実行し、追加購入は禁止。利用枠不足時は完了分を保存・納品し未検算範囲を明記する。M24as、RP-024、Pyodideを停止させない。対象コード・政策条件を変更しない。

## 1. 固定資料・実行環境
Report.md、Independent_Verification.md、Reproduce.md、Config/Public_Candidate_Profile.json、Config/Jobs.txt、Results/Raw_Run_Hashes.csv、Results/OFF_Regression.csv、Results/Solver_Before_After.csv、Manifest・SHA256SUMS及び実行依存を固定版から自己回収。実バイトSHA-256・サイズを可能な範囲で照合し、取得不能を限定記録。約0.9GBのケース別生出力は未格納でM24asが保全補完中。待たずに固定入口から独立実行し期待ハッシュ・集計値と比較する。生出力取得と再生成を区別する。固定環境を優先し、代替環境ならバージョン・差異・影響を記録。既存の同一固定版PASSは再利用可。

## 2. 独立実計算（優先順）
最優先は本線24ケース（SQ/F/N3 × 非労働成長0%/−0.5% × 平時/台湾/南海/複合、2026–2055年）。利用枠が限られる場合は平時6本、−0.5%南海N3・複合N3及び対応SQ/Fを優先し、残り本線へ進む。代表OFF回帰、S4 N3 STOP、N3医療20.4%感度、法人税・F配分等の代表感度は本線の後に可能な範囲で実行。81本全面再実行を必須としない。ケース単位で永続保存し再開可能にする。固定期待ハッシュとの一致数、数値比較の対象・許容差・最大差・欠損を明記。ハッシュ不一致を数値一致で置換せず区別する。比較対象未取得なら未検証とする。

## 3. 独立検査
Claudeのchecks_ar.pyの結果を参照しつつ、別の検算式・台帳集計で主要保存則、貸借対照表、貸出/国債残高、主体間債権債務、現金・未払、税・保険料・給付、GDP・消費・所得の整合を確認。既存許容差を緩めない。年次と累計・期末残高の区別、単位、集計期間を確認。
- WedgeSolve.pyの端点判定が元の残差・価格・資金受入条件を満たすか、改善前後の出力差を検証。
- AgentYear.py record()の全年通し番号と年別実評価回数を独立確認。旧C13の9件FAIL（本線2件）、C13Yの感度3件超過、本線最大929回の根拠を検証し、両判定を併記。正式基準変更はOwner裁定待ち。
- N3窓口50%本線（高額療養費軽減なし近似）、N50CAP 20.4%感度の算出根拠、55%限度額算出基準未接続、自己負担非課税・価格指数を確認。法人税21.8%暫定と3方式の定義を区別。
- CashBridge.py/Intraperiod.pyの決済・元本記帳順、未受取資金利用の有無、企業元本延滞、帰属家賃の現金所得除外、消費式参照現金と台帳の整合、介護基金2026–27年収支を確認。
- −0.5% N3の投資停止・GDP急落の再現と主要経路を確認。M24asの原因調査とは独立に行い、政策帰結かモデル欠陥か未確定なら明示。
- S4 N3の2049年貸出残高差によるSTOP、F予算段階確保未払、既存FAILを保持。補間・許容差緩和・無断修正禁止。
- 最終比較表・Comparison_M24ar.htmlの表示値、ケース・単位・所得定義・STOP/FAIL注記が固定集計と一致するか確認。実機ブラウザ未検証なら明示。Pyodide実装は別管制。

## 4. 成果引渡し
work/chatgpt-handoff の handoff/chatgpt-m24ar-independent-verification-20261227/ に Report.md、実行環境・固定依存照合表、ケース別実行/比較台帳、独立検算コード・結果、差異/FAIL/STOPログ、公開判断上のFindingと影響範囲、再現手順、Manifest・SHA256SUMSを個別原本で格納。実行生出力は可能な範囲で個別保全し、容量制約時は取得経路・未保全範囲を明示。固定Commitから事後取得し実バイトSHA-256・サイズ照合。GitHub書込み不能時は個別Markdown等を直接引渡し、格納未完了を明記。ZIPなし。利用枠不足前に途中成果を保全する。
自己検査・独立検算・公開判断を区別し、実行数、検査PASS/FAIL/STOP/未実施、原本保全範囲を報告。main変更、正式Acceptance、Finding Close、DecisionLog更新、Freeze、Canonical化、HOLD解除、公開承認は禁止。RP-023／旧M19–25 HOLD、RP-024 PENDING維持。追加クレジット購入なし。
