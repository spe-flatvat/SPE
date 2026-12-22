# 再現

固定Work b51ac447e15cbb99a181ce21aaf71050e6af3873 の Reproduce.md に従い金融利息・信用供給までのネイティブ段を構成する。使用する固定投資財価格は共通投資財価格統合の Sources。財政・モデル依存は先行Work記載の固定版。既存83系列の再計算は不要。既存生出力の補助列・比較には固定Workの実行先と、その直前のFR実行先の対象系列を参照する。固定Claude 26c2314a3e07aebfa2d21a9471204cea82c2ab6e で SHA256SUMS と Code/tests.py を実行する。

```bash
patch --fuzz=0 -p1 -d "$root/stages/bank_cb" < "$delivery/Code/R0.patch"
for pair in 'SQ COMMON SQ' 'F COMMON F' 'N3 COMMON N3' 'N3 BOTH N3_BOTH'; do
  read -r policy tax label <<< "$pair"
  for mode in R0 R0G; do
    bash "$work/Code/Run.sh" "$root" "$prices" "$policy" "$tax" "BI_${mode}_${label}_ANCHOR" ON ON "$mode"
  done
done
bash "$work/Code/Run.sh" "$root" "$prices" SQ COMMON BI_OFF '' ON ''
bash "$work/Code/Run.sh" "$root" "$prices" N3 BOTH BI_REPEAT ON ON R2
python "$delivery/Code/Collect.py" "$work/Results" "$root/runs" "$out" "$prior_runs"
python "$delivery/Code/Diagnostics.py" "$out" "$root/runs" "$prior_runs" "$legacy_transmission/Results"
python "$work/Code/Test_HTML.py" "$out/Comparison_Standalone.html"
```

prior_runs は FR と BI_R1/R2 の固定納品に対応した生台帳を同じディレクトリから参照できるよう配置。legacy_transmission は chatgpt-common-transmission-counterfactual-20261221。出力先とランナーの実行先は初回空ディレクトリを用いる。事後検証は新規bareへ固定納品Commitを取得し、固定Workの Verify_Custody.py に bare、固定納品Commit、納品パス、ローカル原本ディレクトリの順で渡す。Custody.csv は自己参照を避けるため事後確認を記録した別コミットに置く。
