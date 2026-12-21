# Reproduce
入力は `git show <commit>:<base><rel>` で `<inputs>/<tag>/<base><rel>` に展開（Code/common.py）。
```
python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv   # 16/16 IDENTICAL_TO_GIT_BLOB
python3 -I -B Code/tests.py <inputs> Results/Test_Results.csv                # 51/51 PASS (openpyxl required)
python3 -I -B Code/analyze.py <inputs> Results                               # Checks PASS7/INFO3/FAIL0
```
