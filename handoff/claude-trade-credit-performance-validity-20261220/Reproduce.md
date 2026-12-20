# Reproduce
1. 固定入力（ee3748d3…）を `Code/common.py` に従い `git archive` で `<inputs>/wee37/` に展開。
2. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv` → 10/10 IDENTICAL_TO_GIT_BLOB。
3. `python3 -I -B Code/tests.py` → 16/16（`Results/Test_Results.csv`）。
4. `python3 -I -B Code/analyze.py <inputs> Results`。再実行で分析CSVがバイト同一。
Manifest.csv／SHA256SUMS.txt は最後に生成し自身を含まない。
