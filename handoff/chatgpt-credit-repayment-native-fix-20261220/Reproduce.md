# 再現手順

固定資料は Data/Input_Verification.csv。先行FIN統合固定納品 `a320bbb394858f738b69968c6d28e82e601bfc77` の再現手順から `stages/financial` を構成し、既存 `runs/CONTROL`・`runs/FIN_FINAL_STANDARD` の確定済み明細を使用する。先行作業環境の明細がない場合に限り、固定ランナーで元ケースを再生成する。

```sh
D=/absolute/path/to/chatgpt-credit-repayment-native-fix-20261220
cp -R stages/financial stages/repayment
for name in AgentYear NativeCredit fin_credit; do
    patch --batch --forward -d stages/repayment -p0 < "$D/Code/$name.patch"
done
cp "$D/Code/credit_engine.py" stages/repayment/
export SPE_NATIVE_FIN=STANDARD
export SPE_FIN_BOJ=/absolute/path/to/BOJ_Heterogeneity_2026Q1.csv
for mode in R1 R2; do
    SPE_REPAYMENT="$mode" bash "$D/Code/Run.sh" "$PWD" DIV "runs/REPAY_$mode"
done
SPE_REPAYMENT=R2 bash "$D/Code/Run.sh" "$PWD" DIV runs/REPAY_R2_REPEAT
mkdir -p comparison
python3 "$D/Code/Audit.py" runs comparison
python3 "$D/Code/Trace.py" runs comparison
PYTHONPATH=stages/repayment python3 -B "$D/Code/Test_Native.py"
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

家計人工試験は `SPE_CLOSURE_CASH_TEST=HH SPE_FIN_TEST_HOLD=700` を付けて2028年で停止する。固定18試験はClaude固定納品の `Code/tests.py` に `stages/repayment` と試験出力・ベクタ出力の3ディレクトリを指定する。R3は監査処理で生成し追加計算は不要。

Manifest.csvは自身とSHA256SUMS.txtを除外する。SHA256SUMS.txtは自身のみ除外する。事後取得では両目録自身を含む全納品原本を照合する。
