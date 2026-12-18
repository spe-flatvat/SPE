# B12-4 独立検算｜再現手順（Claude）

DRAFT。固定ランナー（B12-4 `0be49543…` の Run_Consumption.py / Extract_Cash.py / Analyze_Consumption.py）は無改変で使う。

## 入力（固定）
依頼書 `98e25042…`、B12-4 `0be49543…`、B12-4依頼 `c6891ad2…`、Claude B12-3 `c7451151…`、B12-3 `fbcab85d…`、B12-2 `ef855fca…`、Claude B12-2 `3a4124cc…`、B11-5 `15845e17…`、Claude B12-1 `c11aa2c1…`、Claude B11 `fd12536c…`、Claude F1 `b3fc8a7b…`、B11-4固定ランナー `3357cf16…`、F1 `876c7e14…`。

## 手順
1. `Code/Run_Repro.sh` を参照（`<shim>`・`$ENGINE` 等は環境に合わせて置換）。
2. 順序: B11-5対照（介入なし）→ `Extract_Cash`（固定入力30年）→ B12-4診断を2回（N3 1系列・30年・並列1）→ `Analyze_Consumption`（参照出力を `--out` に置く）。実行時間: 対照 38.14秒、診断 36.33秒／34.78秒（納品の記録とは環境差がある）。
3. 結果: 診断のnative台帳・スケジュール・依存・検証は納品原本と実バイト一致、2回の実行も全台帳が実バイト一致（決定的）。Extract_Cash出力5ファイルと、固定分析の再生成出力25ファイル（参照出力5を含む）も納品原本と実バイト一致。
4. 検算: `python3 -I Code/Check.py <入力ルート> Results`。入力ルートは T（B12-4）、R1・R2（2回の実行の `native/<job>`）、EX（Extract_Cash出力）、REGEN（固定分析の再生成）、B5（B11-5）、T2（B12-2）、T3（B12-3）。

## 環境適応
- Python 3.13（納品は3.12）。結果は実バイト一致。
- `raw.githubusercontent.com` が遮断されているため、curl を局所クローンの `git show <commit>:<path>` に向ける shim を使った。固定SHAの照合は固定ランナーが行う。
- 最初に `Analyze_Consumption` を、参照出力を別ディレクトリ（ex）に置いたまま実行して `FileNotFoundError: out/Reference_Annual.csv` で異常終了した（実行手順の誤り＝検算側）。納品の手順どおり参照出力を `--out` に置いて再実行し、25ファイルが納品原本と実バイト一致した。
- 納品Native_Annual／Native_FiscalはN3行のみの抽出版のため、全90行／360行の実行出力からN3行を抽出して値比較した（`R-R1b/c`, `R-R2b/c`）。
- 許容値は実行前に宣言（水準 1e-6、指数 1e-9、報告の丸め値との照合 ±0.0051、近似照合 0.05）。

## 結果
`Results/Checks.csv`（109件：再現 PASS 11／内部評価 PASS 3（別計上）／独立 PASS 79・INFO 15・FAIL 0／未検証 1）、`Results/Reproduction_Comparison.csv`。初回実行の記録は `Logs/Check_initial_run.log`（FAIL 5：検算側の仕様誤り）、最終実行は `Logs/Check_final_run.log`。

## 追加出力
`Results/Fixed_Input_Check.csv`（固定現金30年の独立再構成）、`Results/Four_Way_Comparison.csv`（B11-5／B12-2／B12-3／B12-4。累積列はフロー指標のみ意味を持つ。ストック・比率の累積は無意味）、`Results/Transmission_Decomposition.csv`（B12-4−B12-3の消費伝達分解）、`Results/SQ_F_N3_Quantitative.csv`、`Results/N3_Consumption_Anchor_Trace.csv`、`Formula_Path_Map.csv`、`Structural_Differences.md`、`Improvement_Candidates_B12-5.md`。
