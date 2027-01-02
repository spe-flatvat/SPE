# M-26k への引き継ぎ（比較UI用データ）

M-26k は再計算せず、`data/` の値をそのまま表示できます。

## 読むファイル

|ファイル|内容|
|---|---|
|`data/compare_data.json`|UI用の一式（世代、指標辞書、年次値）|
|`data/Summary_2055_and_Sums.csv`|2055年度値、29年度累計（フローのみ）、対SQ差|
|`data/Generation_Differences.csv`|世代間差（後の世代 − 前の世代）|
|`data/Data_Dictionary.csv`|指標名・単位・物価基準・ストック/フロー・定義・注意|
|`data/Missing.csv`|取得できない指標と理由|

## compare_data.json の読み方

`columns` が列名、`rows` が値の配列です。

```js
const d = await (await fetch('compare_data.json')).json();
const rows = d.rows.map(r => Object.fromEntries(d.columns.map((c, i) => [c, r[i]])));
```

- キー：`generation`（v70 / m25 / r / p / k04）、`policy`（SQ / F / N3）、`risk`（NONE_PZ＝平穏 / COMPOUND＝複合）、`growth`（0 / -0.005）、`year`。
- `null` は欠損です。0にしないでください。
- k04 は対照で、3ケースしかありません。世代の選択肢ではなく対照として表示してください。

## 比較の条件

- 同じ policy・risk・growth・year の組で世代を比べます。
- 累計は `stock_flow = flow` の指標だけです。
- `definition_group = PUBLIC_M25F` は公開19指標、`COMMON_M26` は今回4世代を同じ式で集計した指標です。
- 実質所得・消費は旧公表定義と消費者物価版の2系統があります。ラベルで区別し、混在させないでください。
- Pには「暫定・独立検算前」、v7.0には「正式」の表示を付けてください。

## 既存UI（M-25f `ui/`）を使う場合

- 固定参照：3cdaa021a9edc6c04686b878a6c3dc74326d19b2 の `handoff/chatgpt-m25f-limited-verification-compare-20270102/ui/`。
- 19指標のキー名は同じです。行のキー（year, risk, growth, policy）に `generation` が加わります。
- 既存の2系列（FORMAL / CANDIDATE）は `generation` が v70 / m25 の行に対応します。

## 最初に並べて見るとよい指標

`real_gdp`、`disposable_income_cp`、`government_debt`、`consumer_price`、`wage_per_worker_cp_man_yen`、`demand_fill_pct`。
