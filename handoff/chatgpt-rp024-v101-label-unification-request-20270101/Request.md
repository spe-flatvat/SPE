# SPE RP-024｜Version 1.01 公開表記最終統一
Status: OWNER-AUTHORIZED / LIMITED LABEL CORRECTIONS
Repository: spe-flatvat/SPE
納品先: work/chatgpt-handoff
修正対象固定Commit: c0c9d23a16e0cad0ae726fc06cde7b1643316088
対象ディレクトリ: handoff/rp024-v101-final-ui-20270101/
main基底: beb6ec990dbaf051b4b4aa64d31455f7b952a48c

## Owner指示
1. 共通ナビゲーションを READ / COMPARE / SIMULATE / ADVANCED に統一。「上級」「上級SIMULATE」等の現行メニュー・リンク・トップカード表記を ADVANCED に変更。ページ見出しは「ADVANCED — 原本利用・再現検証」。対応Markdownも同期。説明文は利用目的に合わせ、既存URL、Notebook、Colab、Linux導線を維持。
2. 内容修正の有無にかかわらず、すべての現行公開HTMLページ、対応Markdown、READMEのリリース表記を Version: 1.01 / Last Updated: 2027-01-01 に統一。欠落ページにも付与。Engine v7.0維持。歴史的公開記録・固定原本・裁定記録・法令日付・計算年度等は変更しない。
3. 現行公開ページを全件走査し、旧版・旧更新日・旧ナビ表記の残存、表記欠落、リンク整合を確認。歴史的引用等の正当な例外は区別して報告。共通ナビ、Analytics、ライセンス維持。

## 実装・納品
既存固定納品を再利用し、表記修正に限定。正式計算値、Engine、固定ランナー、入力資産、実計算機能は変更しない。不要な再計算・再査読なし。既存PASS維持。
handoff/rp024-v101-label-unification-20270101/ に統合公開資材一式、更新Manifest/SHA256SUMS、変更・検証報告、Install.py、Main_Termux.mdを固定納品。インストーラの対象パス・台帳・main適用差分を更新し検証。固定Commitから全納品原本を再取得してサイズ・実バイトSHA-256照合。Termuxの対象worktree限定safe.directory対策を維持。既存作業ツリーを破壊しない。未確認範囲を明記。main書込み・正式公開・再Acceptance・RP-023／旧M19–25 HOLD解除は禁止。追加開始承認不要。拒否操作の再試行・迂回禁止。
