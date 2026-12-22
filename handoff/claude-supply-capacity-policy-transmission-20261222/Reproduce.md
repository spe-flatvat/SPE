# 再現手順
Pythonは常に `-I -B`。固定SHAは `git fetch --no-tags https://github.com/spe-flatvat/SPE <SHA>` で取得。
1. `Code/common.py` の `FIXED`/`USED` に従い `git show <commit>:<base><rel>` を `<inputs>/<tag>/<base><rel>` へ保存。
2. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv`（24/24 IDENTICAL_TO_GIT_BLOB）
3. `python3 -I -B Code/tests.py`（26/26）
4. `python3 -I -B Code/analyze.py <inputs> Results`（決定的、約1秒、ネイティブ再実行なし）
5. `python3 -I -B Code/checks.py <inputs> Results Results/Checks.csv`（PASS 12／INFO 4／FAIL 0、再実行バイト同一を含む）
6. `Manifest.csv`／`SHA256SUMS.txt` と納品後の空bare repo取得照合。
