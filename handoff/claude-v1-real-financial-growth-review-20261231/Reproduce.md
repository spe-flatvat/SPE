# 再現手順

## 土台

| 版 | 作り方 |
|---|---|
| JOIN | `979a95e870f936aeb3afc7bda0715726617519d4` の研究ステージ（安全化パッチ群と `Closure_Patch.py`）に、`30901620…` の `handoff/chatgpt-v1-market-circulation-integration-20261230/code/Market_Patch.py` を適用 |
| RC（Work統合） | JOIN に `handoff/chatgpt-v1-real-capacity-continuation-20261230/code/Continuation_Patch.py` を適用 |
| 改善案・感度 | RC に Plus の `Fiscal_Probe.py`、Work の `Income_Routing_Patch.py`、本納品の `code/Review_Patch.py` を順に適用（対象は `stages/bank_cb`） |

`Review_Patch.py` の引数は `stages/bank_cb` のディレクトリです。改善案50%・100%と応答の計算は、収益掛け目のスイッチを加える前の版で実行しました。このスイッチは未指定なら挙動を変えません。

## 入力と実行

- 入力: `Common_Base_Input_IO2020_M24ao.csv`、`Export_Path_M24j_SQ.csv`（Workと同じ）
- 環境: Python 3.13.18、numpy 2.5.3、pandas 3.0.5、各ライブラリは1スレッド（Workは Python 3.12.16）
- 実行: `bash <package>/Run_Cases.sh <package>/M22 <stage> jobs/<file> <inputs> 1`
- 実行したジョブは `config/` の5本と `rev_small.txt`（終了年の指定誤りで9本が起動直後に停止）です。
- ジョブ行は `config/` にあります（`TAG 政策 環境変数…`）。出力は `<stage>/runs/X_<TAG>/` です。

## 集計

`python3 -I -B code/<名前>.py` を次の順で実行します。スクリプト内の作業パス（`/home/claude/h5`）は環境に合わせて直してください。

1. `compare_work.py`（Workとの照合）と `compare_originals.py`（保存原本との照合）
2. `structure.py LABEL=RUNDIR …`（需要の分解と恒等式）
3. `response.py`（応答）
4. `period_residual.py`（期間一致と残差）
5. `build.py`（年次表と `Comparison.html`。`code/page.html` を使います）

## 生CSV

生CSVは作業環境に保持し、今回は格納していません。`Raw_Index.csv` にパス、サイズ、SHA-256を記録しました。作業環境の保持は最長30日です。
