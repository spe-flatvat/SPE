# 再現手順
1. 固定入力：`git show <commit>:<base><rel>` で common.py の USED を `<inputs>/<tag>/<base><rel>` に展開。
2. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv`（38/38一致）。
3. `python3 -I -B Code/tests_rc.py` ほか全suite（計853）。
4. `python3 -I -B Code/analyze.py <inputs> Results`（13表）。
5. `python3 -I -B Code/checks.py <inputs> <delivery>` → Results/Checks.csv。
