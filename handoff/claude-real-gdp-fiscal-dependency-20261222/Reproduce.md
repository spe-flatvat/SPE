# 再現手順
前提：リポジトリ `/path/to/spe`（`git fetch --no-tags https://github.com/spe-flatvat/SPE <SHA>` で固定Commitを取得済み）。Pythonは常に `-I -B`。

1. 入力の取り出し：`Code/common.py` の `FIXED`・`USED` に従い、`git show <commit>:<base><rel>` を `<inputs>/<tag>/<base><rel>` へ保存。
2. 入力照合：`python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv`（10/10 IDENTICAL_TO_GIT_BLOB）。
3. 試験：`python3 -I -B Code/tests.py`（41/41）。
4. 解析：`python3 -I -B Code/analyze.py <inputs> Results`（決定的。ネイティブ再実行なし、所要約1秒）。
5. 検証：`python3 -I -B Code/checks.py <inputs> Results Results/Checks.csv`（PASS 15／INFO 5／FAIL 0。analyze再実行のバイト同一性を含む）。
6. 保全：`Manifest.csv`（path,bytes,sha256）、`SHA256SUMS.txt`。納品後に固定Commitを空のbareリポジトリへ取得して実バイトを照合。
