# SPE M21-2｜B系列開発成果のmain収納候補実体生成・固定依存保全準備
2026-12-19 JST
Status: OWNER AUTHORIZATION VIA ISSUANCE / STORAGE CANDIDATE GENERATION
Repository: spe-flatvat/SPE
Delivery branch: work/chatgpt-handoff

## 固定入力
M21-1 Claude成果: dcfe525cb13314b87cbbb111fb47e4d76c8499df
handoff/claude-m21-1-storage-scope-20261219/
特に Results/Storage_Inventory.csv、Results/Dependency_Map.csv、Code/Retrieve_Verify.py、Report.md、Main_Layout_and_Conflicts.md、Remaining_Items.md、Manifest.csv、SHA256SUMS.txt。
B12-12: 2812582f56f0e9e2cf564cf3c00732934c14c6db
B12-14: 4305016a334931046fbdf53a4e77c7fc1b417581
B12-15: ec8f9ded4cea3bf70c820c26efc098bdb487d4b6
B12-16: 548623a1661add542f991f569b8e2e7f4aa84a49
main基準はM21-1記載の完全SHAを取得して固定し、現HEADとの差も確認する。既存M20基準・正式政策・公開物は不変。

## 実務・成果条件
1. M21-1納品21原本を固定版から自己取得し実バイト照合。台帳385原本/36コミットを既存取得スクリプトで自己回収・SHA256/サイズ照合（Claude申告を自己PASSに代えない）。既存期待値327件と今回記録58件の区別を維持。
2. 台帳の新規追加185件をmain相対パスどおりの実体として納品ディレクトリ内 Candidate/ に生成する。参照166件、中間ログ21件、既存M20 13件は原則複製不要。engine/rp024/、reviews/RP-024/ の配置はM21-1案に従う。衝突・欠落・必要な追加依存は限定的に補完し理由と差分を記録。原本は改変せず、必要な起動用アダプタ・説明は別ファイルとする。実際に適用可能な収納手順/スクリプトを生成し、固定mainの一時作業ツリーに適用して差分・既存ファイル不変を確認する。mainへのpushは禁止。
3. 収納候補の実行経路を確認する。現行ランナーの固定git参照、相対パス、import、動的読込、環境依存を実際の取得・起動前検査で確認し、必要なら最小の起動確認を行う。既存全系列再計算・独立検算反復・新規感度は不要。数値モデル・係数・政策入力を変更しない。実行未確認範囲は明示し、静的確認を実行PASSとしない。numpy/pandas/Playwright等は取得可能な成功環境の情報と今回実環境を区別して記録。旧M20 import、台帳外SHA17件等は現行実行への影響に限定して確認する。
4. B12-12 OFF36/1080、B12-14 ON36/1080（危機27/810実計算、平時9/270再利用）、比較HTML・データの原本同一性を確認。収納候補HTMLの起動・代表表示/CSV取得を可能な範囲で確認し、既存UI検算は再利用。B12-16注記4点とF A南海財政回復OFF2051→ON未達の補足、B12-12丸めFAIL1を含む既存Finding・未較正・制約を別説明文に反映。公開UI改修・Android実機・平時ON直接計算は収納の前提としない。
5. 36固定コミットの祖先関係・既存refからの到達性を実gitで確認し、全依存を包含する最小限の保全タグ候補（名前・対象SHA・包含証拠・残存リスク）を提示。タグ作成・push・保護設定変更は禁止。固定SHA取得成功と永続到達性を区別。
6. 収納候補の実ファイル、適用スクリプト、原本対応台帳、差分/検証結果、依存・タグ候補、実行手順、制約説明を引き渡す。未取得の当初ロードマップ/B13以降は未確認のまま維持し、不要な調査を追加しない。

## 引渡し・保全
work/chatgpt-handoff の handoff/m21-2-storage-candidate-20261219/ に Candidate/ 実体、Report.md、Storage_Manifest.csv、Dependency_and_Ref_Checks.csv、Tag_Candidates.md、Reproduce.md、適用/検証スクリプト・ログ、Manifest.csv、SHA256SUMS.txtを個別原本で追加格納。ZIP禁止、既存原本上書き禁止。固定納品Commitを別の空bare等から事後取得し全納品原本の実バイトSHA256・サイズ照合、件数・経路・不一致・所要時間を報告。生成・検証・引渡し・保全・main収納を区別。阻害事項は範囲を限定し可能な作業を継続。Owner発出後追加開始承認不要。

## 境界
M21は開発成果の収納工程であり新規モデル開発ではない。RP-023/M19–25 HOLD、RP-024 PENDING、M20固定基準・名目アンカーHOLD、B12-7留保、既存Finding非Close、N/C3対象外、R4繰延を維持。正式採用、Acceptance、Finding Close、DecisionLog、Freeze、main/public反映、タグ作成は禁止。C系列は別開発。M21-3/4の自動起票・承認なし。
