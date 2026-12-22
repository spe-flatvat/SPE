# 再現
1. 固定Commitから入力を `<inputs>/<tag>/<base><rel>` に git show で展開（Code/common.py の FIXED・USED、45件）。
2. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv`（45/45一致）。
3. 手検算: `python3 -I -B Code/tests_cd.py` ほか tests_*.py（714件）。
4. `python3 -I -B Code/analyze.py <inputs> Results`（17出力、決定的）。
5. `python3 -I -B Code/checks.py <inputs> <delivery>` → Results/Checks.csv（PASS12/INFO3/FAIL0）。
