# M-26l 再現手順

環境：Python 3.13.18 / NumPy 2.5.3 / pandas 3.0.5 / SciPy 1.18.1（代替環境）。

## 1. stage の組立

1. `d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74` の `engine/m24_v7_candidate/Runtime/bank_cb` を取り出す。
2. M-26j 固定成果 `03676af84e4b32db6c8a8a6bf8e6975c22c45d69` の `handoff/claude-m26j-provisional-integration-20270102/code/SPE_v7.0_to_M26j_integrated.patch`（照合記録は `f94e12fac98b6a65789e87c159b7a6fbee35b8af`）を `patch -p1` で適用する。固定ランナーの準備は M-26j の `Reproduce.md` と同じ。

## 2. 固定原本の復元

`python3 code/restore_rp.py` で、R 12ケース（M-26i の Raw_Index の `R_`）と P 12ケース（M-26j の `P_`）を `prior/r`、`prior/p` に復元する（サイズと SHA-256 を照合する。パスは環境に合わせて直す）。

## 3. 分解と経路監査（モデル実行なし）

```
python3 -I -B code/decompose.py  prior results
python3 -I -B code/path_audit.py prior results
```

## 4. 単独ショック

```
bash code/batch.sh <stage絶対パス> <runs絶対パス> settings/jobs_shock.txt settings/jobs_shock_n3zero.txt
python3 -I -B code/response.py    prior runs results
python3 -I -B code/shock_table.py results Shock_Comparison.md
```

診断スイッチはすべて既定OFFの既存機能です：`SPE_M26A_TFP`、`SPE_M26A_ORDER`、`SPE_M26A_GOV`、`SPE_M26A_OWNCASH`、`SPE_M26G_WAGEPROBE`（開始年は `SPE_M26A_YEAR` 未指定＝2030年度）。
`RBASE_` はショックなしの R 設定で、固定原本との回帰に使う。

## 5. 検査

`code/checks_strict.py`（`X_P_<タグ>` のリンクと、タグの先頭に `P_` を付けたジョブ表を与える）、`price_identity.py`、`checks_m26e.py`（資金経路）、`analyze.py`（会計。ショック種別ごとに `X_<ケース>` を集めて実行）、`regress.py`（回帰）。

## 原本

実計算の出力は `Raw_Index.csv` に全ファイルのサイズと SHA-256 を記録した。固定原本と同一の内容は参照（commit と path）、異なる内容だけを `raw/` に保存している。
