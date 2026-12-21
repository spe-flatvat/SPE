# 再現手順
1. 固定入力を `git show <commit>:<path>` で `<inputs>/<tag>/<base><rel>` に展開する（`Data/Input_Sources.csv` の20件。tag と commit は `Code/common.py`）。
2. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv` → 20/20 IDENTICAL_TO_GIT_BLOB
3. `python3 -I -B Code/tests.py Results/Test_Results.csv` → 53/53 PASS
4. `python3 -I -B Code/analyze.py <inputs> Results`
5. `python3 -I -B Code/checks.py <inputs> Results Data Results/Checks.csv` → PASS 44 / INFO 5 / FAIL 0
外部ネットワーク・乱数は使わない。モデル本体・43系列の再計算は行わない。
