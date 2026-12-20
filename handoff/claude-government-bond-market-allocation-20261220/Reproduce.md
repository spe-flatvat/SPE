# 再現手順
固定Commitから `git archive <commit> <base>` で `<IN>/w57f`, `<IN>/w449`, `<IN>/w6d68` に展開（Code/common.py のFIXED参照）。
1. `python3 -I -B Code/check_inputs.py <repo> <IN> Data/Input_Sources.csv`（18/18一致）
2. `python3 -I -B Code/tests.py`（22/22 PASS）
3. `python3 -I -B Code/analyze.py <IN> .`（Results/*.csv、Checks.csv。2回実行でバイト同一）
Manifest.csv と SHA256SUMS.txt は自身を列挙しない（SUMSはManifestを含む）。ZIPなし。
