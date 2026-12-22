# Reproduce
入力は固定Commitから`git show <commit>:<path>`で`<inputs>/<tag>/<base><rel>`に展開（`Code/common.py`のFIXED/USED、23件）。
```
python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv   # 23/23 IDENTICAL_TO_GIT_BLOB
for t in tests_ext tests_intl tests_plan tests_prev; do python3 -I -B Code/$t.py; done   # 48 / 141 / 117 / 106
python3 -I -B Code/analyze.py <inputs> Results        # 13 tables, deterministic
python3 -I -B Code/checks.py <inputs> <delivery>      # Results/Checks.csv
```
所要は数秒（診断は年次ループのみ）。ネットワーク不要。手計算ベクトルは`tests_ext.py`に初回実行前に固定（初回の失敗と修正は`Logs/Checker_initial_notes.log`）。
