# SPE｜B3・B3CBP独立検算及び初夢版公開準備
Status: OWNER-AUTHORIZED / LIMITED VERIFICATION AND DOCUMENT PREPARATION ON ISSUANCE
Repository: spe-flatvat/SPE
担当：Business Work
公開基準：41c9527c85c7afd6355f8e0b524db9d84d7c0643
Owner裁定：3cf64c318632a7579b18cc1d939341cd75e2b24f
Claude成果：69146abbf2aacac3c09e744b6ec94734c2380d47
Claude照合記録：2b1503947a3eb95e8ba1285eb71396b23c3f2d5f
報告書・独立検算引継ぎ：handoff/claude-post-m24-candidate-selection-20261228/Report.md および Independent_Verification_Handoff.md（上記照合記録固定版）
先行依頼：3476e79c24028b59da77a7a9aa9c4d25d8b60e66

## 1. 目的・優先順位
B0現行公開基準を維持し、B3（DIVO+COND）とB3CBP（政府債需要を貸付必要額から除外）を独立検算する。採用を前提とせず、初夢版公開準備を並行実施する。既存PASS・原本を再利用し、追加クレジット購入なし。公開予定12/30–31、1/1告知。時間不足時は現行基準の公開成果を優先し、検算未達を明示する。

## 2. 独立検算
固定原本・設定・コード・再利用台帳を自己取得し必要な実バイトSHA-256照合。Claude自己点検を独立PASSとしない。公開固定環境Python3.12.16/NumPy2.3.5/pandas2.2.3/SciPy1.17.0を優先。Claude代替環境との差を分離し、公開値に混在させない。
- B0は既存独立検算24本線を再利用。B3/B3CBPはまず−0.5%平時・複合×SQ/F/N3各6件、次に0%平時N3のB1/B3/B4停止と−0.5%NA SQのC13Y FAILを優先。採用可能性が残る候補は本線24条件（成長0/−0.5×平時/TW/NA/複合×SQ/F/N3）を整備。B3CBPの未実行条件は新規計算と明示。全174件の再実行不要。
- 2047年停止の残差項目、反復履歴、閾値振動、初期値依存を確認。許容差緩和禁止。限定的な診断修正は別候補・差分・OFF回帰を明示し、無断採用しない。C13Y年1800上限、NA SQ3993回、旧C13 N3 2853、既知FAILを区別。STOPを補間しない。
- 準備率パラメータ1/13.16/26.3%の代表対照を独立実行（−0.5%複合SQ/F/N3を優先、既存同一条件再利用可）。13.16%は観測流動性比率の半分という仮定で法定準備率ではない。B0/B3の依存性、B3CBPの民間投資改善、資金代替による間接財政支援残存可能性、担保拘束未実装、借換え、金利・物価未接続を検証。1.5/1.75%金利・2/10%上限は先行感度を活用。
- DIVO前年営業キャッシュ上限、2026年営業キャッシュ約−12兆円、2027年配当全停止、N3長期配当ゼロ、期首剰余金・預金未考慮、実証根拠なしを検証。家計発生所得/現金受取/実質消費、企業投資/配当/内部資金、供給制約、政府未払/債務/利払い、銀行自己資本/中銀貸付、F50:50実払・繰延、N3財政便益を比較。投資低迷（2030年の半分未満）と投資ゼロを区別。B4効果未同定、B4CBP参考。C21/C29等適用検査、未実施明示。GDPや政策順位を目的とした調整禁止。
- 推奨は採用なしも可。B0の制約も開示。候補の独立検算結果、未達、公開差替え可否、Owner裁定事項を提出。

## 3. 公開比較UI（必須）
現行B0の固定公開基準24ケースを用いた公開候補HTMLを整備。候補比較は別の診断表示又は別HTMLとし、公開基準と混同しない。独立した2グラフ、初期値は非労働成長−0.5%、複合危機、本線P（M＝医療介護改定を含む）、グラフ1 名目GDP（兆円）、グラフ2 家計発生可処分所得（兆円・名目）。以後自由に変更可。STOP/未計算/NAを別系列で代替しない。既存HTML再利用、オフライン・選択肢・データ対応・モバイル検証。Owner実機確認用に納品。

## 4. RP-024 SIMULATE 上級・原本利用型（必須）
現行確定M24atを基準に、採否裁定後に参照先を更新可能な構成。既存公開候補の表現様式を踏襲。Google Colabを主例、ローカルPythonを補足、Termuxは確認済み範囲のみ。固定Commit原本取得、依存環境、実行コマンド、公開結果再現、入力変更、SQ/F/N3比較、CSV読込・グラフ・保存・独自検証、制約・未接続事項を記載。参考 https://zenn.dev/daisuke_test/articles/8261d68dbda9f4 の「4. Pythonでの使い方：具体的なコード例」を実際に参照し、記述様式を参考にする（取得不可なら明示）。
実行可能な SPE_QuickStart.ipynb を追加。Colabで開き全セル実行できる構成、固定版取得・環境確認・公開基準再現・独自条件・比較グラフ・生CSV保存。公開再現と自由入力を分離し、実際のインターフェースのみ使用。既定比較条件は第3節に合わせる。依存版がColab標準Pythonと非互換なら実行可能な環境構築経路を検証し、代替環境の再現差を明示。架空コード・架空PASS禁止。Linux上の実行検証と実Colab検証を区別し、実Colab操作不可ならOwnerがノートブックを開いて試せる手順・期待結果・所要時間目安を渡す。公開後に利用可能なOpen in Colab導線を用意し、未公開ブランチのアクセス条件を明記。
格納先（work/chatgpt-handoff）：
handoff/rp024-v1-publication-candidates-20261227/docs/SimulateAdvanced.md
handoff/rp024-v1-publication-candidates-20261227/public/docs/SimulateAdvanced.html
handoff/rp024-v1-publication-candidates-20261227/public/docs/SPE_QuickStart.ipynb
README/index.html最終接続はRP-024担当。既存候補を無断変更しない。

## 5. 納品
work/chatgpt-handoff の handoff/chatgpt-post-m24-independent-verification-publication-20261228/ に Report.md、検算台帳・設定・差分・ログ・新規生CSV・比較表・UI HTML・公開引継ぎ・Manifest/SHA256SUMSを個別原本で格納。第4節の3成果物は指定先にも格納し、固定参照と照合記録を報告。容量制約時はケース単位永続保存、既存原本削除・ZIP禁止。固定版事後取得・サイズ・実バイトSHA-256照合。未達・制約を明記し、完走・検査PASS・納品・CUSTODYを区別。Ownerへの追加提出要求は最終手段。
M24 COMPLETED、RP-024 PENDING、RP-023／旧M19–25 HOLD維持。main変更、公開基準差替え、正式Acceptance、Finding Close、DecisionLog更新、Freeze、Canonical化、HOLD解除、公開承認は禁止。Owner発出後追加開始承認不要。
