# 再現手順
固定入力は `git show <commit>:<base><rel>` で <inputs>/<tag>/<base><rel> に展開（Data/Input_Sources.csv に15ファイル）。Data/Observed_Bank_Income_FY2025.csv は WebFetch による取得値（出典URL・確度付き、再取得はネットワーク次第）。
```
python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv
python3 -I -B Code/tests.py Results
python3 -I -B Code/analyze.py <inputs> Results Data
python3 -I -B Code/checks.py <inputs> Results Data Results/Checks.csv   # 内部で analyze を再実行しバイト一致を確認(C14)
```
