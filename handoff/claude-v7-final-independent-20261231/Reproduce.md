# 再現手順

固定取得：候補 `41f11002…080845a` の `handoff/chatgpt-v7-final-execution-20261231/`（`$CAND`）、基底 `5b03c4e0…` の `engine/m24_v1/`（`$M24`）。取得物はそれぞれ新しい空ディレクトリに展開し、解析スクリプトは別の場所に置きます。`$REPO` はリポジトリのクローンです。

```bash
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(cd $CAND && sha256sum -c SHA256SUMS.txt && sha256sum -c Main_Install_SHA256SUMS.txt && sha256sum -c Execution_Core_SHA256SUMS.txt)
SAVE=$PWD/fixed/raw python3 -I -B code/raw_check.py $REPO $CAND out     # 原本650点の照合と取り出し
bash code/setup.sh $CAND $M24 $PWD/rt                                   # Runtime 143ファイル照合まで
(cd rt && bash $M24/Run_Cases.sh $M24/M22 $PWD $CAND/config/Representative.txt $CAND/inputs 2)
python3 -I -B code/verify.py $CAND fixed/raw fixed/raw out/originals     # 固定原本の検査
python3 -I -B code/verify.py $CAND rt/runs fixed/raw out                 # 再実行の検査と原本比較
python3 -I -B code/diffprofile.py $CAND rt/runs fixed/raw out
python3 -I -B code/ui_compare.py fixed/raw out
```

出力先ディレクトリは先に作ります。引数は絶対パスで渡してください。`setup.sh` は指定Python版の assert を省いた組立手順です。指定版の環境では候補の `run.sh` を使えます。

## 原本の所在

- 固定原本：候補の `data/Raw_Index.csv`（本検算では再格納しません）。
- 再実行の出力：`data/Rerun_Raw_Index.csv`。固定原本と同一バイトのものは固定参照、異なるものだけ `raw/` に個別CSVで保存しています。
