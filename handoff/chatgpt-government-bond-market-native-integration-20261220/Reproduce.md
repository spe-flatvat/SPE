# 再現

1. 固定依頼書555633df、先行57fc912、Claude 0e3a1b1dを取得する。固定入力は `Data/Verified_Inputs.csv`。Claudeを `inputs/handoff`、Business Workの固定納品を `delivery`、今回を `gov` に展開。先行版の手順で `workspace` と `stages/choice` を構成する。
2. `bash gov/Code/Stage.sh stages/choice stages/gov` を実行する。
3. `SPE_EXT_NATIVE=E2 SPE_REPAYMENT=R2 SPE_NATIVE_FIN=STANDARD SPE_NATIVE_ASSET=L3` をexportする。 `SPE_FIN_BOJ` に固定FIN統計CSVの絶対パスを設定する。例として `SPE_CREDIT_CHOICE=C2 SPE_GOV_MARKET=G2 bash gov/Code/Run.sh "$PWD" DIV gov-runs/C2G2`。C1G1・C1G2・C2G1も対応する環境変数で実行。C2G2の再実行は `gov-runs/REPEAT`。OFFはC1で `SPE_GOV_MARKET=` として `gov-runs/OFF` へ。
4. `python3 -I -B gov/Code/ClaudeTests.py`、`PYTHONPATH=stages/gov python3 -B gov/Code/TestNativeGov.py`、`python3 -B gov/Code/Verify.py`、`python3 -B gov/Code/AuditGov.py`。収束許容差は既存の1e-8兆円、価格1e-12。
5. Manifest.csvは自身とSHA256SUMS.txtを除外。SHA256SUMS.txtは自身を除外。事後取得では目録を含む納品全原本を照合する。
