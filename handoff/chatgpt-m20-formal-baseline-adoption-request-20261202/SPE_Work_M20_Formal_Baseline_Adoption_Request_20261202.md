# SPE｜M20 正式発出・固定開発基準先行格納実行
発出日：2026-12-02
Status: OWNER-AUTHORIZED / LIMITED FORMAL BASELINE ADOPTION / EXISTING WORKFLOW GATES RETAINED
Repository: spe-flatvat/SPE

## Owner裁定（2026-12-02）
Ownerは推奨案によるM20正式発出と成果物格納を承認した。M20名称は「共通経済財政シミュレーション固定開発基準整備」。F/SQ/N3の2026-11-30固定基準を開発用再現基準として限定採用する。政策採用、全国推計妥当性、公開承認、既存M19–25 HOLD対象の受入・再開・クローズではない。完了基準は正式格納・原本同一性・固定依存保持・正式格納版再現実行。最後の実行は後続Colabと兼ね、未実施ならM20完了としない。RP-023/M19–25既存HOLD対象、RP-024 PENDINGを維持。

## 固定根拠
- 基準 cd441e1c24d79ebd0ea9eb718081bf201deeed68 / handoff/chatgpt-baseline-consolidation-20261130/
- Work採用範囲調査 9205ad87ffa4640c8a5f47ff018fba8d8fae68c1 / handoff/chatgpt-baseline-milestone-adoption-scope-20261202/Report.md
- Claude限定レビュー 7e14fefc2aa42401a4458a8e52685dae175a2a6e / handoff/claude-baseline-milestone-adoption-review-20261202/Report.md
- 現状調査 34a4eb5e6d258c8239e941441b22bdad2ba1b1c7 / handoff/chatgpt-m19-rp023-close-preparation-20261202/Report.md
- 第二次Milestone宣言 76ae73efbbb821f40b25dd639f7aa8ca12f76cc1 / handoff/SPE_Second_Milestone_Declaration_20261114.md
- mainの現行docs/Workflow.md、DecisionLog.md、SPE_Documentation_Standard.mdを確認。

## 実行
1. A1: M20限定定義・範囲・完了基準・HOLD境界を裁定記録に反映する案を作成。既存定義との衝突があれば該当部分のみ停止。
2. A2: 注釈付き保持タグ m20-baseline-20261130-source → cd441e1c24d79ebd0ea9eb718081bf201deeed68、m20-baseline-20261130-claude-deps → b1ef97216018c737e7675a9dced5b474ea457504。既存refを上書きしない。41固定Commitの到達性を確認。タグ保護は利用可能な権限・設定を確認し、未設定なら明示。既存handoff履歴維持。
3. main:engine/baselines/f-sq-n3-20261130/ への配置候補を実際に生成する。直下 Run.py, GitRead.py, Stages.json, requirements.txt、運用README.md。evidence/ に元README.md, Dependencies.json, Validation.json, Manifest.json, Custody.json, Report.md, References.md, Replayed_Main_Annual.csv。固定12原本は実バイト不変。新規運用READMEのみ文書標準に従う。証拠原本は来歴保持のためヘッダ改変しない。
4. A3/A4: READMEのbaseline/$d誤記、11月30日題名、旧対象外表記、保持タグ取得手順、使い捨てclone・worktree副作用、Python実績・requirements、旧Manifest/Custodyの来歴を明記。3c77eafc2073fdaba4c129164817d2f57c9421b9 のN3医療DRAFTが4段で実行されるが政策的・数理的正式採用ではないことを明記。D1–D6/V1–2/X1–2、未校正、条件付き債務、Colab固有実行NOT_VERIFIEDを維持。
5. 既存339件照合・11段121出力・Claude検算を範囲内で再利用。配置12原本の実バイト照合、入口初期化、保持refからの取得可能性、差分・Markdown・整合性を確認。全面再計算・全面再レビューは自動追加しない。
6. 正式Workflow §4/§5を維持。Ownerの今回の承認は採用方針・格納実行承認であり、未生成のgit diffをOwnerが確認済みとはしない。Gemini/Grok新規レビュー省略はWorkflow上の免除条件（運用上の不在・理由記録）を満たす場合に限る。不在を推定・捏造しない。既存レビューが条件を満たすか確認し、不足する場合は具体的な不足のみOwnerへ提示。Owner確認用の実際のdiff・Markdown確認結果・裁定記録案をhandoffに格納し、必要なOwner確認までmain反映を限定STOP。タグ作成も正式条件に抵触する場合は保留。準備作業は継続する。
7. 既存正式条件充足後に限り、承認範囲のmain格納・DecisionLog記録・保持タグ作成を実施。履歴全体merge禁止。固定版から13原本を事後取得して実バイトSHA-256・サイズ照合、ref取得経路を確認。正式格納版Colab実行は後続に引渡し、未実施と明示。

## 引渡し
work/chatgpt-handoff / handoff/chatgpt-m20-formal-baseline-adoption-20261202/ に実配置候補（必要な場合）、裁定記録案、実差分、Report.mdを個別格納。固定Commit・取得リンク・SHA-256・サイズ・保全状態を報告。正式格納未達なら未完了と明記。GitHub書込み権限がない場合は具体的制約と実成果を引渡す。ZIP禁止。既存原本・モデル・他の正式状態を変更しない。新規Finding Close、Freeze、HOLD解除は禁止。
