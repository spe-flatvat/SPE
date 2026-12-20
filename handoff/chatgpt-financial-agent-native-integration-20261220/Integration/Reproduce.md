# 再現手順

固定依頼書 `3cfba80e0a3ec7c569b9a6ea00effa0ca0b61ad2`、先行部分納品 `fcf5383edfd4d2ec9c81a2968bf19ab03a635712`、企業利益納品 `881cee6759ed9384999b0abbebd73f90c7ef9c95`、Claude納品 `2f1c15610c21a69de47f81317cfdebb15c9f026e`。部分納品の再現手順から `stages/audited` まで構成する。対照の新規計算は不要で、比較時の `runs/CONTROL` には既存の出力を利用する。比較用の現金・財政・非現金集計は本納品の `Results/Annual.csv` のCONTROL行でも固定した。

```sh
I=/absolute/path/to/Integration
cp -R stages/audited stages/financial
for name in AgentYear CashBridge; do
    patch --batch --forward -d stages/financial -p0 < "$I/Code/$name.patch"
done
cp "$I"/Code/{NativeCredit,FINDividends,fin_credit}.py stages/financial/
export SPE_FIN_BOJ="$I/Data/BOJ_Heterogeneity_2026Q1.csv"
for mode in FUND STANDARD CAPITAL LIQUIDITY; do
    SPE_NATIVE_FIN="$mode" bash "$I/Code/Run.sh" "$PWD" DIV "runs/FIN_FINAL_$mode"
done
SPE_NATIVE_FIN=STANDARD bash "$I/Code/Run.sh" "$PWD" DIV runs/FIN_FINAL_REPEAT
PYTHONPATH=stages/financial python3 -B "$I/Code/Test_Integration.py"
mkdir -p comparisons
python3 "$I/Code/Compare.py" runs "$I/Data/SNA_FIN_Income_FY2024.csv" comparisons
(cd "$I" && sha256sum -c SHA256SUMS.txt)
```

`DIV` は上流CashBridgeの配当分類を有効にする既存法人税モード。法人税率21.8%・29.2%の診断は対象外。各実行先は新規ディレクトリを用いる。

追加試験の家計資金制約は `SPE_CLOSURE_CASH_TEST=HH` として2028年までの試行に限定した。部分納品の目録はそのまま維持する。今回の目録はIntegrationディレクトリに限定し、Manifestは自身とSHA256SUMSを除外する。SHA256SUMSは自身を除外する。固定納品の事後取得は両目録も含む。
