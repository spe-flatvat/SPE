# Reproduce
1. Materialise fixed inputs per `Code/common.py` (git archive of fc3ce4a7... and 6d68061c...) into `<inputs>/<tag>/`.
2. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv` -> 3/3 IDENTICAL_TO_GIT_BLOB.
3. `python3 -I -B Code/tests.py` -> 21/21 (writes Results/Test_Results.csv).
4. `python3 -I -B Code/analyze.py <inputs> <this dir>`; a rerun into another directory is byte-identical for the 9 diagnostic CSVs (Logs/determinism.log).
Manifest.csv / SHA256SUMS.txt are generated last; they do not list themselves (SUMS lists Manifest).
