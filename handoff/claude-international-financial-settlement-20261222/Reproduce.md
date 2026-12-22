# 再現手順
1. Code/common.py の USED 19ファイルを `git show <commit>:<base><rel>` で `<inputs>/<tag>/<base><rel>` に展開（依頼 e387a8ae、最新Work 4401e173、前段Work eea80393、前段Claude b9510a66）。
2. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv` → 19/19 IDENTICAL_TO_GIT_BLOB
3. `python3 -I -B Code/tests_intl.py | tee Logs/tests_intl.log`（141）、`tests_plan.py`（117）、`tests_prev.py`（106）
4. `python3 -I -B Code/analyze.py <inputs> Results`（決定的、14表）
5. `python3 -I -B Code/checks.py <inputs> .` → Results/Checks.csv（analyze再実行バイト一致を含む）
ネットワーク不要。ネイティブ年次経路の実行・100系列再計算は行っていない。
