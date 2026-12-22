# 再現手順
1. 固定入力: `git fetch --no-tags https://github.com/spe-flatvat/SPE <SHA>`（依頼 8eec7e89…, Work a8ba9631…, 前段Work be1b5397…, 前段Claude f2060495…）。
2. `Code/common.py` のUSEDを `git show <commit>:<base><rel>` で `<inputs>/<tag>/<base><rel>` に展開。
3. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv`（16/16）
4. `python3 -I -B Code/tests.py`（87/87）
5. `python3 -I -B Code/analyze.py <inputs> Results`
6. `python3 -I -B Code/checks.py <inputs> Results Results/Checks.csv`（PASS 10 / INFO 5 / FAIL 0）
ネイティブ再実行は含まない。
