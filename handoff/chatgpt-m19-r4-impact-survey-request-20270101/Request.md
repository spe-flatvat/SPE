# SPE M-19／R4｜M-25・Engine v7.5開発影響予備調査

Status: OWNER-AUTHORIZED / READ-ONLY SURVEY / NO M-19 RESUMPTION
担当：ChatGPT Work
発出日：2027-01-01

## 目的
M-19のR4開発に関する既存仕様・政策・成果・HOLD境界を自己回収し、現行Engine v7.0からM-25/v7.5への開発に際し、R4固有要求を先行考慮する必要があるかを判定する。Owner認識の旧名称 Reboot 4lines と現行名称の変遷・承認根拠も調査する。R4実装再開や政策変更は目的外。

## 固定基準
- 正式main：bdb363baed96ac89460c617f09e8b5736f8c27fc
- 正式Engine v7.0：d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74 / engine/m24_v7_candidate/
- M-25発出：bed75dea7b8849b0967aca5aa4a25c77a68d4aa2 / handoff/chatgpt-m25-issuance-20270101/Owner_Ruling_Receipt.md
- M-25a依頼：fd65b7b1084c3059595086bd203d22d1a154e8c0 / handoff/chatgpt-m25a-claude-request-20270101/Request.md
- RP-024完了：f4eb3e626843c52e4d10ce8ad74fe2bd75f5506a
M-19/R4の旧固定成果・Owner裁定・正式仕様は管理文書、Git履歴、既存handoffから自己回収し、根拠Commitとパスを特定する。DRAFTと正式採用を区別する。

## 調査事項
1. R4の名称・略称・定義の変遷。Reboot 4linesの表記、変更前後、最初に確認できる変更Commit、変更理由、Owner承認の有無を証拠付きで整理。承認が見つからない場合は未確認とし、無断変更と断定しない。
2. M-19の実際の目的、R4との関係、到達点、未実装・未接続、HOLD範囲、依存する旧M19–25/RP-023規範を確認。新規M-25と旧系列を混同しない。
3. R4政策要求と現行v7.0の実装を対応付け、共通財政・税制・社会保障・家計・企業・銀行・対外・シナリオ機構等について、既存再利用可能、要拡張、未接続、判断不能を区別。政策本文とコードの根拠を示す。
4. M-25a以降への影響を、今すぐ考慮すべき共通設計事項、v7.5内で後から対応可能、v8分岐シナリオ段階まで延期可能、影響なし、証拠不足に分類する。R4のためだけの先行実装を要求しない。影響なしも根拠を示す。
5. M-25aの進行を妨げる具体的な依存がある場合のみ、該当範囲と最小対応を速やかに報告。全体停止や追加承認ゲートを自動設定しない。
6. R4再開時の必要条件・既存成果再利用・残存課題を簡潔に整理。正式な名称変更、採番、政策採否、HOLD解除、RP-023 CloseはOwner裁定事項として分離する。

## 成果
Report.md（結論先頭、名称変遷、M-19状態、影響判定、推奨）、Impact_Matrix.md（要求・現行実装・影響区分・根拠固定参照・最小対応）、必要に応じEvidence.md。既存文書を複製せず固定参照を利用。M-25の課題番号はClaude担当との衝突回避のため本調査で新規確定せず、候補として提示する。
成果を work/chatgpt-handoff の handoff/chatgpt-m19-r4-impact-survey-20270101/ に個別Markdown原本で格納。ZIP不可。サイズ・実バイトSHA-256を記録し、固定Commitから再取得して照合。固定Commit、成果リンク、未確認事項、照合結果を報告する。

## 境界
調査対象は読み取り限定。成果文書の指定handoff格納のみ書込み承認。main、正式Engine、公開版、政策本文、既存管理文書、DecisionLog、Finding、Freeze、Canonicalを変更しない。M-19/R4実装・再計算・HOLD解除、RP-023正式Closeは承認しない。M-25aは独立継続。追加開始承認不要。取得不能範囲は明記し、可能な調査を継続。1月4日を開発目安とするM-25への早期情報提供を優先する。
