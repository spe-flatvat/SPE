# 根拠資料と係数の区分

## 外部資料から置いた値

| 値 | 内容 | 資料 |
|---|---|---|
| 世界実質GDP成長率 | 2028–29年2.8%、30年代2.5%、40年代2.1%、50年代2.0%、60年代1.8%、70年代1.7% | Goldman Sachs "The Path to 2075"（2022年12月） https://www2.goldmansachs.com/intelligence/pages/gs-research/the-path-to-2075-slower-global-growth-but-convergence-remains-intact/report.pdf |
| 公共固定資産 785.3兆円 | 2023年末、実質（2015年連鎖価格） | 内閣府 固定資本ストック速報 https://www.esri.cao.go.jp/jp/sna/data/data_list/kotei/files/pdf/2015/stock23q4_point_jp.pdf |

785.3兆円はモデルの実質単位にそのまま置いた近似です。価格基準の厳密な接続はしていません。

## 方向の参考にした資料（係数は推定していない）

- 日本の財輸出の世界シェア低下：経済産業省 通商白書2025 https://www.meti.go.jp/report/tsuhaku2025/pdf/2-3-2.pdf 、みずほ https://www.mizuhobank.co.jp/corporate/mhri/research/report/pdf/express-jp260512.pdf
- 製造業輸出の世界需要弾性（約1.25–1.35）と為替弾性：東洋大学「経済論集」43巻1号 https://toyo.repo.nii.ac.jp/record/9407/files/keizaironshu43-1_157-175.pdf

## 研究上の置き値（推定値ではない）

| 係数 | 中心 | 感度 |
|---|---|---|
| 世界需要弾性 ETA | 1.0 | 1.25 |
| 日本のシェア傾向 SHARE | −1%/年 | 0%、−2% |
| 為替の内外インフレ反応 | 0.5 | 0、1.0 |
| 為替の貿易収支反応 | なし | 0.2、0.5 |
| 公共資本の調整速度 PHI | 0.1 | なし |
| 公共資本目標の人口弾力性 EPS | 0 | 0.5 |

## 既存の設定

輸出価格弾性0.6、輸入価格弾性0.5、価格係数0.1は前回版のままです。Work較正の併用は 0.198561、0.266、0.08 です（chatgpt-v1-calibration-completion-20261231 の Calibration_Overlay.env）。
