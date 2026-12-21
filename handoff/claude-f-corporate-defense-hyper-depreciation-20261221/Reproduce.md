# Reproduce
```
python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv   # 14/14 IDENTICAL_TO_GIT_BLOB
python3 -I -B Code/tests.py Results/Test_Results.csv                         # 43/43 PASS
python3 -I -B Code/analyze.py <inputs> Results                               # Checks 31 PASS（再実行でCSVバイト一致）
```
入力は `git show <commit>:<base><rel>` で `<inputs>/<tag>/<base><rel>` に展開（Code/common.py）。
