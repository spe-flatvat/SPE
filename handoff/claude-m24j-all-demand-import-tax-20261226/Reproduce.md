# 再現手順
1. 依存：固定M24i納品 8fd51415e83e4cee482f4dce347627bc9237f316 とその依存（M24i/Reproduce.md）で実行環境を用意する。
2. Overlay/ の ImportTax.py・AgentYear.py を stages/bank_cb に置く（他はM24iのまま）。
3. 実行：Logs/seq24n.sh Logs/seq24n_jobs_corrected.txt 2（62本、2並列で約70分。runcase.sh は Logs/。作業領域は /dev/shm）。
   第1回（不整合あり。Superseded_Cases.csv の J24*）は Logs/seq24n_jobs.txt で再生成できる。ただし新スイッチはそこでは未指定。
4. 納品ディレクトリで（Pythonは -I -B）：
   Code/static_tests.py STAGE BEHAVIOR_RUN.py → Config/make_cases.py → Code/annual.py RUNS Data Config/（case,policy,profile,label 列。Cases＋Reusedを結合。出力の Annual_Comparison.csv・Run_Summary.csv は末尾に _M24j を付ける）
   → Code/checks.py RUNS → Code/effects.py RUNS → Code/correction.py RUNS → Code/raw_hashes.py RUNS Data/Raw_CSV_Hashes_M24j.csv
5. 再利用する固定結果：現行記帳・接続のみの21本（M24f〜M24i）とM24iの分離36本（比較と保持確認用）。照合は Logs/Reused_raw_collation.log。
補完環境（Python 3.13.18／numpy 2.5.3／pandas 3.0.5）。固定環境（3.12.16）とのバイト同一性は主張しない。
