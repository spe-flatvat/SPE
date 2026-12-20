# 再現

Business Work固定納品 `625aa19ce0d7d1c92629265cf95b0d16b5293553` の手順に従って `stages/cb`、`workspace`、`source` を構成し、同納品の絶対パスをB、今回納品をDとする。固定入力の再利用は `Data/Input_Verification.csv` を参照。先行ランナーが期待するプロジェクトルートの `cb` は固定納品を指す。

```sh
bash "$D/Code/Stage.sh" stages/cb stages/public_ss
export SPE_EXT_NATIVE=E2 SPE_REPAYMENT=R2 SPE_NATIVE_FIN=STANDARD
export SPE_NATIVE_ASSET=L3 SPE_GOV_MARKET=G1 SPE_FIN_SECTOR=K3
export SPE_INS_PENSION=P2 SPE_CB_INCOME=J2
export SPE_FIN_BOJ=/absolute/path/to/BOJ_Heterogeneity_2026Q1.csv
for credit in C1 C2; do
  for mode in S1 S2; do
    SPE_CREDIT_CHOICE="$credit" SPE_PUBLIC_SS="$mode" bash "$D/Code/Run.sh" "$PWD" DIV "ss-runs/$credit$mode"
  done
done
SPE_CREDIT_CHOICE=C2 SPE_PUBLIC_SS= bash "$D/Code/Run.sh" "$PWD" DIV ss-runs/C2OFF
SPE_CREDIT_CHOICE=C2 SPE_PUBLIC_SS=S2 bash "$D/Code/Run.sh" "$PWD" DIV ss-runs/REPEAT
mkdir -p checks
python3 -B "$D/Code/Audit.py" ss-runs "$B/Results" checks
PYTHONPATH=stages/public_ss python3 -B "$D/Code/TestNative.py"
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

Claudeの制度別24試験は固定CodeとDataを別ディレクトリに展開し、同ディレクトリ内のResultsへ出力する。BOJ先行T15は丸め境界のFAILを固定資料として維持する。Manifest.csvは自身とSHA256SUMS.txtを、SHA256SUMS.txtは自身を除外する。事後取得では目録自体を含めた全原本を照合する。
