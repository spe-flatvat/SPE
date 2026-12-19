# SPE M21-4｜B系列開発成果のmain収納・固定依存保全
2026-12-19 JST
Status: OWNER AUTHORIZATION VIA ISSUANCE / MAIN STORAGE AND CUSTODY
Repository: spe-flatvat/SPE

## 固定入力
- main基準: 792e9d9012a844f50e1433d29ca0393c601a700f
- M21-1: dcfe525cb13314b87cbbb111fb47e4d76c8499df / handoff/claude-m21-1-storage-scope-20261219/
- M21-2: 9df40257b19c90e827d4c134b1722d855d1ea643 / handoff/m21-2-storage-candidate-20261219/
- M21-3: 0c860ffa43dc6ea78fe3f2af31c4a92e4bf65aea / handoff/claude-m21-3-storage-candidate-check-20261219/
特に M21-2 Candidate/, Apply_Candidate.py, Storage_Manifest.csv, Interpretation_Notes.md, Reproduce.md, Tag_Candidates.md、M21-3 Report.md, Results/Native_Extra_Fixed_Requests.csv, Results/Tag_Coverage_Check.csv, Reproduce.md, Code/shim/curl。

## Owner発出による権限
本依頼の発出をもって、以下に限定したmainへの追加commit/push、指定2タグの作成/push、work/chatgpt-handoffへの成果格納を承認する。既存main変更・削除、force push、既存タグ変更、ブランチ削除、保護設定変更、public反映は禁止。権限不足時は回避せず具体的制約を報告し、適用可能な候補と手順を引き渡す。追加開始承認不要。

## 実務
1. M21-2固定207原本の既存自己照合を再利用し、実際に適用する185件のバイト・サイズ・Gitモードを確認。M21-3固定90原本を自己取得し、Manifest/SHA256SUMSと照合（自己非列挙原本は固定Git原本から記録）。main HEADを確認し固定基準と異なる場合はmain書込のみ停止、差分・影響を報告。
2. M21-2のCandidate/185件を納品済み適用手順でmain相対パスへ追加。既存151件（M20基準13件、正式政策、publicを含む）のバイト・Gitモード不変を確認。モデル・コード・UI原本は改変しない。
3. 保全補助資料を新規 engine/rp024/storage/ に格納する。M21-1の385件台帳とM21-3の52件を原本対応が追跡できる形で統合（commit:path単位の重複確認、期待437件、33件はM20台帳掲載済み・19件は両台帳未掲載）。固定SHA、原本パス、実バイトSHA256、サイズ、取得経路、出典を記録。52件の実体をmainへ複製しない。取得スクリプト・手順を既存成果から再利用し、追記分の固定Git取得を可能にする。M21-2 Interpretation_Notes.md、実行手順、固定入力・平置き配置・環境情報、M21-3のraw遮断時の固定Git代替取得手順/必要な補助コード、固定成果参照、タグ対応を格納。原本の説明を改変する場合は別補足とし、既存Finding・未検証を維持。437件は全経路の完全閉包とは宣言しない。補助資料の正確なファイル一覧と追加件数を記録。
4. 指定タグ m21-rp024-storage-source-1 → 4305016a334931046fbdf53a4e77c7fc1b417581、m21-rp024-storage-source-2 → 548623a1661add542f991f569b8e2e7f4aa84a49 を作成しpushする。既存同名タグが同一SHAなら再利用、異なる場合は変更せず該当操作停止。既存main・タグと合わせ36固定Commit、追加21コミット、台帳外commit型17 SHAの包含はM21-3証拠を再利用し、remote refの実在・対象SHAと必要な包含を確認。タグ保護設定は変更せず残存リスクを明示。
5. mainへの追加差分が185原本＋明示した補助資料のみであることを確認し、通常のcommit/pushを行う。競合・権限不足時はforceや保護回避禁止。固定main収納Commitを別の空bare等から事後取得し、185件と補助資料全件の実バイトSHA256・サイズ・Gitモード、既存151件不変、remoteタグ対象SHAを照合。既存の代表60年次実計算・UI確認を再利用し、全系列再計算・新規感度・追加独立レビュー不要。main収納とタグ保全の部分成功/失敗を区別する。
6. work/chatgpt-handoff の handoff/m21-4-main-storage-20261219/ に Report.md、収納先・原本対応台帳、統合依存台帳、main差分/事後照合結果、タグ確認結果、適用・検証手順/コード・ログ、Manifest.csv、SHA256SUMS.txtを個別原本で追加格納。固定納品Commitから事後取得し全納品原本の実バイトSHA256・サイズ照合。main固定Commit、タグ名/対象SHA、追加件数、既存不変件数、取得経路、所要時間、不一致・残存制約を報告。ZIP禁止。main収納・タグ作成・事後照合・handoff保全が実達成された場合のみM21収納作業完了と報告する。

## 境界
M21は開発成果収納であり正式モデル採用・公開ではない。RP-023/M19–25 HOLD、RP-024 PENDING、M20固定基準・名目アンカーHOLD、B12-7留保、既存Finding非Close、N/C3対象外、R4繰延を維持。B12-16注記4点、F A南海財政回復補足、丸めFinding、平時ON再利用、未較正・未検証経路・外部依存を維持。Acceptance、Finding Close、DecisionLog、Freeze、HOLD解除、public反映、次期モデル改修は禁止。消費性向・SQ/F曲線近似はM21後の議論事項。M21-5自動起票なし。
