# SPE M21-1｜B系列開発成果の収納対象特定・固定依存関係回収
2026-12-19 JST
Status: OWNER AUTHORIZATION VIA ISSUANCE / STORAGE PREPARATION
Repository: spe-flatvat/SPE

## 目的
M21は新規モデル開発ではなく、開発成果のうちSPE mainへ収納可能なものを収納する工程。本作業はその実務準備として、収納対象・必要原本・依存関係・配置候補を特定し、後続担当が自己回収可能な引渡し成果を生成する。正式採用・main書込み・公開は本作業外。

## 固定入力
- B12-12: 2812582f56f0e9e2cf564cf3c00732934c14c6db / handoff/rp024-b12-12-integrated-full-series-20261219/
- B12-14: 4305016a334931046fbdf53a4e77c7fc1b417581 / handoff/rp024-b12-14-crisis-financing-integration-20261219/
- B12-15: ec8f9ded4cea3bf70c820c26efc098bdb487d4b6 / handoff/claude-rp024-b12-15-crisis-financing-independent-check-20261219/
- B12-16: 548623a1661add542f991f569b8e2e7f4aa84a49 / handoff/claude-rp024-b12-16-fiscal-cap-discontinuity-20261219/
- B12-12独立検算: 868306a02d299aaca9d8df6a6482e31e8b11302a
- M20既存基準: mainの engine/baselines/f-sq-n3-20261130（上書き禁止）
mainの現時点のHEADを読み取り固定SHAを記録。固定依存台帳、実行コード、既存B系列ロードマップ・Owner裁定を可能な範囲で自己回収。同一固定版の自己検証PASSを再利用。

## 実務
1. B系列の当初作業範囲と実施済み・留保・未実施を既存記録から照合。B12-7留保を維持し、B13以降の既定項目があれば明示。資料未取得は未確認とし、推測で完了扱いしない。
2. B12-12政策準拠OFF36系列1080年次、B12-14診断ON36系列1080年次（危機27/810実計算、平時9/270再利用）、比較UI、実行ランナー、設定、政策入力、全推移依存、再現手順、仕様・制約、必要な独立検算証跡を特定。VAT補助270年次等は本系列と区別。B12-16注記4点、B12-15記載漏れ補足、既存Findingを引継ぐ。
3. 実行コード・設定・入力・依存ファイルを固定Commitから実際に回収し、再帰的なimport・動的読込・git参照・パス・外部ライブラリ・実行環境・生成物の依存を静的に追跡。必要原本ごとに取得元repo/commit/path、実バイトSHA-256、サイズ、取得・照合状態、用途、依存先を機械可読台帳に記録。取得不能や未識別を明示。既存自己照合証拠を再利用したものは区別。新規ネイティブ計算や既存全系列再現は不要。
4. 固定mainの構造・既存ファイル・公開範囲を読み取り、収納先候補を原本単位で提示。新規追加・既存との衝突・参照のみ・中間成果handoff維持・留保を区別。M20固定基準、既存正式政策、既存公開物を上書きしない。main内で再現可能とするためのパス変更等が必要なら最小差分候補を示すが実装しない。固定原本を重複格納する必要はなく、後続が取得できる固定参照を台帳に含める。
5. 後続M21収納候補生成担当が台帳から原本を自己回収できるよう、取得・照合用スクリプトまたは具体的な機械実行可能手順を生成し、静的な参照解決・取得照合を実施。依存閉包の確認範囲と未確認を明示。公開候補説明補完・実機確認・平時ON直接確認の要否を区別し、C系列Pyodideは別開発として扱う。新規開発を収納の前提にしない。

## 引渡し
Report.md、Storage_Inventory.csv（原本・固定取得先・SHA256・サイズ・収納先候補・用途・状態）、Dependency_Map.csv、Main_Layout_and_Conflicts.md、Remaining_Items.md、取得照合スクリプト/手順・結果・ログ、Reproduce.md、Manifest.csv、SHA256SUMS.txtを個別原本として work/claude-handoff の handoff/claude-m21-1-storage-scope-20261219/ に追加格納。必要な原本は固定参照で引渡し、取得不能なものを取得済みとしない。ZIP・既存上書き禁止。固定Commitから事後取得し全納品原本の実バイトSHA-256・サイズ照合、件数・経路・不一致・所要時間を報告。収納準備完了とmain収納完了を区別。Owner発出後追加開始承認不要。

## 境界
RP-023/M19–25 HOLD、RP-024 PENDING、M20固定基準・名目アンカーHOLD、B12-7留保、既存Finding非Close、N/C3対象外、R4繰延を維持。新規モデル/UI改修、新規感度・再計算、正式採用、Acceptance、Finding Close、DecisionLog、Freeze、main/public反映は禁止。M21後続工程の自動起票・承認は行わない。
