# SPE RP-024｜初夢版 README・公開トップページ Owner裁定レシート

**Status：OWNER DECISION CONFIRMED / PUBLICATION NOT AUTHORIZED**  
**裁定記録日時：2026-12-27 16:18:46 JST**  
**Repository：** `spe-flatvat/SPE`  
**格納先Branch：** `work/chatgpt-handoff`  
**対象：** 初夢版 README（`README.md`）・公開トップ（`public/index.html`）・公開導線

## 1. Owner承認の記録

Ownerは、2026-12-27にChatGPTが提示した初夢版README・公開トップページ改訂案の「Owner裁定を求めたい事項」6件を承認した。また、当該導線は既にOwnerから提案されていた内容である旨を確認した。以下の採番は本レシート内の識別に限り、既存裁定・工程番号を変更しない。

| ID | 承認内容 |
|---|---|
| 01 | トップページの構成をREAD・COMPARE・SIMULATEの3導線とする。 |
| 02 | 既存本文を原則維持し、必要な箇所のみ更新する。 |
| 03 | README.mdとpublic/index.htmlは本文共通を基本とし、導線の表現を利用者に応じて個別最適化する。 |
| 04 | 公開前の未接続機能は準備中と明示し、実在しないリンクを設けない。 |
| 05 | 「初夢版」は公開版の名称として控えめに表示する。 |
| 06 | 開発史の追加は今回見送る。 |

## 2. 追加Owner指示：SIMULATE案内文書2件

Ownerは上記裁定に伴い、SIMULATEの案内を中級・実計算型と上級・原本利用型の2件として整備する想定を示した。

| ID | 文書・導線 | Owner裁定・条件 |
|---|---|---|
| 07 | SIMULATE｜中級・実計算型 案内ページ | 案内ページを設ける。ただしPyodide実行ページそのものが案内を兼ねる構成も可。別個の案内HTMLを必須とはしない。 |
| 08 | SIMULATE｜上級・原本利用型 案内ページ | 計算原本を利用する利用者向けの案内を設ける。Owner提示の下記参考記事、特に「4. Pythonでの使い方：具体的なコード例」などを参考にする。 |

Owner提示参考資料：  
https://zenn.dev/daisuke_test/articles/8261d68dbda9f4?utm_source=chatgpt.com

参考記事のURLと章題はOwner提示内容として記録する。本レシートは記事の独立確認・転載許諾・API仕様の採用を示さない。

## 3. 導線と公開上の境界

- READ：政策本文等の閲覧。現行の施策一覧・関連文書を維持。
- COMPARE：計算済み結果の閲覧型比較環境へ、トップページから直接1クリックで到達できる構成。
- SIMULATE：中級・実計算型および上級・原本利用型の案内・入口。中級はPyodide実行ページが案内を兼ねてもよい。
- 既存のPyodide固定依頼書の公開候補整備と整合させ、実測時間・通信量・端末負荷・対応環境・モデル制約・標準と改変の区別・未収束／STOP・固定原本と再現手順について、公開版で確認できる範囲を案内する。案内の閲覧だけで重い計算資産を読み込まない構成を維持する。
- 実装・検証中の機能、未確定リンク、最終公開候補エンジンの対象施策は確定済みとして表示しない。正式公開は別途Owner判断による。

## 4. 参照固定原本

| 資料 | 固定Commit／Path |
|---|---|
| 現行README | `2d168a8bc17e6879d3fa1614e0159568514729c6` / `README.md` |
| 現行公開トップ | 同Commit / `public/index.html` |
| 現行施策比較 | 同Commit / `docs/PolicyComparison.md` |
| Pyodide公開候補整備依頼書 | `8418241aaba06a1f710708878219e51ec715299a` / `handoff/chatgpt-pyodide-release-preparation-request-20261227/Request.md` |
| 先行Pyodide UI | `bc26025c94cb5f920be7035ea8039e733aac231f` |
| 可変入力Pyodide納品 | `b4fb4d983aa7d995974fdb2c188cae6b2ae1ebaa` |

## 5. 承認・実施状態

- Owner裁定：上記6件承認、追加案内文書2件の条件を記録。
- 本レシートの発行・新規handoff格納：Ownerから指示あり。
- README／index.html改訂、案内文書2件の生成・接続・公開：本レシート発行時点では未実施。中級案内文書はPyodide実行ページとの兼用可。
- RP-024 PENDING、RP-023／旧M19–25 HOLD、R4保留を維持する。
- 本裁定はmain変更・正式Acceptance・Finding Close・Freeze・Canonical化・HOLD解除・正式公開を含まない。
- 本レシートの裁定記録日時はOwner承認メッセージを受領した後にJSTで取得した記録時刻であり、チャット送信時刻そのものを取得したものではない。
- 固定格納Commitと事後取得照合の結果は発行後に別途報告する。
