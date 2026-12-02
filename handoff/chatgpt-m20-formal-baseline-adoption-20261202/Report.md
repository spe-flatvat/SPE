# SPE｜M20 正式格納候補・Workflow確認

**Version:** 1.0  
**Status:** Review  
**Last Updated:** 2026-12-02  
**Updated By:** Project Owner（文書所有者。作成担当 ChatGPT Work）

## 結果

M20「共通経済財政シミュレーション固定開発基準整備」の正式発出・格納実行承認を、固定依頼書とOwnerレシートで確認した。mainの `5804388482864af08204ba0d0e76a46206dacdbd` を起点に、実配置候補13件とDecisionLog裁定案1件を作成した。正式格納・DecisionLog反映・保持タグ作成は既存Workflow条件の確認まで限定STOP。M20完了判定に必要な正式格納版再現は後続Colab。

- [Main.diff](Main.diff) は候補をmainへ配置した場合の実差分（14パス）。証拠ファイル8件は適用可能なGit binary patchとして収録し、同じ内容を [配置候補](Candidate/engine/baselines/f-sq-n3-20261130/) から直接閲覧できる。
- [DecisionLog.diff](DecisionLog.diff) と [裁定記録案の全文](Candidate/docs/DecisionLog.md) はDL-013候補。Owner承認の効力・完了条件・HOLD境界と、固定依頼書 `bfa823ab4666b92bdf17a92f850798c9a4050c2d`、承認レシート `38dbc0de202f02e6bfab3a55901aba23b913d902` を紐付けた。既存mainのdocs/specificationsに衝突するM20定義は見つからず、HOLD内の既存作業は維持する。
- [運用README](Candidate/engine/baselines/f-sq-n3-20261130/README.md) は11月30日題名、旧変数と旧対象範囲の訂正、タグ取得、使い捨てclone・worktree、Python、元証拠の来歴を含む。N3医療DRAFTを実行する4段と、DRAFTの独立した採否境界を明示した。D1–D6／V1–V2／X1–X2、未校正、条件付き債務、Colab固有実行NOT_VERIFIEDを維持する。

## A2 固定履歴

| 注釈付きタグ予定名 | タグ先 | 到達する固定依存 |
| --- | --- | ---: |
| m20-baseline-20261130-source | cd441e1c24d79ebd0ea9eb718081bf201deeed68 | 39 |
| m20-baseline-20261130-claude-deps | b1ef97216018c737e7675a9dced5b474ea457504 | 残り2 |

現行タグは上記の2名とも該当なし。実タグの作成を正式条件まで保留する。タグ保護ルールの適用は未確認。保持タグ2件の候補から41コミットへの到達性、および既存ブランチと固定SHA経由の取得は確認済み。正式発行後は新規cloneからタグをfetchし、注釈付きタグ型・peeled commit・41件到達性を確認する。履歴のmergeは不要。

## 検証

候補12原本を固定 `cd441e1c` のGit blobと実バイト照合。運用READMEのヘッダ、コードフェンス、ローカル参照、シェル構文を確認し、差分チェックとmainへのパッチ適用可否を確認した。候補の初期化でGitRead shimと11段設定読取を確認した。依存339件、11段・121出力の一致とClaude検算は既存の固定版の証拠を再利用した。正式格納版の全段実行は後続Colabへ引き渡す。

## 正式格納に残るOwner確認

1. Workflow §5に沿い [Main.diff](Main.diff) を確認し、Markdown・文書整合性を含め正式反映に進める旨を示す。現在の固定承認レシートは、この具体的な差分の確認を証明するものではない。
2. Workflow §3–4に沿い、正式レビュー対象のSnapshotを確認し、適用するレビュー記録を確定する。Work採用範囲調査とClaude限定レビュー `7e14fefc2aa42401a4458a8e52685dae175a2a6e` は技術判断に再利用できる。いずれも生成前の配置候補を対象としており、完成差分についての既存正式レビュー充足を確認できない。Gemini・Grokは同一対象のレビュー、または運用上不在の場合のOwner免除と理由記録が未確認。追加は既存条件上不足する範囲に限る。

条件充足後、保持タグ2件を作成し、指定mainへ14パスだけ反映する。正式格納固定版の13件とDecisionLogを事後取得・照合し、保持タグ取得も確認する。M19–25既存HOLD、RP-023 HOLD、RP-024 PENDINGを維持する。
