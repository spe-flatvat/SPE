# 再現手順
1. 固定入力: Code/common.py の FIXED/USED に従い `git show <commit>:<base><rel>` で <inputs>/<tag>/<base><rel> に展開。
2. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv` → 40/40 IDENTICAL_TO_GIT_BLOB
3. `python3 -I -B Code/tests_hh.py` ほか12本の既存試験（計916）と合わせ 991。
4. `python3 -I -B Code/analyze.py <inputs> Results`（決定的、13出力）
5. `python3 -I -B Code/checks.py <inputs> .`（Results/Checks.csv）
