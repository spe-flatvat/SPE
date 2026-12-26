# 再現手順

前提：`Ledger/Environment.md` の版。M22固定パッケージ `handoff/chatgpt-m22-integrated-runtime-20261224/`。

1. `PKG/Setup.sh` で作業ディレクトリ ROOT を作る（M24ahの `Reproduce.md` と同じ）。
2. `ROOT/stages/bank_cb` を本納品の `Runtime/bank_cb` に置き換える。
3. 実行する（44本。全件が完走が期待値）。

       bash Repro_Code/repro.sh PKG ROOT Config/Jobs.txt Config 2

4. 分析と画面を作る。`AJ` は `2aa1e965` のM24aj納品フォルダ。OUT は空のフォルダ。

       python3 -I -B Code/analyze_ak.py ROOT/runs OUT AJ/Results/Raw_Run_Hashes.csv
       cp OUT/Data/*.csv Data/ ; cp OUT/Results/*.csv Results/
       python3 -I -B Code/build_ui_ak.py . AJ/UI/Comparison_M24aj_Standalone.html
       node Code/ui_check_ak.js .

5. `Results/Raw_Run_Hashes.csv` と照合する。

`Code/seqak.sh` は本計算で使った実行スクリプト（作業環境のパスを含む記録用）。携帯用は `Repro_Code/repro.sh`。手順3–4を新しい環境で通しで実行する確認は、今回していない。
