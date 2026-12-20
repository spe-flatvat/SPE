# Reproduce
1. `Code/common.py` の FIXED（0e2b0204…、ee3748d3…）に従い `git archive` で `<inputs>/<tag>/` に展開。
2. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv` → 22/22 IDENTICAL_TO_GIT_BLOB。
3. `python3 -I -B Code/tests.py` → 17/17（`Results/Test_Results.csv`）。
4. `python3 -I -B Code/analyze.py <inputs> Results`。再実行で分析CSV 10本がバイト同一。
Manifest.csv／SHA256SUMS.txt は最後に生成し自身を含まない。
