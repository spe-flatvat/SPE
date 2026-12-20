# Reproduce
入力は `git archive <commit> <base>` で /home/claude/ext11/{w2665,w1d3,c2de,f8cd} に配置（固定Commitは Code/common.py）。`git fetch --no-tags https://github.com/spe-flatvat/SPE <SHA>` で取得。
```
python3 -I -B Code/check_inputs.py <repo> <inputs_dir> Data/Input_Sources.csv   # 22/22
python3 -I -B Code/tests.py                                                      # 8件（Hand_Vectors.jsonは実行前固定）
python3 -I -B Code/analyze.py <inputs_dir> <delivery_dir>                         # Results 10表, Checks.csv（27件）
```
決定性：別ディレクトリに再実行しCSVのバイト一致（Logs/determinism.log）。
