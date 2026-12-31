# RP-024｜Owner裁定12項目の修正・検証

| 項目 | 反映と確認 |
|---|---|
| 1 数値表 | Claude B-1の折り返し抑止を数値表に適用。390 CSS pxのヘッドレスChromiumで、0%・−0.5%の各210セルに分断なし。表領域324px、内容372px、横48px移動を実測。ページ幅390px。 |
| 2 食料品時限減税 | SQ・F・N3本文と施策比較のMarkdown／HTMLを更新。法定の2027年4月1日〜2029年3月31日と、モデルの1〜12月の月数加重を区別。固定M23一次資料確認記録と国税庁の説明に照合。正式6ケースの `Policy_Tax.csv`、2027〜2030年の `rate_food` でSQ・N3の2.75%、1%、6.25%および2030年以降の分岐、Fの2027〜2029年1%を確認。 |
| 3 N3税率経路 | N3本文と施策比較に標準政策経路と計算適用経路の表を掲載。COMPAREに20%到達年を掲載。両N3の `Policy_Tax.csv`、2030〜2055年の `rate_standard` を全年度照合。20%到達は0%で2048年度、−0.5%で2050年度。 |
| 4 仮想危機 | COMPARE単独で2027年度台湾有事、2031年度南海トラフ、発生・被害予測と異なる仮想条件を明記。固定 `NativeRisk.py` の `ONSET` と一致。 |
| 5 N3流動外貨 | N3本文、施策比較、COMPAREに未較正仮定・枯渇年・依存性・未計上の波及を明記。両N3の `ROW_Funding.csv` の `row_fx_cash_open` の初回値600兆円、`row_fx_cash_close` の初の実質ゼロを照合。0%は2052年度、−0.5%は2051年度（7.11e−15兆円の数値残差）。 |
| 6 F計画と執行 | 施策比較のMarkdown／HTMLに金額表、COMPAREに執行条件と表への導線。両F_LEDGERの `F_Rebate_Annual.csv` について2036〜2055年度の `planned_rebate`・`planned_repayment`・`rebate_cash_paid`・`repayment_paid` を合計し、2055年度末の `deferred_rebate_balance`・`deferred_repayment_balance` は期末値を照合。表示は兆円・小数第2位。 |
| 7 共通リスク | Markdown／HTMLで旧開発記録と今回の公開条件を分離。固定 `Representative.txt` 全6行で `COMPOUND` を確認。 |
| 8 N3純発行 | N3本文、施策比較、COMPAREで政策目標と計算上の必達制約を区別し、既存の未達の数値注記を維持。 |
| 9 中級 | README・公開トップ・中級入口に初夢版の公開対象外と公開後補完を表示。公開資材は案内ページのみ。 |
| 10 COMPARE | 未実装・近似とモデル限界、R100の意味、制度比較リンクを追記。R100は固定 `NativeSSBurden.py` と正式ケース設定に照合。 |
| 11 対象範囲 | COMPARE・共通リスクで正式6ケースとN／C3／R4の範囲を明記。 |
| 12 起点と価格 | COMPAREと施策比較に2026年度計算起点、指数1に相当するモデル固定価格、起点指数600÷580、発生主義実質所得を追記。`Annual.csv` の2026年度行と固定公開接続の定義を照合。 |

## 確認範囲

- 390 CSS px・ローカルHTTPで公開18 HTMLのページ横溢れとJS・HTTPエラーなしを確認。COMPAREの0%初期表示、−0.5%切替、両グラフ各3系列、表のスクロールを実測。Android Chrome実機はOwnerのTermux確認対象。
- 修正した説明・税率表・F執行表のMarkdown／HTMLを対応確認。ローカルHTMLからの相対リンクと主要資産を確認。比較JS・Notebook・上級ランナーのバイトを先行固定版と照合。Claudeの公開比較360値一致とNotebook参照版同一性を再利用。上級固定Python環境の通期実行、Colab全工程、公開サーバー配備は未確認。
- `Manifest.tsv` は成果物のサイズ・SHA-256を記録。台帳2点の自己参照を除外し、`SHA256SUMS.txt` は `Manifest.tsv` を含む。納品後の原本照合には台帳2点自身も含める。

## 固定出典

- [Owner裁定](https://github.com/spe-flatvat/SPE/blob/da368bc0af529540bc3cbb480c2322c018fbb1d5/handoff/chatgpt-rp024-v1-publication-review-owner-ruling-20261231/Owner_Ruling_Receipt.md)
- [M23法令・月数加重の固定証拠](https://github.com/spe-flatvat/SPE/blob/54ac96cf0a12cff7c5798c239fac3436180ae6eb/handoff/claude-m23-policy-baseline-food-vat-20261225/Policy_Assumptions.md)・[国税庁](https://www.nta.go.jp/taxes/shiraberu/zeimokubetsu/shohi/keigenzeiritsu/zeiritsuhikisage.htm)
- [正式計算原本](https://github.com/spe-flatvat/SPE/tree/41f11002c4629b8753d29b519f4144f3f080845a/handoff/chatgpt-v7-final-integration-20261231/raw)。対象ディレクトリは `X_ZERO_*` と `X_M05_*`。
- [正式ケース設定](https://github.com/spe-flatvat/SPE/blob/d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74/engine/m24_v7_candidate/config/Representative.txt)・[公開接続の正式年次表](https://github.com/spe-flatvat/SPE/blob/fe09cb5fd21de88af6df832cdb941cc21f6db590/handoff/chatgpt-v7-main-install-finalization-20261231/data/Annual.csv)
- [先行Claude査読](https://github.com/spe-flatvat/SPE/blob/9e70a3f8dfdca4b406026fb9919afbf6b4abbaef/handoff/claude-rp024-v1-publication-review-20261231/SPE_RP024_V1_Claude_Publication_Review_20261231.md)
