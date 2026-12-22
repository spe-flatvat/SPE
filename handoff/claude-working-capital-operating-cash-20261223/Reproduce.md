# 再現
1. 固定Commitから入力を `<inputs>/<tag>/<base><rel>` に git show で展開（Code/common.py の FIXED・USED）。
2. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv`（29/29一致）。
3. hand tests: `python3 -I -B Code/tests_wc.py` ほか tests_*.py（581件）。
4. `python3 -I -B Code/analyze.py <inputs> Results`（14出力、決定的）。
5. `python3 -I -B Code/checks.py <inputs> <delivery>` → Results/Checks.csv（PASS12/INFO5/FAIL0）。
Manifest.csv / SHA256SUMS.txt は python3 で生成（Manifestは自身を含まない）。
