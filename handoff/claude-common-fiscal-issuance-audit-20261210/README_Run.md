# 再現手順 (README_Run)
前提: SPE リポジトリのクローンに固定コミット(M20 `8641866a`, C4.3 `ceb73d8a`, Work `656fe2b9`/`3403c001`, capital `5fa8272d`, risk `e6419dff`, audit `addec5990`)が含まれること。ネットワーク不要。
```
bash Code/Run_All.sh REPO SCRATCH_DIR OUT_DIR
```
- `SCRATCH_DIR`: 空ディレクトリ(固定C4.1 macro workerの作業領域、約600MB)。`OUT_DIR`: 成果物ディレクトリ(`Sources/Cap_Origin_Trace.csv` 等の手書き3表を事前に置く)。
- 手順: 一次資料表→参照比率→参照要約→平時フレーム→復興フレーム実計算(180ジョブ、約35分)→勘定後処理→`Verify.py`(29項目)→`Report_Tables.py`。
- 手書き: `Sources/Cap_Origin_Trace.csv`, `Policy_Text_Fiscal_Map.csv`, `Account_Definition_Bridge.csv`。`Primary_Source_Table.csv` は `Code/Build_Source_Table.py` に転記した一次資料の値(取得日2026-12-10)。
- ログ: `Logs/`。完全性: `Manifest.csv`、`SHA256SUMS.txt`。
