# 再現手順

固定入力は依頼書 `2a1abfee798de87d749af5e7dc6faa153c02f0d5`、Work `f75c60480cac516965efca5d70b1e4f4d2217be0`、Claude `514dffd2b7ae310b378c1a5dd9cec28baea759e1`。Workの再現手順でステージを復元し、Workの引受パッチとモジュールを適用済みにする。既存59系列はWork固定Resultsから読み込む。投資財価格にはWorkと同じ固定Sourcesを使用する。

```bash
delivery=/absolute/path/to/this/delivery
root=/absolute/path/to/native/work
prices=/absolute/path/to/fixed/investment/Sources
fixed=/absolute/path/to/fixed/Work/Results
out=/absolute/path/to/new/results
for name in AgentYear NativeBank fin_credit; do
  patch --fuzz=0 -d "$root/stages/bank_cb" -p1 < "$delivery/Code/$name.patch"
done
cp "$delivery/Code/"{NativeReproduction,fin_reproduction}.py "$root/stages/bank_cb/"
for spec in "SQ COMMON SQ" "F COMMON F" "N3 COMMON N3" "N3 BOTH N3_BOTH"; do
  read -r policy tax label <<< "$spec"
  bash "$delivery/Code/Run.sh" "$root" "$prices" "$policy" "$tax" "FR_${label}_ANCHOR" ON
  bash "$delivery/Code/Run.sh" "$root" "$prices" "$policy" "$tax" "FR_${label}_BS" ''
done
bash "$delivery/Code/Run.sh" "$root" "$prices" N3 BOTH FR_REPEAT ON
bash "$delivery/Code/Run.sh" "$root" "$prices" SQ COMMON FR_OFF '' ''
mkdir -p "$out"
python -B "$delivery/Code/Collect.py" "$root/runs" "$fixed" "$out"
python -B "$delivery/Code/Test_HTML.py" "$out/Comparison_Standalone.html"
```

実行先の各ケース名には空のディレクトリを使用する。固定Claudeの試験と入力からの再集計はClaude納品の再現手順を参照する。固定原本14件のパスと照合情報は `Logs/Fixed_Input_Check.csv`。事後照合は、指定Commitを取得した新規の空bareと納品原本を指定して `python -B Code/Verify_Custody.py BARE COMMIT PREFIX DELIVERY` を実行する。
