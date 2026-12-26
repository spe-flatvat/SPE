# 再現入口（M24ag）

1. 実行系はM24af納品の手順で用意する（`handoff/claude-m24af-policy-coverage-exclusivity-20261226/Reproduce.md`）。
2. 段階ディレクトリ `bank_cb/` に `Code/Overlay/` の4ファイルを重ねる。差分は `Code/Diff.patch`。
3. `Code/seqag.sh <Config/Jobs.txt の絶対パス> 2` を実行する（1本約75秒、2並列）。停止検査は `Config/Guard_Jobs.txt`。スクリプト内の作業パスは環境に合わせる。
4. `python3 -I -B Code/analyze.py <runsディレクトリ> <出力先>`。参照ケース（AF_CQ、AF_CF、AF_CNI、AF_CN、AF_NI、AE_SNV）も同じ場所に必要。
5. 生CSVは格納していない。`Results/Raw_Run_Hashes.csv` のサイズとSHA-256で照合する。
