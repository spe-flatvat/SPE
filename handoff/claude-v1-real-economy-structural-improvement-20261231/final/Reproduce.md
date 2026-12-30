# 再現手順

## 土台

1. Work統合版のステージ（RC）を作ります。作り方は `7074a41520c6374cc5bc0f2eeaa2055ff90cb275` の
   `handoff/claude-v1-real-financial-growth-review-20261231/Reproduce.md` にあります。
2. その複製の `stages/bank_cb` に、次の順で適用します。
   - `handoff/chatgpt-v1-real-growth-response-plus-20261230` の `Fiscal_Probe.py`（引数はステージのディレクトリ）
   - `handoff/chatgpt-v1-real-financial-growth-integration-20261230/code/Income_Routing_Patch.py`
   - 本納品の `code/Structural_Patch.py`（`StructPrice.py` は適用時に生成されます。`code/StructPrice.py` は生成物の写しです）
3. 余剰能力の診断だけは、別の複製にさらに `code/Slack_Patch.py` を適用します（採用しない診断条件）。

## 入力と実行

- 入力: `Common_Base_Input_IO2020_M24ao.csv`、`Export_Path_M24j_SQ.csv`
- 環境: Python 3.13、各ライブラリは1スレッド
- 実行: `bash <package>/Run_Cases.sh <package>/M22 <stage> jobs/<file> <inputs> 2`
- ジョブ定義は `config/` です（`TAG 政策 環境変数…`）。出力は `<stage>/runs/X_<TAG>/` です。
- `int` 統合版50年、`diag` 切り分けと中立性、`sens`／`extra` 感度と切り分け追加、`shock` 応答、`slack` 余剰能力、`h30` 30年の独立実行
- `code/make_jobs.py` は `int`／`diag`／`sens`／`shock` の生成に使いました。

## 集計

作業パス（`/home/claude/h6`、`/home/claude/h5`）は環境に合わせて直してください。

1. `python3 -I -B code/period_check.py`
2. `python3 -I -B code/analyze.py`（年次表・要約・応答・検査・順位。Workの年次表と前回の応答表を読みます）
3. `python3 -I -B code/build.py`（`Comparison.html`。`code/page.html` を使います）

## 生CSV

生CSVは作業環境に保持し、格納していません。`Raw_Index.csv` にパス、サイズ、SHA-256を記録しました。作業環境の保持は最長30日で、それより短い場合もあり、失われる可能性があります。
