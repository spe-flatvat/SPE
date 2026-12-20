# 再現

固定R2納品 `e5bb02077253140c05b125cec01c4fe79e042a0c` の手順で `stages/repayment` まで構成する。既存の `runs/REPAY_R2`・`runs/CONTROL` を使う。以下のDには本納品の絶対パスを指定する。

```sh
cp -R stages/repayment stages/external_native
for name in AgentYear CashBridge NativeCredit fin_credit; do
  patch --batch --forward -d stages/external_native -p0 < "$D/Code/$name.patch"
done
cp "$D"/Code/{NativeExternal,ext_settle}.py stages/external_native/
export SPE_REPAYMENT=R2 SPE_NATIVE_FIN=STANDARD
export SPE_FIN_BOJ=/absolute/path/to/BOJ_Heterogeneity_2026Q1.csv
for mode in E1 E2 E3 E3B; do
  SPE_EXT_NATIVE="$mode" bash "$D/Code/Run.sh" "$PWD" DIV "runs/EXTERNAL_FINAL_$mode"
done
SPE_EXT_NATIVE=E2 bash "$D/Code/Run.sh" "$PWD" DIV runs/EXTERNAL_REPEAT_E2
mkdir -p comparisons
python3 -B "$D/Code/Audit.py" runs comparisons
PYTHONPATH=stages/external_native python3 -B "$D/Code/Test_Native.py"
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

Claudeの固定 `Code/tests.py` と `Data/Hand_Vectors.json` を別作業フォルダへ展開し、同フォルダ内 `Results` に試験を出力する。固定29試験は純関数の検証で、内生マクロ結果とは区別する。

Manifest.csvは自身とSHA256SUMS.txtを除外する。SHA256SUMS.txtは自身のみ除外する。事後取得では目録自身も実バイト比較する。
