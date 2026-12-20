# Reproduce
1. Materialise the fixed inputs listed in `Code/common.py` (FIXED) with `git archive <commit> <base>` into `<inputs>/<tag>/` (tags w4225, w2665, w6d68).
2. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv` -> 8/8 IDENTICAL_TO_GIT_BLOB (Logs/check_inputs.log).
3. `python3 -I -B Code/tests.py` -> 21/21 (Logs/tests.log; writes Results/Test_Results.csv).
4. `python3 -I -B Code/analyze.py <inputs> <this dir>` -> Results/*.csv (Logs/analyze.log). A rerun into another directory is byte-identical for all 10 result CSVs (Logs/determinism.log).
Manifest.csv / SHA256SUMS.txt are made after all files exist and do not list themselves (SUMS lists Manifest; Manifest does not list SUMS).
