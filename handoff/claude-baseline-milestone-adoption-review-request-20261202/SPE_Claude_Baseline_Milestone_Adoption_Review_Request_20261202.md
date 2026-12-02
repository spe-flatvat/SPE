# SPE｜11月30日基準成果 正式M20先行格納前・限定独立レビュー
発出日：2026-12-02
訂正版：M20指定反映。旧固定版 ec1b0d4eac135d6c1760486b7f7ac3ace5032302 に代わる発出対象。
Status：Owner発出後 OWNER-AUTHORIZED / LIMITED PRE-ADOPTION REVIEW / NO FORMAL ADOPTION
Repository：spe-flatvat/SPE

## 1. 目的
Claudeの既存独立検算を再利用し、F／SQ／N3固定開発基準の正式格納候補について、採用範囲・HOLD分離・固定依存保持・既存検算継承の適切性を独立評価する。正式採用判断に必要な問題の有無と最小限の補完事項をOwnerへ提示する。新規全面検算ではない。

## 2. 固定資料
主対象（Work採用範囲調査、特に§§1–7と付録）：
https://github.com/spe-flatvat/SPE/blob/9205ad87ffa4640c8a5f47ff018fba8d8fae68c1/handoff/chatgpt-baseline-milestone-adoption-scope-20261202/Report.md
報告サイズ47104 bytes、SHA-256 3b316ffae8026ea5cdd724b96d2979371a455ace7754677a46ae9307009a9b79（Work報告）。
固定基準：
https://github.com/spe-flatvat/SPE/tree/cd441e1c24d79ebd0ea9eb718081bf201deeed68/handoff/chatgpt-baseline-consolidation-20261130/
現状調査：
https://github.com/spe-flatvat/SPE/blob/34a4eb5e6d258c8239e941441b22bdad2ba1b1c7/handoff/chatgpt-m19-rp023-close-preparation-20261202/Report.md
第二次Milestone宣言：
https://github.com/spe-flatvat/SPE/blob/76ae73efbbb821f40b25dd639f7aa8ca12f76cc1/handoff/SPE_Second_Milestone_Declaration_20261114.md
正式規範：調査時main 5804388482864af08204ba0d0e76a46206dacdbd の docs/Workflow.md、docs/DecisionLog.md、docs/SPE_Documentation_Standard.md。現行有効条件を確認し、宣言が既存承認条件を変更しないことに留意。
既存成果・検算参照（固定Commit）：
- 統合比較 235d6e78e4c57d5335a26d8abe0da9429b3462a8
- Claude共通指標検算 da79ab621de27a1a2df8dd3edf050e4f02fac63a
- Claude統合比較検算 120e823254818624f2813f6be983af12e5d84f88
- Claude HTML検算 f864780f7ba49f56f62f68adb8428de9188ae8c9
- Colab成果 d771c5749234010cf9a4da13d4fa2d1945fc7eb0
- Claude Colab検算 b1ef97216018c737e7675a9dced5b474ea457504
必要資料は固定版から自己回収し、既存自己検証と他担当報告を区別する。

## 3. 採用候補（未承認）
main:engine/baselines/f-sq-n3-20261130/ に固定12原本＋新規運用READMEを抽出格納。Owner指定により正式格納のMilestoneはM20とする。M番号留保案は撤回。上記パスはWork第一案であり、M20の正式定義・既存格納構成との整合を確認し、必要なら具体的な代替パスを提示する。M20への限定格納と既存M19–25 HOLD対象の受入・クローズを区別する。M20指定自体はHOLD解除・正式採用承認ではない。
直下：Run.py、GitRead.py、Stages.json、requirements.txt、運用README.md。
evidence/：元README.md、Dependencies.json、Validation.json、Manifest.json、Custody.json、Report.md、References.md、Replayed_Main_Annual.csv。元12原本は変更せず、運用READMEのみ移設パス・変数誤記・固定履歴取得手順等を訂正する案。既存資産置換・履歴全体mergeはしない。
固定依存41 Commit・339原本、4 worktree。Workの全339件実バイト照合・4 checkout・移設入口初期化の実績を利用する。移設後全11段は未実行。主履歴39件とClaude側履歴外2件（3c77eafc2073fdaba4c129164817d2f57c9421b9 のN3医療DRAFT実行入力、da79ab621de27a1a2df8dd3edf050e4f02fac63a の検算JSON）を取得可能なrefで保持する案。DRAFT参照とDRAFT自体の正式採用を区別する。

## 4. 限定レビュー項目
1. §3の採用対象・配置・証拠来歴保持が固定開発基準として十分か。実行入口と証拠の役割、運用READMEの訂正範囲を確認。まだ実在しない移設後原本を検証済みとしない。
2. Work報告の実行依存・固定worktree・推移参照を確認し、HOLD対象資産への実質的依存や正式採用の波及がないか評価。必要な箇所のみコード・依存索引を確認する。checkoutへの同居と実行依存を区別。
3. 41 Commit・339原本・4 worktreeの保持案、履歴外2件の取得経路、ブランチ削除・履歴書換え時のリスク、main単独cloneでは不足する点を評価。全件再照合は原則不要。
4. Claude自身の既存検算を固定版・条件・対象ごとに再利用できる範囲と、移設後にのみ確認できる範囲を明示。既存11段121件一致はWork実績。Colab数値一致とColab固有実行NOT_VERIFIEDを混同しない。
5. D1–D6、V1/V2、X1/X2、N3課税基盤未校正、条件付き債務、固定アンカー、非採用枝等の留保が採用資格と矛盾しないか。政策正式採用、全国推計妥当性、公開承認、第二期必達目標の全面達成とは区別。
6. 第二次Milestone宣言と既存Workflowに照らし、採用範囲・M20指定と正式定義の整合・格納先・履歴保持のOwner裁定案を評価。正式格納を妨げる事項と後続改善を分離。格納後はWorkの原本同一性・取得経路確認、次回正式版Colab実行を基本とする案の妥当性を評価。追加検算は具体的な差異・変更・不足に限定する。

## 5. 成果・引渡し
簡潔なMarkdown報告書1原本を基本とする。結論（採用推奨／条件付き推奨／要修正／判断留保等）、根拠固定版・確認範囲、既存検算継承可否、採用阻害事項と後続改善、Owner裁定への意見を記載。実際の独立確認と既存証拠再利用を区別する。主対象報告書は自ら実バイトSHA-256・サイズを照合し、必要な他原本の取得・照合状態を記録。取得不能は影響範囲を限定し可能部分を継続。
成果格納先：work/claude-handoff / handoff/claude-baseline-milestone-adoption-review-20261202/Report.md
固定Commitから事後取得し提出原本と実バイトSHA-256・サイズを照合、最終固定Commit・取得リンク・保全結果を報告。必要な場合のみ補助証跡を個別格納。ZIP禁止。

## 6. 境界
Owner発出後は追加開始承認を待たずレビュー・成果引渡しまで実施。11段全面再実行、339件全面再照合、経済財政全面再検算、4AI再レビュー、新規管理ゲートは要求しない。具体的問題があれば必要最小限の確認を行い理由を記録。正式採用、main書込み、対象原本修正、M20の正式状態変更・新規M番号割当、DecisionLog更新、Finding Close、Acceptance、Freeze、Canonical化、HOLD解除は対象外。書込みは指定Claude成果先のみ。M19–25／RP-023 HOLD、RP-024 PENDING、既存正式承認条件を維持。
