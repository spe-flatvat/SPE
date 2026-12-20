# 再現手順

固定社会保障納品 `c1d318cafa5c217e1036609c303048f83a4ad8ab` までの手順で `workspace`、`source`、`stages/public_ss` と先行の `cb` を作る。Dは今回の納品、Pは固定社会保障納品の絶対パス。

```sh
bash "$D/Code/Stage.sh" stages/public_ss stages/row_native
export SPE_EXT_NATIVE=E2 SPE_REPAYMENT=R2 SPE_NATIVE_FIN=STANDARD SPE_NATIVE_ASSET=L3
export SPE_GOV_MARKET=G1 SPE_FIN_SECTOR=K3 SPE_INS_PENSION=P2 SPE_CB_INCOME=J2 SPE_PUBLIC_SS=S2
export SPE_FIN_BOJ=/absolute/path/to/BOJ_Heterogeneity_2026Q1.csv
for case in C1E1 C1E2 C2E1 C2E2 C2E3T C2E3I; do
  SPE_CREDIT_CHOICE="${case:0:2}" SPE_NATIVE_ROW="${case:2}" bash "$D/Code/Run.sh" "$PWD" DIV "row-runs/$case"
done
SPE_CREDIT_CHOICE=C2 SPE_NATIVE_ROW=E2 bash "$D/Code/Run.sh" "$PWD" DIV row-runs/REPEAT
SPE_CREDIT_CHOICE=C1 SPE_NATIVE_ROW=E2 bash "$D/Code/Run.sh" "$PWD" DIV row-runs/REPEAT_C1
SPE_CREDIT_CHOICE=C2 SPE_NATIVE_ROW= bash "$D/Code/Run.sh" "$PWD" DIV row-runs/OFF
mkdir -p comparison
PYTHONPATH=stages/row_native python3 -B "$D/Code/Audit.py" row-runs "$P" comparison
PYTHONPATH=stages/row_native python3 -B "$D/Code/Reference_E0.py" ss-runs "$P/Results" comparison
PYTHONPATH="stages/row_native:$PWD/workspace/handoff/claude-fiscal-agent-funds-circulation-20261220/Code" python3 -B "$D/Code/Test_Native.py"
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

Claude固定の30試験は固定CodeとDataから別フォルダへ再実行する。Manifest.csvは自身とSHA256SUMS.txtを除外し、SHA256SUMS.txtは自身を除外する。事後取得では両目録も照合する。
