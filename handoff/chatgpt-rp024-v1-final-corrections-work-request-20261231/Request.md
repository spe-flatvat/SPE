# SPE RP-024｜Version 1.0（初夢版）4AI査読反映・最終公開資材確定 Work継続依頼

Status: OWNER-AUTHORIZED / FINAL PUBLICATION CORRECTIONS / CONTINUATION
Repository: spe-flatvat/SPE
Branch: work/chatgpt-handoff
発出日: 2026-12-31 JST

## 固定入力・権限
Owner裁定固定Commit da368bc0af529540bc3cbb480c2322c018fbb1d5
https://github.com/spe-flatvat/SPE/blob/da368bc0af529540bc3cbb480c2322c018fbb1d5/handoff/chatgpt-rp024-v1-publication-review-owner-ruling-20261231/Owner_Ruling_Receipt.md
固定修正対象 2f7551d2ac3fd8b29ab56810924403e186d971ef
https://github.com/spe-flatvat/SPE/tree/2f7551d2ac3fd8b29ab56810924403e186d971ef/handoff/rp024-v1-final-publication-20261231/
Claude査読 9e70a3f8dfdca4b406026fb9919afbf6b4abbaef
https://github.com/spe-flatvat/SPE/tree/9e70a3f8dfdca4b406026fb9919afbf6b4abbaef/handoff/claude-rp024-v1-publication-review-20261231/
正式Engine main d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74
正式計算成果 41f11002c4629b8753d29b519f4144f3f080845a
公開接続 fe09cb5fd21de88af6df832cdb941cc21f6db590
Owner裁定原本を優先し、既存承認を継続する。追加開始承認不要。

## 実作業（裁定12項目）
1. Claude B-1のCSS修正を基本にスマホ数値表の数字分断を解消。
2. SQ・N3の食料品時限減税の計算反映とF本文の法令説明を修正。既存M23固定証拠（54ac96cfで始まる納品Commitを自己回収）で法令・適用期間・年度加重・F独自条件を確認し混同しない。
3. N3標準政策経路を維持し実際の税率経路を併記。20%到達は0%で2048年度、−0.5%で2050年度。
4. COMPARE単独で2027年台湾有事・2031年南海トラフの仮想条件と非予測を明示。
5. N3流動外貨600兆円未較正仮定、枯渇（0% 2052年度、−0.5% 2051年度）、結果依存性・未計上リスクを開示。
6. Fの50:50計画配分と実執行・繰延べを区別。2036〜2055年度累計（0%/−0.5%、兆円）：計画各28.93/29.40、還付0/6.15、追加償還6.01/13.47、還付繰延べ28.93/23.25、償還繰延べ22.92/15.93。固定原本と突合。
7. CommonRiskEventsの旧承認前表記と正式条件を修正。正式6ケースはCOMPOUNDのみ。旧開発記録と区別。
8. N3純発行ゼロは政策目標であり必達制約ではない旨を明記。
9. 中級Pyodide実計算型は初夢版公開対象外・公開後補完と入口・見出しを含め明示。拒否済み資材再送・回避禁止。独立調査固定717fa352eaf510f76fe626fa777cc69483e805dfは参考のみ。固定年次プレビューの追加統合は不要。
10. COMPARE単独で制度細目の未実装・近似、モデル限界、R100の意味、制度比較への導線を明示。
11. 正式6ケース（SQ/F/N3×2成長条件）とN/C3実計算対象外、R4構想を区別。
12. 2026年度計算起点とモデル固定価格・指数定義を区別。
1〜10は公開前必須、11〜12も同時修正。軽微な改善は容易なもののみ。政策思想・正式政策定義、既存就業者負担軽減支援金注記、上級固定Python環境・Colab未検証開示を維持。Markdown/HTML同期。Notebook参照Commit差は既存バイト同一確認を再利用。

## 引継ぎ状態・検証
先行担当は裁定原本、対象ディレクトリ一覧、COMPARE HTML、CommonRiskEvents.md、中級入口、Manifest、トップHTMLを読み取り確認したのみ。修正・書込みは未実施。先行44点固定納品を基礎にする。Claudeの360値一致・原本照合・ブラウザ描画確認を有効な既存成果として再利用し、全体再査読や再計算は不要。追記数値は固定計算原本と突合し出典・箇所を記録。変更箇所、390px幅の数値表（数字分断なし・横スクロール・ページ全体の横溢れ）、リンク、Markdown/HTML整合を確認。実ブラウザと静的検査を区別し、Android実機未確認なら明記。技術制約がある場合は範囲限定し可能な修正・納品を継続。

## 成果引渡し
更新公開資材一式、Manifest、SHA-256台帳、12項目修正対応報告、Owner向けTermux隔離展開・HTTP確認手順を work/chatgpt-handoff の handoff/rp024-v1-final-publication-revised-20261231/ に格納。固定Commitから再取得し全原本の実バイトSHA-256・サイズ照合、欠落不一致件数を報告。台帳自己参照は除外範囲を明示し別途照合。最新HEADを確認し他担当成果を保持、force push・ZIP禁止。OwnerがAndroid Chromeで確認できる実資材を引き渡す。未達は明示し、実成果の代わりに計画書を提出しない。今夜の公開準備を優先する。

## 禁止・停止
正式Engine v7.0・正式計算結果の変更、エンジン再計算・再Acceptance、4AI全体再査読、政策思想・正式政策定義変更、正式公開、main格納、Finding Close、RP-024 Close、HOLD解除は禁止。RP-024 PENDING、RP-023／旧M19–25 HOLDを維持。成果引渡し後Owner裁定待ちで停止。
