# 再現手順
入力は固定Commitから `git show <commit>:<base><rel>` で `<inputs>/<tag>/<base><rel>` に展開（Code/common.py）。
1. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv` → `13/13 IDENTICAL_TO_GIT_BLOB`
2. `python3 -I -B Code/tests.py` → `20/20 PASS`
3. `python3 -I -B Code/analyze.py <inputs> Results` → `checks PASS 13 FAIL 0`
4. 再実行して Results/*.csv がバイト一致（Logs/determinism.log）。モデル・系列の再計算は行わない。
