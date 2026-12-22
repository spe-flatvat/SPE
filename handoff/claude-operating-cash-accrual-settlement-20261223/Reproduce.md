# 再現
1. 固定Commitから入力を `<inputs>/<tag>/<base><rel>` に git show で展開（Code/common.py の FIXED・USED）。
2. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv`（33/33一致）。
3. 手検算: `python3 -I -B Code/tests_oc.py` ほか tests_*.py（646件）。
4. `python3 -I -B Code/analyze.py <inputs> Results`（16出力、決定的）。
5. `python3 -I -B Code/checks.py <inputs> <delivery>` → Results/Checks.csv（PASS12/INFO5/FAIL0）。
