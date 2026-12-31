# SPE RP-024｜Version 1.0（初夢版）最終公開資材完成・Work引継ぎ依頼書

Status: Owner発出待ち／既存承認範囲の継続
日付: 2026-12-31 JST
Repository: spe-flatvat/SPE
Branch: work/chatgpt-handoff

## 1. 目的・固定参照
先行成果を再利用し、実際に閲覧・利用できる最終公開資材を完成させ、4AI公開品質査読へ引き渡す。追加開始承認は不要（Ownerによる本依頼の発出をもって継続）。
- 正式main: d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74 / engine/m24_v7_candidate/
- Owner格納完了レシート: https://github.com/spe-flatvat/SPE/blob/2ddf1e6ad587e7333b620993155012ef0c1bc5e6/handoff/chatgpt-v7-main-install-owner-receipt-20261231/Owner_Ruling_Receipt.md
- 最終公開接続資料: https://github.com/spe-flatvat/SPE/tree/fe09cb5fd21de88af6df832cdb941cc21f6db590/handoff/chatgpt-v7-main-install-finalization-20261231/
- 先行公開資材: https://github.com/spe-flatvat/SPE/tree/5a4585d37ebcb6ed24bf12a2f7b9c4327bff06a6/handoff/rp024-v1-final-publication-20261231/
- 旧公開資材（欠落内容回収用）: 2ddf1e6ad587e7333b620993155012ef0c1bc5e6 / handoff/rp024-v1-publication-candidates-20261227/
- 中級・上級は並行Business Workの最新固定納品をhandoffから自己回収し、正式v7.0との対応を確認。未納なら他作業を先行し、未接続を明示する。

## 2. 引継ぎ状態
先行担当は正式比較JSとComparison.jsonの6ケース×30年×4指標720値一致、固定納品後の比較JS文字列・Git blob一致を確認済み。全件実バイトSHA-256は未完了。初級HTMLの実ブラウザ動作、全公開文書の整合、モバイル、リンクは未確認。中級・上級は旧版誤実行防止のため一時案内に置換済み。詳細数値表は旧版を除去したが正式版表未挿入。一部文書は旧原本のまま。先行担当の申告を受領側の自己検証と混同しない。既存PASSの無意味な再試験は不要。

## 3. 実作業
1. 正式6ケース（SQ/F/N3 × 非労働成長率0%/−0.5%、複合リスク、対日支払50%、R100）の固定結果を使用し、初級HTML・詳細比較表・関連説明を完成。欠損をゼロにしない。旧30ケースの数値・選択肢・検証記述を正式版と混在させない。政策本文の制度設計は変更しない。旧版から削除された有効な実装範囲・留保・裁定リンクは正式資料と照合して必要分を復元。
2. 公開名称 Version 1.0（初夢版）、Engine v7.0、第1グラフ実質GDP、第2グラフ実質家計可処分所得、初期値0%、−0.5%切替、Last Updated 2026-12-31。公開候補・正式公開承認前等の暫定表記を公開用資材から削除。READ/COMPARE/SIMULATE、ヘッダー、戻る導線、GitHub直接リンクの明示、モバイル横溢れ、略称を横断修正。既存デザインを尊重。
3. N3純発行ゼロは必達制約でなく政策目標。−0.5%の2053〜2055年度未達を維持・開示。F還付未実行の該当条件、政府債務増加、実質消費比較の物価指数依存、海外外貨600兆円の未較正仮定を正式資料から正確に記載。実質家計可処分所得の発生主義定義、price_level、2026年度基準、初期指数600/580を明示。就業者負担軽減支援金の個別識別不能という既存Owner裁定・注記を維持（dda7906e64155a5289cf81c9be350ca6a40d515e / handoff/chatgpt-m24-employment-support-owner-ruling-20261229/Owner_Ruling_Receipt.md）。政策効果保証・順位付けをしない。
4. Business Workの中級Pyodide・上級Python/Colab/Notebookを固定納品から組込み、一時案内を置換。依存・固定参照・相対パス・実行入口・利用案内・既存検証範囲を確認。既存実計算PASSを再利用し、今回エンジン再計算はしない。Colab実機未確認等は明示。未納や技術制約は対象部分のみ保留。
5. ローカルHTTPで初級の両成長条件・両グラフ・数値・操作・ナビ・リンク・モバイル幅を可能な限り実ブラウザ確認。静的検査と実動作を区別。正式公開資材全体の旧版参照・欠落・不整合を修正する。

## 4. 納品
work/chatgpt-handoff の handoff/rp024-v1-final-publication-20261231/ に完成資材を格納。最新HEADを確認し他担当成果を保持、force push禁止。個別原本、ZIP禁止。固定Commitから再取得し実バイトSHA-256・サイズを納品原本と全件照合。原本索引、取得経路、欠落・不一致件数、検証範囲、Owner向けTermux隔離展開・HTTP確認手順、4AI査読対象一覧（固定URL）を簡潔に添付。部分納品の場合は未完了範囲を明記し、最終確定やCUSTODY PASSを誤宣言しない。全件完了後はOwnerへ報告し停止。

## 5. 禁止・境界
エンジン修正、新規研究、再計算、正式公開、main書込み、既存M24/RP-024管理文書追記、Acceptance再裁定、Finding Close、DecisionLog更新、Freeze、Canonical化、RP-024 Close、HOLD解除は禁止。RP-023/旧M19–25 HOLD、RP-024 PENDING、M24 COMPLETEDを維持。追加の計画書やレビューを実成果の代替にしない。4AI査読の発出・正式公開はOwner別途裁定。
