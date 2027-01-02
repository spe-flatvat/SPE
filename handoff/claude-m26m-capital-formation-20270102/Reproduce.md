# M-26m 再現手順

環境：Python 3.13.18 / NumPy 2.5.3 / pandas 3.0.5 / SciPy 1.18.1（代替環境）。

## 1. stage の組立

1. `d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74` の `engine/m24_v7_candidate/Runtime/bank_cb` を取り出す。
2. M-26j 固定成果 `03676af84e4b32db6c8a8a6bf8e6975c22c45d69` の `SPE_v7.0_to_M26j_integrated.patch` を `patch -p1` で適用する。
3. `code/SPE_M26j_to_M26m.patch` を `patch -p1` で適用する（`AgentYear.py`、`M25E.py`、新規 `M26M.py`）。

## 2. 固定原本の復元

`python3 code/restore_rp.py` で R 12ケースと P 12ケースを `prior/r`、`prior/p` に復元する（サイズと SHA-256 を照合。パスは環境に合わせる）。OFF の比較基準はこの原本。

## 3. ジョブ作成と実行

```
python3 -I code/jobs.py settings/jobs_p_from_m26j.txt <出力> SEP,CAL,BOTH '<ケース正規表現>' RP
bash code/batch.sh <stage絶対パス> <runs絶対パス> <ジョブ表絶対パス>...
```

実際に使ったジョブ表は `settings/`（smoke＝代表8、main＝本計算66、extra＝感度16とショック26、off＝OFF回帰4）。
スイッチは `SPE_M26M_SCOPE=PRIVATE`、`SPE_M26M_UCSIGMA`、`SPE_M26M_SHOCK_UC`。すべて既定OFF。

## 4. 集計と検査

```
python3 -I code/compare.py prior runs <M-26l の decompose.py> results
python3 -I code/shocks.py prior runs <M-26l の response.py> <M-26l の Shock_Response_Summary.csv> results
python3 -I code/sensitivity.py code/compare.py prior runs results
python3 -I code/offreg.py runs/X_<R|P>_<ケース>_OFF prior/<r|p>/<ケース>
python3 -I code/checks_all.py runs results/Checks_Strict.csv <ジョブ表>...
python3 -B code/checks_m26e.py runs prior results/Checks_Funding_Path.csv
python3 -B code/analyze.py <Checks のある固定コード> <X_<ケース> を集めたフォルダ> <出力>   # 区分・案ごと
```

## 原本

実計算の出力は `Raw_Index.csv` に全ファイルのサイズと SHA-256 を記録した。固定原本と同一の内容は参照（commit と path）、異なる内容だけを `raw/` に保存している。
