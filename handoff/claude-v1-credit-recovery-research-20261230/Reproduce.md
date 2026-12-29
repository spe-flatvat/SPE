# 再現手順

## 環境
Python 3.13.18、NumPy 2.5.3、pandas 3.0.5（Work統合研究の記録は Python 3.12.16／NumPy 2.3.5）。2コア。`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`。
反復評価の回数は環境で変わる（例：統合SQの最大は Work 3,982、本環境 2,672）。収束の比較は同じ環境内で行う。

## 固定参照
- 正式コード：main `5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1` の `engine/m24_v1`
- Workステージ：`3ced21b989e3b4c4ef9696d0be7726ad540730d2` の `handoff/chatgpt-v1-common-circulation-integration-20261229/`

## 手順
1. Workの `Reproduce.md` のとおりステージを作る（setup → `Research_v2.patch` → `Extend.py` → `Integrate.py`）。入力はパッケージの `Inputs/` と `Export_Path_M24j_SQ.csv`。
2. 研究ステージ：そのステージを複製し、`python3 -B code/Recovery_Patch.py <stage>/stages/bank_cb`。同じ変更は `code/Recovery_From_Work_Stage.patch`（`patch -p3`）。
3. 収束ステージ：Workステージの複製に `python3 -B code/Solver_Depth.py <stage>/stages/bank_cb`。
4. 実行：`bash engine/m24_v1/Run_Cases.sh engine/m24_v1/M22 <stage> config/<Jobs>.txt <inputs> 1`。ジョブ行の `{INPUT}` は Run_Cases が置き換える。

| 設定ファイル | ステージ |
|---|---|
| `Jobs_Work_Stage.txt` | Work（基準） |
| `Jobs_Research_Stage.txt` | 研究（今回・信用回復のみ・30年・感応度） |
| `Jobs_NoBuffer_Stage.txt` | 研究ステージの償却上限を最低比率に戻したもの（下記）。対外のみ(FX)もここで実行 |
| `Jobs_Solver_Stage.txt` | 収束 |
| `Jobs_Stall_Trial.txt` | 不採用案（`code/Solver_Stall_not_adopted.py`） |

バッファーなし版は `Research_Recovery.py` の `headroom` の式から `* (1. + 2.5 / 4.5)` を除く。対外のみ(FX)は償却を使わないため、この式の影響を受けない。

## 集計
`code/build_data.py` → `code/build_html.py`。検算は `code/verify_all.py <run dirs>`（Workの `Results.py` の検査に、外貨換金分を輸出請求の増減式へ加えたもの）。スクリプト内の絶対パスは作業環境のものなので、置き換えて使う。

## 生出力
生CSVは納品していない。`Raw_Index.csv` に実行ごとのファイル名・サイズ・SHA-256を記録した。原本は作業環境 `/home/claude/h4/<stage>/runs/X_<tag>/` にあり、環境の保持期間を過ぎると失われる。上の手順で再生成できる。

## 失敗した実行
研究パッチの初期版では、償却年度の自己資本連続性検査が2回停止した（監査台帳への反映漏れ）。修正後に再実行した。`logs/` には失敗（exit=1）の行も残る。また `A15_ROW50_SQ` は終了年の指定漏れで30年の重複実行になり、`A15_ROWL_SQ` で50年を実行し直した。
