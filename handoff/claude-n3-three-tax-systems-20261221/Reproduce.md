# 再現手順
入力は固定Commitから `git show <commit>:<base><rel>` で `<inputs>/<tag>/<base><rel>` に展開する（Code/common.py の FIXED/USED）。
1. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv` → `10/10 IDENTICAL_TO_GIT_BLOB`
2. `python3 -I -B Code/tests.py` → `40/40 PASS`（Results/Test_Results.csv）
3. `python3 -I -B Code/analyze.py <inputs> Results` → `rows 2320 summary 80 checks PASS 9 FAIL 0`
4. 再実行して N3_Diagnostic / N3_Summary / Checks がバイト一致すること（Logs/determinism.log）。
