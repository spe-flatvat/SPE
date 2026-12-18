# B12-2 独立検算｜再現手順（Claude）

DRAFT。固定ランナー（B12-2 `ef855fca…` の Run_Zero.py / Analyze_Zero.py / Capture_References.py）は無改変で使う。

## 入力（固定）
B11-5 `15845e17ac8a7af3274d75662b5246eadc05a52d`、B11-4 固定ランナー `3357cf16…`、F1 `876c7e14…`、B12-1 `c11aa2c1…`、B12-2 `ef855fca…`、B10-5（VAT台帳）、依頼書 `e940d84a…`。

## 手順
1. `Code/Run_Repro.sh` を参照（固定ランナーの実行、外生トレースの採取、固定分析の再生成、Check.py の順）。`<shim>`・`IN_ROOT` 等はプレースホルダで、環境に合わせて置換する。
2. 固定ランナーは `--zero-supply-technology` で1並列・3回実行した（所要 46.78／44.69／41.93秒）。
3. **外生トレースの採取時点：** `common_n3.json`・`f.json`・`f/F_Runtime_Trace.json` が揃った**最初の時点**で `Capture_References.py` を実行すること。終了後に採取すると `old_core` 列が供給能力に上書きされた値になり、納品原本と一致しない（`Repro/External_Path_Trace_end_of_run.csv` と `Repro/External_Path_Trace_first_complete.csv` を比較できる）。
4. 検算: `python3 -I Code/Check.py <入力ルート> Results`。入力ルートは T（B12-2）、B（B11-5）、B105、E12（B12-1）、R1〜R3（3回の実行結果）、REPRO（固定分析の再生成）、FIRST、END、ENGINE（B11-4）のサブディレクトリ／リンクを持つ。

## 環境適応
- Python 3.13（納品は3.12）。結果は実バイト一致。
- `raw.githubusercontent.com` が遮断されているため、curl を局所クローンの `git show <commit>:<path>` に向ける shim を PATH に置いた。固定SHAの照合は Fetch.py／Run_Zero.py が行う。
- Check.py に許容値を事前宣言（実質兆円 1e-6、指数・対数・比 1e-9、ファイルは完全一致）。

## 結果
`Results/Checks.csv`（137件：PASS 121／INFO 15／FAIL 0／未検証 1）、`Results/Reproduction_Comparison.csv`（43行：42一致、1行は終了後採取の差として想定どおり）。初回実行の記録は `Logs/Check_initial_run.log`（FAIL 5：検算側の仕様誤り）、最終実行は `Logs/Check_final_run.log`。
