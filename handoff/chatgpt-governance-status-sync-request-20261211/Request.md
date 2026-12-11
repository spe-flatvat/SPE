# SPE｜管制文書同期・既存証跡回収・main反映候補生成依頼
発出日：2026-12-11
Status: OWNER-AUTHORIZED / LIMITED INVESTIGATION AND DRAFT GENERATION / NO MAIN WRITE
Repository: spe-flatvat/SPE

## 目的
既存の正式裁定・開発到達点とmainの管理文書を同期するため、既存証跡を自己回収し、main反映候補の実原本を生成する。過去の統制の再構築や再承認は目的としない。

## 対象
- specifications/RPInventory.md
- specifications/ProjectStatus.md
- docs/ProjectRoadmap.md
- docs/DocumentationIndex.md

調査起点 main: cd7034983ebf857f7f1b343e87b9d16bdaaef4a0。実行時mainを固定し差分を確認する。docs/DecisionLog.md DL-012/DL-013、engine/baselines/f-sq-n3-20261130/README.md は参照のみ。別の正式Milestone管理文書が存在すれば所在と必要な変更を報告し、勝手に改訂対象を拡大しない。

## 証跡回収
1. RP-023正式発出レシート・発出原本を優先探索。v0.3保全記録 f4939211f1ab5b5848d3aa5293078bb651e2028b、E-01〜04 2d747d2b4162d11b915575ffc791607a37ef95df は探索起点。12月2日HOLD指示 6679fd34583275600b0720373938181449c7e8cf / handoff/chatgpt-m19-rp023-close-preparation-request-20261202/SPE_Work_M19_RP023_Close_Preparation_Request_20261202.md とDL-013を利用する。
2. M20既存Owner完了裁定レシート・最終Colab実行証跡・正式格納Commitを回収。12月2日完了宣言の既存記録を再利用し、新規完了承認や再実行を求めない。正式採用候補 8641866a9012ed76ba093542a41b0cc4a2e6009c、Owner承認レシート 38dbc0de202f02e6bfab3a55901aba23b913d902、DL-013は探索起点。候補Commitと実際のmain格納Commitを区別する。
3. M1〜M18はレシート遡及発行不要。既存成果物・Git履歴・タグ・後続工程・既存完了記録を証跡として採用する。M1〜4既存完了を維持。M5〜17の到達点と正式状態を区別し、M18の中断状態をRP-022/DL-012等で確認。成果物のみから未確認の正式承認を創作しない。レシート不存在はSTOP条件としない。
4. Git全参照、handoff、Project、既存チャット等の利用可能な経路を自己回収。取得不能は限定記録し、他の作業を継続する。既存PASSを再検証しない。

## 改訂方針
- RPInventory v0.7候補：RP-001〜022の記載維持、RP-023 HOLD登録、確認できた検証状態・固定根拠を記載。RP-024は正式未発出のため登録しない。
- ProjectStatus：M1〜18の確認済み状態・到達点、M19 HOLD、M20 COMPLETED（既存完了裁定を根拠）、RP-023 HOLD、RP-024 PENDING、M20固定基準以降の追加精緻化・暫定公開準備を区別して記載。M19–25の既存HOLD対象と新規M20の限定完了を混同しない。
- ProjectRoadmap：古いv6策定前の現況を更新し、既存の開発方針と現在の追加精緻化・暫定公開準備を記載。新規Milestone発出や期限設定はしない。
- DocumentationIndex：v5の歴史的位置付けを維持し、v6、RPInventory、ProjectStatus、M20固定基準等への実在する相対リンクを整備。
- 既存言語・構成・規範を尊重。確認できない事項は明示し、推測で補わない。現行文書が正しければ変更不要とする。

## 成果物・引渡し
work/chatgpt-handoff の handoff/chatgpt-governance-status-sync-20261211/ に以下を個別原本で格納。
- Report.md：証跡一覧（対象・状態・固定Commit・パス・根拠・確認限界）、変更対象、Owner裁定事項
- Candidate/ 以下に元パスを保持した改訂全文4原本（変更不要なら理由を報告）
- Main.diff：固定mainとの差分
- Manifest.csv / SHA256SUMS.txt：候補・報告・差分の実バイトサイズとSHA-256
固定Commitから事後取得して原本照合。固定main、成果Commit、保存先、照合状態を報告。ZIP禁止。候補生成・引渡しまで同一依頼で実行し、追加承認待ちにしない。

## 境界
main書込み、正式採用、DecisionLog更新、RP-023/M19–25 HOLD解除、RP-024正式発出、M20再開、Finding Close、Acceptance、Freeze、固定開発基準変更、過去成果の再計算・全面監査、新規レビュー義務は禁止。今回の成果はmain反映候補であり、正式反映は別途Owner裁定。既存証拠条件は変更しない。
