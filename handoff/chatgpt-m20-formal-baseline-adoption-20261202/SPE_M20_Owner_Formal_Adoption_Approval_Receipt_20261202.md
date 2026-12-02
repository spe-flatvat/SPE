# SPE｜M20 正式格納差分確認・Owner裁定レシート

**Version:** 1.0
**Status:** OWNER-APPROVED / LIMITED FORMAL BASELINE ADOPTION / HANDOFF
**承認日:** 2026-12-02 (JST, UTC+09:00)
**記録担当:** ChatGPT（Owner承認発言の記録）

## 承認原文

Ownerは直前に提示されたOD-M20-01〜05の一括承認案に対し、以下のとおり回答した。

> 承認します。

続けて、承認内容と承認日付（JST）を明記したレシートのhandoffブランチへの格納を指示した。Workへの正式反映依頼はOwnerが格納確認後に行う。

## 固定対象

Repository: spe-flatvat/SPE
Branch: work/chatgpt-handoff
正式反映候補Commit: 8641866a9012ed76ba093542a41b0cc4a2e6009c
反映前main: 5804388482864af08204ba0d0e76a46206dacdbd

- [Main.diff](https://github.com/spe-flatvat/SPE/blob/8641866a9012ed76ba093542a41b0cc4a2e6009c/handoff/chatgpt-m20-formal-baseline-adoption-20261202/Main.diff)
- [DecisionLog.diff](https://github.com/spe-flatvat/SPE/blob/8641866a9012ed76ba093542a41b0cc4a2e6009c/handoff/chatgpt-m20-formal-baseline-adoption-20261202/DecisionLog.diff)
- [運用README](https://github.com/spe-flatvat/SPE/blob/8641866a9012ed76ba093542a41b0cc4a2e6009c/handoff/chatgpt-m20-formal-baseline-adoption-20261202/Candidate/engine/baselines/f-sq-n3-20261130/README.md)
- [Work報告](https://github.com/spe-flatvat/SPE/blob/8641866a9012ed76ba093542a41b0cc4a2e6009c/handoff/chatgpt-m20-formal-baseline-adoption-20261202/Report.md)
- [先行Owner承認レシート](https://github.com/spe-flatvat/SPE/blob/38dbc0de202f02e6bfab3a55901aba23b913d902/handoff/chatgpt-m20-formal-baseline-adoption-request-20261202/SPE_M20_Owner_Approval_Receipt_20261202.md)

## 承認内容

| ID | 裁定 | 内容 |
|---|---|---|
| OD-M20-01 | APPROVED | 固定候補 8641866a9012ed76ba093542a41b0cc4a2e6009c を正式反映対象として確定 |
| OD-M20-02 | APPROVED | Main.diffの14パス変更（固定12原本＋運用READMEの13件追加、DecisionLog変更1件）を承認。格納先 engine/baselines/f-sq-n3-20261130/ |
| OD-M20-03 | APPROVED | DecisionLogへのDL-013正式裁定記録 |
| OD-M20-04 | APPROVED | 指定注釈付き保持タグ2件の発行 |
| OD-M20-05 | APPROVED | 既存Work検証、Claude独立検算・格納前限定レビューを採用し、今回のM20限定採用に新規4AIレビューを要求しない |

保持タグ：
- m20-baseline-20261130-source → cd441e1c24d79ebd0ea9eb718081bf201deeed68
- m20-baseline-20261130-claude-deps → b1ef97216018c737e7675a9dced5b474ea457504

OD-M20-05は今回限定のOwner裁定であり、既存Workflowの恒久変更でも、運用上不在を理由とする免除でもない。既存規定との関係はこの裁定として明示する。規定に既存の例外が明文化されているとの確認は行っていない。

## 実行範囲・境界

Workへの後続依頼により、承認対象のmain正式格納、DL-013反映、保持タグ発行、事後取得・原本同一性確認・保全を行う。正式格納版の全11段再現実行は後続Colabで実施し、未実施の間はM20完了としない。

既存M19–25 HOLD対象、RP-023 HOLD、RP-024 PENDING、既存留保事項を維持する。政策正式採用、全国推計妥当性承認、公開承認、既存HOLD対象のAcceptance・Closeは対象外。

本レシートはOwnerの一括承認を記録するものであり、Ownerが全原本を個別に実バイト検証したとの申告ではない。承認時刻の分秒は記録しない。本レシートの格納自体はmain反映、タグ発行、正式格納完了を意味しない。
