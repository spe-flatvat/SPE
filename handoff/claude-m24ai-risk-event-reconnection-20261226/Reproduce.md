# 再現手順

前提：`Ledger/Environment.md` の版。M22固定パッケージ `handoff/chatgpt-m22-integrated-runtime-20261224/`。

1. `PKG/Setup.sh` で作業ディレクトリ ROOT を作る（M24ahの `Reproduce.md` と同じ）。
2. `ROOT/stages/bank_cb` を本納品の `Runtime/bank_cb` に置き換える。
3. 実行する（`Config/Jobs.txt` は62本。`Y_` の南海・複合と台湾N3は途中停止が期待値）。

       bash Repro_Code/repro.sh PKG ROOT Config/Jobs.txt Config 2

4. 停止記録用のログを集める（`Y_<c>_<p>.log`）。

       mkdir -p LOGS
       for f in ROOT/runs/X_Y_*; do t=${f##*/X_}; cp $f/job/staged/*/Execution.log LOGS/$t.log; done

5. 分析と画面を作る。`M24AH` は `f8d70da2` の納品フォルダ。

       python3 -I -B Code/analyze.py ROOT/runs OUT M24AH/Results/Raw_Run_Hashes.csv LOGS
       cp OUT/Data/*.csv Data/ ; cp OUT/Results/*.csv Results/
       python3 -I -B Code/build_ui.py . M24AH
       node Code/ui_check.js . M24AH

6. `Results/Raw_Run_Hashes.csv`（完走48本、4,984ファイル）と照合する。

`Code/seqai.sh` は本計算で使った実行スクリプト（作業環境のパスを含む記録用）。携帯用は `Repro_Code/repro.sh`。手順3–5を新しい環境で通しで実行する確認は、今回していない。
