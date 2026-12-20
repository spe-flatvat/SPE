# Reproduce
1. `Code/common.py` の FIXED に従い、固定入力（73bc878f／8d64c534／6d68061c／2812582f）を `git archive` で `<inputs>/<tag>/` に展開。
2. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv` → 9/9 IDENTICAL_TO_GIT_BLOB。
3. `python3 -I -B Code/tests.py` → 9/9。
4. `python3 -I -B Code/analyze.py <inputs> Results`。別ディレクトリへの再実行で全11 CSVがバイト同一。
Manifest.csv / SHA256SUMS.txt は最後に生成され、自身を含まない（SUMSがManifestを含む）。
