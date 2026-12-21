# 再現手順
1. `git show <commit>:<base><rel>` で common.USED の16ファイルを `<inputs>/<tag>/<base><rel>` に展開。
2. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv`（16/16 IDENTICAL_TO_GIT_BLOB）
3. `python3 -I -B Code/tests.py`（21/21）→ `python3 -I -B Code/analyze.py <inputs> Results Data`（openpyxl必要）→ `python3 -I -B Code/checks.py Results`
