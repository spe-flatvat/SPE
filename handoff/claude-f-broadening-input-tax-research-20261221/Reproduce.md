# Reproduce
入力は `git show <commit>:<base><rel>` で `<inputs>/<tag>/<base><rel>` へ展開（`Code/common.py` の FIXED/USED 参照）。
```
python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv   # 13/13 IDENTICAL_TO_GIT_BLOB
python3 -I -B Code/tests.py Results/Test_Results.csv                         # 44/44 PASS
python3 -I -B Code/analyze.py <inputs> Results                               # 552行、Checks PASS7/INFO4/FAIL0
```
