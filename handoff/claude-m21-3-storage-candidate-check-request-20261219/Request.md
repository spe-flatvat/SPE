# SPE M21-3｜収納候補の限定独立確認・代表実行経路検証
2026-12-19 JST
Status: OWNER AUTHORIZATION VIA ISSUANCE / LIMITED INDEPENDENT CHECK AND EXECUTION
Repository: spe-flatvat/SPE

## 固定入力
- M21-2: 9df40257b19c90e827d4c134b1722d855d1ea643 / handoff/m21-2-storage-candidate-20261219/
- M21-1: dcfe525cb13314b87cbbb111fb47e4d76c8499df / handoff/claude-m21-1-storage-scope-20261219/
- main基準: 792e9d9012a844f50e1433d29ca0393c601a700f
- B12-12 OFF: 2812582f56f0e9e2cf564cf3c00732934c14c6db
- B12-14 ON: 4305016a334931046fbdf53a4e77c7fc1b417581
- B12-15: ec8f9ded4cea3bf70c820c26efc098bdb487d4b6
- B12-16: 548623a1661add542f991f569b8e2e7f4aa84a49

## 目的・実務
M21は開発成果の収納工程。M21-2の実体を対象とし、収納に伴う差分と実行可能性のみ独立確認する。既存自己検証PASSを再利用し、B系列全体の独立検算を反復しない。
1. M21-2の207納品原本を固定版から自己取得し実バイトSHA256・サイズを照合。自己参照を除く台帳の期待値と固定Git原本からの記録を区別。Candidate/185件の原本バイト・Gitモード・配置をM21-1台帳と照合する。既存自己照合385件は再利用可。
2. 固定mainの一時作業ツリーへ納品済み適用手順で収納候補を実適用し、追加185件・既存151件（M20基準13件を含む）不変を確認。現在のmainとの差を読み取り確認し、変化があれば衝突範囲を明示。mainへの書込禁止。
3. 収納後の実行経路からF・C−0.5・複合有事のOFF/ON各1系列、各30年次、合計60年次を実際にネイティブ計算し、対応する固定B12-12/14の年次・財政・資本・復旧・追加発行等の出力と比較する。収束、行数、列、数値差、許容値と根拠、実行時間、環境を記録。固定参照・平置き入力・B12-11 Manifest等は納品手順で自己回収。旧M20 import・fixed_blocks等の未確認経路は代表実行で通った範囲を明記。対象系列のみ選択するための最小実行用ラッパーは可、モデル・係数・政策・計算ロジック変更は禁止。既存ランナーの全系列実行を避け、実行不能なら具体的制約と影響を報告。全系列再計算・新規感度不要。
4. 比較HTMLとデータの固定原本同一性、M21-2の代表UI確認結果、Interpretation_Notes.mdのB12-16注記4点・F A南海財政回復補足・既存Finding・留保の引継ぎを確認。原本同一なら既存UI検算を再利用し、全面再検証不要。Android実機・平時ON直接計算は収納条件にしない。
5. Tag_Candidates.mdの2候補（m21-rp024-storage-source-1: 4305016a334931046fbdf53a4e77c7fc1b417581、m21-rp024-storage-source-2: 548623a1661add542f991f569b8e2e7f4aa84a49）と既存main・タグによる36固定Commitの包含を実gitで独立確認。台帳外SHAや外部依存の残存リスクを区別。タグ作成・push・保護設定変更禁止。
6. main収納可否の技術的見解、阻害事項・限定修正の必要性、未確認範囲を報告。問題がなければ追加改修不要と明記。正式採用判断はOwnerに留保。

## 引渡し
work/claude-handoff の handoff/claude-m21-3-storage-candidate-check-20261219/ に Report.md、原本・適用差分照合結果、代表60年次実計算原本・固定結果比較表、実行/検証コード・ログ、タグ包含確認結果、Reproduce.md、Manifest.csv、SHA256SUMS.txtを個別原本で追加格納。ZIP・既存上書き禁止。固定納品Commitから別の空bare等へ事後取得し全納品原本の実バイトSHA256・サイズを照合し、件数・取得経路・不一致・所要時間を報告。PASS/FAIL/INFO/未検証、検算側誤りを区別。阻害事項は範囲限定し可能な作業を継続。Owner発出後追加開始承認不要。

## 境界
RP-023/M19–25 HOLD、RP-024 PENDING、M20固定基準・名目アンカーHOLD、B12-7留保、既存Finding非Close、N/C3対象外、R4繰延を維持。消費性向・SQ/F曲線近似等の次期開発は対象外。正式採用、Acceptance、Finding Close、DecisionLog、Freeze、main/public反映、タグ作成、M21-4自動承認は禁止。
