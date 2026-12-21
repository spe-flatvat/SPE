# 再現手順
固定入力を `git show <commit>:<base><rel>` で /path/inputs/<tag>/<base><rel> に展開（Data/Input_Sources.csv に14ファイルの tag/commit/path）。
```
python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv
python3 -I -B Code/tests.py <outdir>         # 82試験（手計算ベクトルは初回実行前に固定）
python3 -I -B Code/analyze.py <inputs> Results
python3 -I -B Code/checks.py <inputs> Results Data Results/Checks.csv   # 内部で analyze を再実行しバイト一致を確認(C24)
```
