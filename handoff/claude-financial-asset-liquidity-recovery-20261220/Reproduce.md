# 再現手順
入力を `<IN>/w52/…`、`<IN>/w6d68/…`（固定Commitのblob）に展開し、納品ディレクトリで：
1. `python3 -I -B Code/check_inputs.py <repo> <IN> Data/Input_Sources.csv`（29/29一致）
2. `python3 -I -B Code/tests.py`（31/31 PASS）
3. `python3 -I -B Code/analyze.py <IN> .`（Results/*.csv、Checks.csv。2回実行でバイト同一を確認済み）
Manifest.csv と SHA256SUMS.txt は自身を列挙しない。ZIPなし。
