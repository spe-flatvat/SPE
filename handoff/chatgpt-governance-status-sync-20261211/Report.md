# SPE 管制文書同期・既存証跡回収報告

2026-12-11 JST｜main反映候補
依頼書 `36fa7206c86044af315ed81232b27ab3f2aaf8d3` ／ `handoff/chatgpt-governance-status-sync-request-20261211/Request.md`
固定main `cd7034983ebf857f7f1b343e87b9d16bdaaef4a0`（依頼書の調査起点と同一）

## 状態と固定証跡

| 対象・状態 | 固定Commit・原本パス | 根拠と確認限界 |
|---|---|---|
| RP-023 v0.3初期発出 | `f4939211f1ab5b5848d3aa5293078bb651e2028b` ／ `reviews/RP-023/v0.3_distribution_draft_20261106/`、[11/6発出指示原本](https://chatgpt.com/library?file_id=libfile_d9c0ad6620b08191a6ff71b79a8f51f5&account_id=personal) | Owner発出指示と受領READY後のレビュー許可を確認。固定配布側のDRAFT表記は作成当時の状態。 |
| RP-023 NR-01〜03 | `2d747d2b4162d11b915575ffc791607a37ef95df` ／ `reviews/RP-023/v0.3_distribution_draft_20261106/nr01_03_limited_revision_20261107/SPE_RP023_v03_NR01_NR03_Full_Integrated_Revision_DRAFT_20261107.md`、`062d892edbee7f68fc13c9dc8440283ae5c207f0` の同ディレクトリ配下 `distribution_packet/`、[11/7正式発出指示原本](https://chatgpt.com/library?file_id=libfile_dc8f62bf33488191a70b22a069e88030&account_id=personal) | Owner Gate 1・2の案Aとレビュー発出承認を確認。指示書作成時点で送達未確認。 |
| RP-023 E-01〜04 | [主対象 6b8406a](https://github.com/spe-flatvat/SPE/commit/6b8406a966a464de5b29199b4c12e0535e6ac827) と [Owner承認済みManifest 50ed7ee](https://github.com/spe-flatvat/SPE/commit/50ed7ee771b53365ca9db1e723207a77879913c6) は上記NR-01〜03ディレクトリ。 [4AI回答 036c943](https://github.com/spe-flatvat/SPE/tree/036c9435532c1f05fffc9de7acd0ed852b3e1d98/reviews/RP-023/E01_E04_4AI_Independent_Review_Responses_20261107)、[横断分析 4389951](https://github.com/spe-flatvat/SPE/tree/4389951293b5ff91bbfec58a613b30458e1fb544/reviews/RP-023/E01_E04_4AI_Cross_Review_20261107) | 既存会話検索で11/7 Owner発出指示を確認。4AI回答の受領・レビュー範囲には差がある。正式Acceptance・Finding Closeは未確認。独立した発出レシートと全送達原記録は未回収。 |
| M19／旧M19–25・RP-023 HOLD、RP-024 PENDING | [12/2 Owner指示 6679fd3](https://github.com/spe-flatvat/SPE/blob/6679fd34583275600b0720373938181449c7e8cf/handoff/chatgpt-m19-rp023-close-preparation-request-20261202/SPE_Work_M19_RP023_Close_Preparation_Request_20261202.md)、[既存調査報告 34a4eb5](https://github.com/spe-flatvat/SPE/blob/34a4eb5e6d258c8239e941441b22bdad2ba1b1c7/handoff/chatgpt-m19-rp023-close-preparation-20261202/Report.md)、[M19 PM引継ぎ 9944c16](https://github.com/spe-flatvat/SPE/tree/9944c165234ec9ba04bfedf46886eb19c2f1d15b/reviews/M19-25/M19_20261103_PM_handoff) | OD20-01は案件限定。Slice Aのfixture検証実績を維持。正式受入・Freezeは未確認。RP-024は台帳未登録。 |
| M20 承認・正式格納 | [DL-013参照承認 38dbc0d](https://github.com/spe-flatvat/SPE/blob/38dbc0de202f02e6bfab3a55901aba23b913d902/handoff/chatgpt-m20-formal-baseline-adoption-request-20261202/SPE_M20_Owner_Approval_Receipt_20261202.md)、[OD-M20-01〜05 9aa169c](https://github.com/spe-flatvat/SPE/blob/9aa169cd9aff572c93961cfcb79df7fbd36ce54f/handoff/chatgpt-m20-formal-baseline-adoption-20261202/SPE_M20_Owner_Formal_Adoption_Approval_Receipt_20261202.md)、[承認候補 8641866](https://github.com/spe-flatvat/SPE/tree/8641866a9012ed76ba093542a41b0cc4a2e6009c/handoff/chatgpt-m20-formal-baseline-adoption-20261202/Candidate)。実格納は固定mainの `engine/baselines/f-sq-n3-20261130/` と `docs/DecisionLog.md` DL-013 | 固定12原本と運用READMEを正式格納。保持タグは `m20-baseline-20261130-source` と `m20-baseline-20261130-claude-deps`。 |
| M20 COMPLETED | [12/2 Owner完了裁定 3d53c41](https://github.com/spe-flatvat/SPE/blob/3d53c415509dbc7f83cd3d907c50c15266c3f47f/handoff/chatgpt-m20-completion-20261202/SPE_M20_Owner_Completion_Receipt_20261202.md)、[最終Colab成果 fa0597b](https://github.com/spe-flatvat/SPE/tree/fa0597bae0ff61c2a6cef9c1e24c48af0f9b08ed/handoff/colab-m20-reproduction-20261202) の `Report.md` と `Execution.log`、[Claude限定独立検証 114596c](https://github.com/spe-flatvat/SPE/blob/114596c9c4179e4c86e746cd438e17023f03a501/handoff/claude-m20-formal-reproduction-verification-20261202/Report.md) | Owner原発言「M20完了します」。終了コード0、371.142秒。Claudeの134生成ファイル・121参照照合・339依存の一致は既存検証結果。実行の直接観測・環境証跡の一部・タグ保護は留保。Colab全原本の生成時同一性は未認定。 |
| M1〜M4 COMPLETED、M5〜M17既存完了履歴 | 固定mainの `specifications/ProjectStatus.md` と `specifications/RP-022.md` §§1・51、下表のGit履歴 | M5〜M17はRP-022が既存完了履歴を維持すると明記。Gitは実装到達点を示す。個別Owner原裁定と試験全件は未確認。 |
| M18 SUSPENDED | [RP-022 §51, af4e42a](https://github.com/spe-flatvat/SPE/blob/af4e42af1a66b22891301e70758e422b93cb2bb6/specifications/RP-022.md)、固定mainのDL-012、[R2, 57da218](https://github.com/spe-flatvat/SPE/blob/57da2184670f1f3df1277bbb913c1f7097d8d135/specifications/M18-R2_Regression_Acceptance.md)、[R3, eeaed66](https://github.com/spe-flatvat/SPE/blob/eeaed66303a9c2dbcde5e7afa3fc98e15d5e76a1/specifications/M18-R3_Static_Compatibility_Acceptance.md)、[後続格納コード e223892](https://github.com/spe-flatvat/SPE/blob/e2238922193107f204805d9f25d6ddd6f764eced/engine/m18_evaluate.py) | 後続格納コードのSHA-256はR3記載値と一致。R2/R3は限定受入。正式な実装再開・完了、評価器の実行時互換性は未確認。 |
| M20以降の追加精緻化・暫定公開準備 | [統合実行 B・C, 9b687e8](https://github.com/spe-flatvat/SPE/blob/9b687e8c56206df5f28eb7eb9b06651f74f46204/handoff/chatgpt-common-integrated-runner-20261211/Stage_B/Report.md)、[第二次宣言 76ae73e](https://github.com/spe-flatvat/SPE/blob/76ae73efbbb821f40b25dd639f7aa8ca12f76cc1/handoff/SPE_Second_Milestone_Declaration_20261114.md) | 固定基準の限定採用と追加開発は別の対象。暫定公開は準備段階。 |

## M5〜M17 実装到達点

| M | 固定Commit | 変更原本パス | Git履歴の記述 |
|---|---|---|---|
| M5 | [8edafab](https://github.com/spe-flatvat/SPE/commit/8edafabff636ac85cfe2311dd1ffff274e67a4dd) | `engine/m5_dry_run.py` | M5: complete provisional numeric dry run |
| M6 | [2b77c35](https://github.com/spe-flatvat/SPE/commit/2b77c358a7a363426f20b581a9abfc806ac9e798) | `engine/m6_multiyear.py` | M6: validate two-year state continuity |
| M7 | [0badde2](https://github.com/spe-flatvat/SPE/commit/0badde25304924adc161d71373f2b083765594b1) | `engine/m7_annual_runner.py` | M7: implement annual input runner |
| M8 | [f6fec8e](https://github.com/spe-flatvat/SPE/commit/f6fec8e399fb47affd6c5ba08dcd3f5fbe0c37d5) | `engine/m8_scenario_runner.py`, `scenarios/m8_baseline.json`, `scenarios/m8_test.json` | M8: implement external scenario inputs |
| M9 | [38bd0b7](https://github.com/spe-flatvat/SPE/commit/38bd0b71093d1f0ca5c62cfad310716540f85b4f) | `engine/m9_compare.py` | M9: implement multi-scenario comparison |
| M10 | [1358b1c](https://github.com/spe-flatvat/SPE/commit/1358b1c3060319ebae4e08257ee50b513d6b8c86) | `engine/m10_compare.py`, `engine/m10_results.py` | M10: implement structured results interface |
| M11 | [737713d](https://github.com/spe-flatvat/SPE/commit/737713dc5661ca74e3f0d66ff4e58ad8af79719d) | `engine/m11_batch.py`, `scenarios/m11_registry.json`, `scenarios/m11_test_copy.json` | M11: implement scenario registry and batch comparison |
| M12 | [1d8b8cf](https://github.com/spe-flatvat/SPE/commit/1d8b8cfc8ead9fb41b712dee6a4d7c67eaf6c505) | `engine/m11_batch.py`, `engine/m12_validate.py` | M12: add scenario validation and integrity checks |
| M13 | [814215a](https://github.com/spe-flatvat/SPE/commit/814215ac23dd027152614c77cb08c7403d75da6f) | `engine/m10_results.py`, `engine/m13_input_validate.py` | M13: add scenario input schema validation |
| M14 | [cb0dce3](https://github.com/spe-flatvat/SPE/commit/cb0dce3af970d321d0e6695712346a5947099249) | `engine/m14_wage_anchor.py` | M14: implement real median wage anchor interpolation |
| M15 | [2d1067b](https://github.com/spe-flatvat/SPE/commit/2d1067b3262533bf1afb5a2f26003bab1320e2e7) | `engine/m10_results.py`, `engine/m13_input_validate.py` | M15: integrate optional wage anchors into annual transitions |
| M16 | [0d018fd](https://github.com/spe-flatvat/SPE/commit/0d018fdef6ac1b9e475202d870d33189c0a56789) | `engine/m10_results.py`, `engine/m16_result_validate.py` | M16: add optional real median wage output schema and validation |
| M17 | [2ecf9ea](https://github.com/spe-flatvat/SPE/commit/2ecf9eac52e6cff4b861b043a4869456da8d199f) | `engine/m10_results.py`, `engine/m13_input_validate.py`, `engine/m17_gini_anchor.py`, `engine/m17_result_validate.py` | M17: add optional Gini anchor interpolation and output validation |

## 改訂原本とOwner裁定事項

| 原本 | 改訂内容 |
|---|---|
| `specifications/RPInventory.md` | v0.7候補。RP-001〜022の記載を維持し、RP-023のHOLDとレビュー証跡を追記。 |
| `specifications/ProjectStatus.md` | M1〜M20、RP-023／024、固定開発基準と追加開発の現在地を同期。 |
| `docs/ProjectRoadmap.md` | v6策定前の工程表を更新。第二次宣言に沿う開発・検証と暫定公開準備を記載。 |
| `docs/DocumentationIndex.md` | v5の歴史的位置を保持し、v6・RP台帳・管制文書・M20基準への相対リンクを整備。 |

Owner裁定事項は候補4件のmainへの正式反映。M20完了は既決。DL-013と固定基準READMEの再現予定表記は格納時点の記述として参照した。既存の `handoff/chatgpt-m20-completion-20261202/DecisionLog_Candidate.md` は完了追記の別候補として保管されている。mainの独立した総合Milestone台帳は確認できなかった。READMEは一般説明、M18-R2/R3文書は限定裁定の記録、第一次・第二次宣言はhandoffの方針原本として扱った。

GitHubから取得した全ブランチ・タグの到達履歴、main、handoff、レビュー原本、Project内の保存資料と既存会話を確認した。保存資料の発出指示は本文を確認した範囲であり、実バイト同一性や全送達は未検証。別個の発出レシートの未回収は不存在の認定を意味しない。過去の計算・レビューの再実行や既存PASSの再認定は行っていない。

固定mainに適用する差分は `Main.diff`。候補4原本・報告・差分の計6原本を `Manifest.csv` と `SHA256SUMS.txt` に収録した。
