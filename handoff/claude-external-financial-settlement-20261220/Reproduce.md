# Reproduce

Requirements: Python 3 (standard library only), git. Work in a scratch directory outside the repository.

1. Materialise the fixed inputs (each commit fetched from `https://github.com/spe-flatvat/SPE` by full SHA):
```
git init -q repo && cd repo
for c in e5bb02077253140c05b125cec01c4fe79e042a0c 21058c3fb649c69ecc30c7390354edafe27697fd 74329442b3a378ee588aed990150a09d5b6d5441 \
         1ea9af04014035880e376cb9a547fa7916b0bb74 95002c9a8c701b22c38edd3f18ed959af0c5f9ba 6d68061c02e6774647d1feda4aee35e91d0ce673; do
  git fetch --no-tags https://github.com/spe-flatvat/SPE $c; done
# <inputs>/<tag>/<base>: tags and bases are listed in Code/common.py (FIXED)
git archive <commit> <base> | tar -x -C <inputs>/<tag>        # for w6d68 archive only <base>Data/Extracted/sjlong.csv
```
2. Byte identity: `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv`  (24/24 IDENTICAL_TO_GIT_BLOB expected)
3. Tests: `python3 -I -B Code/tests.py`  (29 PASS expected; hand vectors are in Data/Hand_Vectors.json and were written before the run)
4. Diagnostics: `python3 -I -B Code/analyze.py <inputs> <this directory>`  (rewrites Results/*.csv; two runs are byte-identical; 39 checks)

No network is needed after step 1. Nothing here recomputes the native macro model.
