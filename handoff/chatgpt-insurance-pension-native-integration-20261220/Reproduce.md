# 再現手順

固定依頼ad13a1ac、先行f6739ac、Claude 3a48b84を取得し、完全な参照を Data/Verified_Inputs.csv で確認する。先行納品の手順で `workspace`、`source`、`stages/k` を構成。先行納品を `k`、今回を `pension`、Claudeを `inputs/handoff` に展開する。

1. `bash pension/Code/Stage.sh stages/k stages/pension`。
2. 固定先行のE2、R2、STANDARD、L3、BOJ統計パスをexportし、`SPE_GOV_MARKET=G1 SPE_FIN_SECTOR=K3` を設定。例として `SPE_CREDIT_CHOICE=C2 SPE_INS_PENSION=P2 bash pension/Code/Run.sh "$PWD" DIV p-runs/C2P2`。C1P1、C1P2、C2P1、C2P3も対応するフラグで実行。C2の空フラグを `p-runs/OFF`、C2P2の再実行を `p-runs/REPEAT` に出力する。
3. `python3 -I -B pension/Code/ClaudeTests.py`、`PYTHONPATH=stages/pension python3 -B pension/Code/TestPension.py`、`python3 -B pension/Code/Verify.py`、`python3 -B pension/Code/Audit.py`。収束許容誤差は数量1e-8、価格1e-12で固定。
4. Manifest.csv は自身と SHA256SUMS.txt を除外。SHA256SUMS.txt は自身を除外。事後取得では目録を含む全原本を照合する。
