# 再現手順
1. 固定入力の取得: `git fetch --no-tags https://github.com/spe-flatvat/SPE <SHA>`（Work 4233654f…, 依頼 f6a24ee7…, 前Work b51ac447…, 前Claude aacc7417…）。
2. `Code/common.py` のUSED各行を `git show <commit>:<base><rel>` で `<inputs>/<tag>/<base><rel>` へ展開。
3. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv`（17/17 IDENTICAL_TO_GIT_BLOB）
4. `python3 -I -B Code/tests.py`（50/50）
5. `python3 -I -B Code/analyze.py <inputs> Results`
6. `python3 -I -B Code/checks.py <inputs> Results Results/Checks.csv`（PASS 9 / INFO 5 / FAIL 0）
ネイティブ再実行は含まない（未実施・制約）。
