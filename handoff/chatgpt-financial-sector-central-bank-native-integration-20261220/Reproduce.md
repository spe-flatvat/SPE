# 再現

固定依頼cb1bbe87、政府債市場224d4358、Claude 30ad8493、先行信用配分57fc912cを取得する。完全な参照は Data/Verified_Inputs.csv。先行政府債納品の手順で、作業ルートに `source`、`workspace`、`stages/gov` を作る。先行政府債納品を `gov`、今回納品を `k`、Claudeを `inputs/handoff` に展開。

1. `bash k/Code/Stage.sh stages/gov stages/k`。
2. 先行政府債納品のE2・R2・STANDARD・L3と `SPE_FIN_BOJ` の固定値をexportし、 `SPE_GOV_MARKET=G1` を設定。
3. `SPE_CREDIT_CHOICE=C2 SPE_FIN_SECTOR=K3 bash k/Code/Run.sh "$PWD" DIV k-runs/C2K3`。C1およびK1/K2も同様。代表再実行を `k-runs/REPEAT`、C1の空フラグ回帰を `k-runs/OFF` に出力。
4. `python3 -I -B k/Code/ClaudeTests.py`、`PYTHONPATH=stages/k python3 -B k/Code/TestSector.py`、`python3 -B k/Code/Verify.py`、`python3 -B k/Code/Audit.py`。価格残差1e-12、その他1e-8、固定観測閉合1e-6。各出力ディレクトリは新規。

Manifest.csvは自身とSHA256SUMS.txtを除外し、SHA256SUMS.txtは自身を除外する。固定納品取得後の照合は目録を含める。
