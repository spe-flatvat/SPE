# B12-3 独立検算｜再現手順（Claude）

DRAFT。固定ランナー（B12-3 `fbcab85d…` の Run_Expansion.py / Analyze_Expansion.py）は無改変で使う。

## 入力（固定）
依頼書 `67f194d1…`、B12-3 `fbcab85d…`、B12-2 `ef855fca…`、Claude B12-2検算 `3a4124cc…`、B11-5 `15845e17…`、B11-4固定ランナー `3357cf16…`、F1 `876c7e14…`、B10-5（VAT・税率の固定台帳）。

## 手順
1. `Code/Run_Repro.sh` を参照（プレースホルダ `<shim>`・`IN` 等は環境に合わせて置換する）。
2. 固定ランナーは1並列・2回実行した（所要 50.37秒／44.47秒。納品の記録は39.61秒）。作業ディレクトリは毎回新規にする。
3. 固定分析の再生成19ファイルは納品原本と実バイト一致する。
4. 検算: `python3 -I Code/Check.py <入力ルート> Results`。入力ルートは T（B12-3）、B5（B11-5）、T2（B12-2）、R1・R2（2回の実行のnativeディレクトリ）、REGEN（固定分析の再生成）、ENGINE（B11-4）、B105（B10-5）。

## 環境適応
- Python 3.13（納品は3.12）。結果は実バイト一致。
- `raw.githubusercontent.com` が遮断されているため、curl を局所クローンの `git show <commit>:<path>` に向ける shim を使った。固定SHAの照合は固定ランナーが行う。
- 納品Native_Annual／Native_FiscalはN3行のみの抽出版のため、全90行／360行の実行出力からN3行を抽出して値比較し（`R-R1b/c`, `R-R2b/c`）、書式を含むバイト比較は固定分析の再生成出力で行った（`R-REGEN` 19/19）。
- 許容値は実行前に宣言（水準 1e-6、指数 1e-9、構造精査の近似照合 0.05）。

## 結果
`Results/Checks.csv`（104件：PASS 81／INFO 23／FAIL 0）、`Results/Reproduction_Comparison.csv`（30行すべて一致）。初回実行の記録は `Logs/Check_initial_run.log`（FAIL 4：検算側の仕様誤り）、最終実行は `Logs/Check_final_run.log`。

## 本検算の追加出力
`Results/Annual_Trace.csv`（三者の年次追跡）、`Results/Demand_Consumption_Decomposition.csv`（需要・消費分解）、`Results/Consumption_Channel_Accumulation.csv`（消費差の経路別累積）、`Results/Three_Way_Summary.csv`。
