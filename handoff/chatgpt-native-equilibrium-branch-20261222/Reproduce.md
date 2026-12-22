# 再現

依頼固定 d43f12efc02dea92c69eddfe0e6547599ad70a51、Work be1b539786b075e2eafbebdeadab81e23266fa09、Claude f206049552c698e81ed60ce388e4ab3546aaf66f。

固定WorkのReproduce.mdに従って企業債務診断までのON-1実行環境を復元し、別の作業域にコピーする。固定Workの生出力4系列とR0資本統合の固定依存を用いる。rootはネイティブルート、pricesは投資財価格Sources、incomeは固定金融利息納品、workは固定企業債務納品、priorは固定企業債務の生出力、claudeは固定Claude、deliveryは当納品。logs、outは空の出力先。

```bash
(cd "$claude" && sha256sum -c SHA256SUMS.txt && python -B Code/tests.py)
python -B "$delivery/Code/Test_EquilibriumAudit.py"
patch --fuzz=0 -d "$root/stages/bank_cb" -p1 < "$delivery/Code/AgentYear.patch"
cp "$delivery/Code/EquilibriumAudit.py" "$root/stages/bank_cb/"
mkdir -p "$root/runs" "$logs" "$out"
bash "$delivery/Code/Run.sh" "$root" "$prices" "$income" "$logs" "$delivery/Code/Cases.csv"
bash "$delivery/Code/Run.sh" "$root" "$prices" "$income" "$logs" "$delivery/Code/Full_Cases.csv"
python -B "$delivery/Code/Collect.py" "$work/Results" "$root/runs" "$prior" "$delivery/Code/All_Cases.csv" "$out"
python -B "$delivery/Code/Secant.py" "$out"
python -B "$delivery/Code/Branch_Differences.py" "$out"
python "$income/Code/Test_HTML.py" "$out/Comparison_Standalone.html"
```

事後確認は新規bareから固定納品Commitを取得し、固定金融利息納品のVerify_Custody.pyで集合・サイズ・SHA-256を照合する。Custody.csvは自己参照回避のため別コミットに置く。
