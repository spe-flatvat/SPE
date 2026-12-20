# Reproduce
入力は `git archive <commit> <base>` で /home/claude/ext10/{w1d3,w7432,w1ea9} に配置（固定Commitはコード Code/common.py）。`git fetch --no-tags https://github.com/spe-flatvat/SPE <SHA>` で取得。
```
python3 -I -B Code/check_inputs.py <repo> <inputs_dir> Data/Input_Sources.csv   # 20/20
python3 -I -B Code/tests.py                                                      # 30件（Data/Hand_Vectors.jsonは実行前固定）
python3 -I -B Code/analyze.py <inputs_dir> <delivery_dir>                         # Results, Checks.csv（33件）
```
決定性：別ディレクトリへ再実行しCSVのバイト一致（Logs/determinism.log）。Code/fin_sector.py は 4324366e の同名ファイルの複製。
