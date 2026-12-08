# 再実行手順
1. 固定C4.1コミットの`Run.py/Fiscal.py/Config.json`を隔離出力で実行し、`Results/Control_Reproduction.json`と同じ10ファイルが一致することを確認。
2. 感度: `CALIB_CONFIG=Code/Configs/Config_rep_<REP>.json python3 -B Code/Calib_Run.py --repo <SPE repo> --out <OUT>`(REP=C_NEG/C_BASE/A_NEG)。入力は固定commit群(M20ツリー6ffd83bb等)の検出が必要。
3. `python3 Code/Analyze_Sensitivity.py <RUN_ROOT> Results`(出力CSV生成)。
4. `python3 Code/Stats_Bridge.py <Component_Initialization.json> <Annual_NEGATIVE_M05.csv> Results`、`python3 Code/Cell_MPC_Analytic.py <INIT_JSON> <TRACE_ROOT> <OUT_CSV>`。
注: Calib_Run.pyは代表3ケース用にFiscal.py(同梱)の2130行検査を外している。
