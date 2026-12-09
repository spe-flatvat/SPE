# 再実行手順

前提: SPEリポジトリ（固定Commitを含む）をローカルに取得。C4.2固定成果 `cd7590c2c0de40004ffb61b87a5cb225a7f29020` の `handoff/chatgpt-c4-2-household-distribution-20261208/` を作業ディレクトリへ展開。

1. 現金成分の記録（トレース）: 展開したディレクトリの`Household.py`を`Code/Household_trace.py`で、`Settings.json`を`Code/Settings_trace.json`で置換し、`C42_TRACE_FILE=<出力.jsonl> python3 -B Launch.py --repo <SPE> --scratch <S> --checkpoint <C> --output <O> --parallel 2`を実行。主モードのみのため最終集計の段階は失敗してよい（マクロ段階の記録が目的。実行時は固定対照がないためKeyError）。
2. 源泉ブリッジ: `python3 -I Code/Cash_Source_Bridge.py Results/Cash_Trace_Compact.jsonl <固定C4.2ディレクトリ> <出力>`。
3. 配分候補の実計算: `Household.py`を`Code/Household_audit.py`で、`Settings.json`を`Code/Settings_audit.json`で置換して同じ`Launch.py`を実行（約565秒、2並列）。
4. `python3 -I Code/Sensitivity_Build.py <出力> Results/Sensitivity.csv`、`python3 -I Code/Verify_Identities.py <出力> <json>`。
5. `python3 -I Code/Allocation_Keys.py <Grid.json> <csv>`、`python3 -I Code/Channel_Arithmetic.py ...`、`python3 -I Code/Residual_By_Mode.py <固定C4.2> <csv>`。
注: 隔離ディレクトリで実行し、固定成果は書き換えない。
