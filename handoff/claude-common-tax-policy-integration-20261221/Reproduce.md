# Reproduce
1. Materialise inputs: for each USED row of `Code/common.py`, `git show <commit>:<base><rel>` into `<inputs>/<tag>/<base><rel>` (fetch commits from https://github.com/spe-flatvat/SPE).
2. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv` -> 24/24 IDENTICAL_TO_GIT_BLOB.
3. `python3 -I -B Code/tests.py` -> 63/63 (writes Results/Test_Results.csv).
4. `python3 -I -B Code/analyze.py <inputs> Results`; a rerun into another directory is byte-identical (excluding Test_Results.csv).
Manifest.csv and SHA256SUMS.txt do not list themselves.
