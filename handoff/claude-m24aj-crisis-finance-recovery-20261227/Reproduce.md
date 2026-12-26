# 再現手順

前提：`Ledger/Environment.md` の版。M22固定パッケージ `handoff/chatgpt-m22-integrated-runtime-20261224/`。

1. `PKG/Setup.sh` で作業ディレクトリ ROOT を作る（M24ahの `Reproduce.md` と同じ）。
2. `ROOT/stages/bank_cb` を本納品の `Runtime/bank_cb` に置き換える。
3. 実行する（63本。`S_NA_*` と `S_CP_*` の6本は停止が期待値）。

       bash Repro_Code/repro.sh PKG ROOT Config/Jobs.txt Config 2

4. 停止記録のログを集める。

       mkdir -p LOGS
       for f in ROOT/runs/X_S_*; do t=${f##*/X_}; cp $f/job/staged/*/Execution.log LOGS/$t.log; done

5. 分析と画面を作る。`AH` は `f8d70da2`、`AI` は `3db46d09` の納品フォルダ。

       python3 -I -B Code/analyze_aj.py ROOT/runs OUT AH/Results/Raw_Run_Hashes.csv AI/Results/Raw_Run_Hashes.csv LOGS
       cp OUT/Data/*.csv Data/ ; cp OUT/Results/*.csv Results/
       python3 -I -B Code/build_ui_aj.py . AI/UI/Comparison_M24ai_Standalone.html
       node Code/ui_check_aj.js .

6. `Results/Raw_Run_Hashes.csv`（完走57本）と照合する。

`Code/seqaj.sh` は本計算で使った実行スクリプト（作業環境のパスを含む記録用）。携帯用は `Repro_Code/repro.sh`。手順3–5を新しい環境で通しで実行する確認は、今回していない。
