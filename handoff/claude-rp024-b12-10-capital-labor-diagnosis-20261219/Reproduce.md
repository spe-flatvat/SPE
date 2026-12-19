# B12-10 静的診断の再現手順

新規ネイティブ実計算はない。固定入力は固定Commitの原本のみ。Python 3.13（B12-9納品原本作成環境は3.12。静的算術は環境差の影響を受けない）。

## 固定入力
- 依頼書 `0d5ad704bcdbd34a0c45b6c6f33eae4a6d9a8f18`
- B12-9固定成果 `72500ce72e7f2040d281feadce5809655da0dc7d`（`handoff/rp024-b12-9-maintenance-persistent-demand-20261219/`）。使用: `ON_Native_Annual_BASE.csv`、`OFF_Native_Annual_BASE.csv`、`Cases.json`、`Static_AB_D.csv`、`Period_Summary.csv`、`Investment_Formation.csv`
- Claude B12-9検算 `20d3c008085285beb08787bc6d8b953168f48781`。再利用: `Results/Capital_Balance_vs_Cumulative_Shortfall.csv` ほか4件
- B12-8成果 `025521d3fd21630717533081f995aac663acce4b`、Claude B12-8検算 `fcae2b75a7f885a96c123fb3abbbac178b6be140`、B12-6成果 `6da3e3ebb48829176623df70527a0471a795ae3c`（本検算では直接使用せず、既存検算経由で参照）

## 実行
`T9`（B12-9固定成果）と `C9`（Claude B12-9検算固定成果）を環境変数で指定し `Code/Run_Static.sh` を実行（内部で `python3 -I Code/Check10.py`）。入力原本のSHA-256・サイズはB12-9 / Claude B12-9のManifestと自己照合される。出力は `Results/`。

## 保全
`Manifest.csv` は自身と `SHA256SUMS.txt` を載せない。`SHA256SUMS.txt` は `Manifest.csv` を載せ、自身は載せない。納品後は固定Commitを空のbareリポジトリへ取得し、両台帳を含む全原本の実バイトSHA-256・サイズを比較する。ZIPなし・既存上書きなし。
