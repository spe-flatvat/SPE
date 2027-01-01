# M-25f補完 Reproduce

## 前提

- 正式v7.0の実行一式（d8ccf8cd、handoff/chatgpt-v7-final-execution-20261231/）とM24の実行器。手順はM-25f（0e8087c2）のReproduce.mdと同じ。
- M-25eの研究版（ddc41a6d）のコード。M25E.pyは本納品の code/M25E.py に置き換える。
- python -I -B、OMP_NUM_THREADS=1、2並列。1ケース約75〜220秒。

## 手順

1. `code/build.sh <stage>`：正式stageの写しに apply_m25b、apply_m25a_e、apply_m25c、apply_m25d、apply_m25e、apply_m25f の順で適用する。スクリプトの置き場所は build.sh の冒頭で指定する。
2. `code/jobs.py <M-25fのjobs_C.txt> <M-25fのjobs_R.txt> <出力先>` でジョブを作る。使った実物は settings/。
3. stageを入れ替えて各ジョブを実行し、終了後に正式stageへ戻す（code/batch.sh）。
4. `code/regress.py <回帰runs> <CAL原本raw> <M-25e Manifest> <M-25b Manifest> results/Regression.csv`
5. `code/analyze.py <Checks.pyのフォルダ> <runs> <出力> <M-25eのフォルダ>`。runsには今回の39実行とCAL原本12実行を置く。
6. `code/tables.py <出力> Comparison.md`

## スイッチ

| 変数 | 値 | 意味 |
|---|---|---|
| SPE_M25F_HH_RECON | 未指定（既定） | 民間復旧は全て企業（従来どおり） |
| | 1 | 民間半分を持ち家と企業で分ける |
| | ALL | 政府資本の被害も含めた比率で分ける（感度） |
| SPE_M25E_SPLIT・DELTA | Calibration.md §4 | 範囲と償却率 |

SPE_M25F_HH_RECON は SPE_M25E_CAPITAL=1 と SPE_RISK_RECON=FUNDED が必要。

## 原本

- raw/：今回の39実行の全CSV。
- 回帰7実行は固定原本と一致したので再格納せず、results/Regression.csv に記録した。
- CAL対照12実行は Raw_Reuse.csv の固定参照。
- 全格納ファイルの索引は Manifest.csv。
