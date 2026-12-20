# Reproduce
入力は固定Commitから `git archive`/`git show` で取得し、`/home/claude/ext9/{w625,f8cd,w6d68,c30a}` に配置（レジストリ：Code/common.py）。`git fetch --no-tags https://github.com/spe-flatvat/SPE <SHA>` で各固定Commitを取得。
```
python3 -I -B Code/check_inputs.py <repo> <inputs_dir> Data/Input_Sources.csv   # 21/21
python3 -I -B Code/tests.py                                                      # 24件, Data/Hand_Vectors.json を事前固定
python3 -I -B Code/analyze.py <inputs_dir> <delivery_dir>                         # Results 8表, Checks.csv
```
決定性：Results 8表を別ディレクトリへ再実行しバイト一致（Logs/determinism.log）。Code/fin_sector.py は固定Commit 30ad8493 の同名ファイルの複製。
