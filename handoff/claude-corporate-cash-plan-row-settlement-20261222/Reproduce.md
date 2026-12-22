# 再現手順
1. Code/common.py の USED 18ファイルを `git show <commit>:<base><rel>` で `<inputs>/<tag>/<base><rel>` に展開（依頼 1a94a733、Work eea80393、先行Work a8ba9631、先行Claude 7d3cfc4f）。
2. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv` → 18/18 IDENTICAL_TO_GIT_BLOB
3. `python3 -I -B Code/tests_plan.py | tee Logs/tests_plan.log`（117）、`python3 -I -B Code/tests_prev.py | tee Logs/tests_prev.log`（前段106）
4. `python3 -I -B Code/analyze.py <inputs> Results`（決定的、11表）
5. `python3 -I -B Code/checks.py <inputs> .` → Results/Checks.csv（PASS 12 / INFO 5 / FAIL 0。analyze再実行バイト一致を含む）
ネットワーク不要。ネイティブ年次経路の実行・100系列再計算は行っていない。
