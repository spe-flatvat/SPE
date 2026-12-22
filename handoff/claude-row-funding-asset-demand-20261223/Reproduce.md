# Reproduce
入力は固定Commitから`git show <commit>:<path>`で展開（`Code/common.py`のFIXED/USED、25件）。
```
python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv   # 25/25
for t in tests_row tests_ext tests_intl tests_plan tests_prev; do python3 -I -B Code/$t.py; done   # 69/48/141/117/106
python3 -I -B Code/analyze.py <inputs> Results      # 13 tables
python3 -I -B Code/checks.py <inputs> <delivery>    # Results/Checks.csv
```
数秒で完了。ネットワーク不要。手計算ベクトルは`tests_rowfund`として`Code/tests_row.py`に初回実行前に固定。
