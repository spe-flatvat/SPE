# Reproduce
入力は固定Commitから`git show`で展開（`Code/common.py`のFIXED/USED、32件）。
```
python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv   # 32/32
for t in tests_contract tests_row tests_ext tests_intl tests_plan tests_prev; do python3 -I -B Code/$t.py; done   # 47/69/48/141/117/106
python3 -I -B Code/analyze.py <inputs> Results      # 16 tables
python3 -I -B Code/checks.py <inputs> <delivery>    # Results/Checks.csv
```
数秒。ネットワーク不要。ネイティブ再実行は含まない。
