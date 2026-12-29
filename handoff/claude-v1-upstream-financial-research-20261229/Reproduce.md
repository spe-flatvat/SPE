# 再現手順

## 1. 前提

- 固定：`engine/m24_v1`（main `5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1`）
- 実行環境：Python 3.13.18、numpy 2.5.3、pandas 3.0.5、scipy 1.18.1。2コア・7GB。同時実行は2本まで
- 所要：30年1本 約2〜3分、50年1本 約6〜8分

```
export TMPDIR=<disk上の作業先> PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
PK=<repo>/engine/m24_v1
```

## 2. 段の作成

1. `bash $PK/M22/Setup.sh <ROOT>` を実行し、`stages/bank_cb` を `$PK/Runtime/bank_cb` に置き換えて `Retained_Collateral.patch` を適用する（対照 ROOT）。
2. 研究 ROOT は対照 ROOT の複写に、`stages/bank_cb` で `patch -p1 < code/Research_v2.patch` を適用し、`code/Extend.py` を置く。

研究スイッチはすべて既定OFF。

| 環境変数 | 値 | 内容 |
|---|---|---|
| `SPE_RESEARCH_END` | 2055〜2075 | 延長の最終年（`END=` と同じ値にする） |
| `SPE_RESEARCH_DEMOG` | TREND／HOLD | 2056年以降の人口 |
| `SPE_RESEARCH_ROW_FA` | CA | 対外証券取得枠を前年経常黒字まで認める |
| `SPE_RESEARCH_DIV_RULE` | CCB／CCB2／NOARREAR | 条件付き配当抑制 |
| `SPE_RESEARCH_FIN_RETAIN` | 0〜1 | 常時留保（先行研究 8167c06） |
| `SPE_RESEARCH_CAPITAL_RATIO` | 比率 | 先行研究 8167c06 の差分。本研究では未使用 |

## 3. 入力

- `Common_Base_Input_IO2020_M24ao.csv`：`$PK/Inputs/` の原本をそのまま使う
- 延長用の輸出経路：`inputs/Export_Path_M24j_SQ.csv`（2056〜2075年は2055年値）。ファイル名は変えない

## 4. 実行

```
bash $PK/Run_Cases.sh $PK/M22 <ROOT> config/<jobs>.txt <INPUT_DIR> 2
```

| jobs | ROOT | INPUT | 系列 |
|---|---|---|---|
| base.txt | 対照 | `$PK/Inputs` | V1（BASE_*） |
| long.txt | 研究 | 延長用 | L50、L50H |
| res.txt | 研究 | 延長用 | CA、CCB、CAP1、P100、CCB2、RET50 |
| res2.txt | 研究 | 延長用 | NA、CANA |
| long4.txt | 研究 | 延長用 | L50X |
| x58.txt | 研究 | 延長用 | 延長の一致試験 |
| chk.txt | 研究 | 延長用 | CA_F の再実行確認 |

`L50`・`L50H` は、配当規則とCAを入れる前の段（延長と先行研究差分のみ）で実行した。上の2つの研究スイッチを指定しなければ同じ経路になる。

## 5. 集計

```
python3 -I -B code/tools/summary.py code/tools <対照ROOT>/runs <研究ROOT>/runs <延長ROOT>/runs out
python3 -I -B code/tools/tables.py out Tables.md
python3 -I -B code/tools/annual_common.py <対照ROOT>/runs/X_BASE_SQ <延長ROOT>/runs/X_L50_SQ 2055
```

研究ROOT 1つで全系列を実行した場合は、延長ROOTに同じ場所を指定する。
