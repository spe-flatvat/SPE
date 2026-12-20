# 再現

先行対外決済ネイティブ統合固定納品 `f52600d642bbc1aad02154f0ef78377413157431` の手順で `stages/external_native` を構成する。比較・診断では同納品のR2・E1・E2・E3Bを再利用する。Dは本納品の絶対パス、Pは先行対外決済納品の絶対パス、OBSは一次統計固定版のsjlong.csvの絶対パス。

```sh
cp -R stages/external_native stages/asset_liq
for name in AgentYear CashBridge NativeExternal; do
  patch --batch --forward -d stages/asset_liq -p0 < "$D/Code/$name.patch"
done
cp "$D"/Code/{NativeAsset,ext_claims,fin_liq}.py stages/asset_liq/
export SPE_EXT_NATIVE=E2 SPE_REPAYMENT=R2 SPE_NATIVE_FIN=STANDARD
export SPE_FIN_BOJ=/absolute/path/to/BOJ_Heterogeneity_2026Q1.csv
SPE_NATIVE_ASSET=L3 bash "$D/Code/Run.sh" "$PWD" DIV runs/ASSET_L3
SPE_NATIVE_ASSET=L3 bash "$D/Code/Run.sh" "$PWD" DIV runs/ASSET_REPEAT
mkdir -p comparisons
python3 -B "$D/Code/Audit_E2.py" "$P/Results" "$OBS" comparisons
python3 -B "$D/Code/Audit_L.py" runs/ASSET_L3 "$P" comparisons
PYTHONPATH="$D/Code" python3 -B "$D/Code/Test_Native.py"
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

Claudeの31試験は固定納品のCode/tests.pyとData/Hand_Vectors.jsonを作業フォルダに展開し、Resultsに出力する。マニフェストは自身とSHA256SUMS.txtを除き、SHA256SUMS.txtは自身だけを除く。事後取得では両目録自身も照合対象にする。
