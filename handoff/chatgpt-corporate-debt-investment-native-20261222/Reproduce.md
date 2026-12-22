# 再現手順

固定依頼 3edfd98bb15d2c3490924e2ddcb6ec648cfb9363、Work 4233654f0da66d80c72b0d9887096e0020817c34、Claude 5f7436a9bdc96311a2202bb1085c136706cd6887。Work固定Reproduce.mdからON-1のネイティブステージとR0依存を復元し、別の作業先へ複製する。priorはその固定ON-1生出力4系列、pricesは固定投資財価格のSources、work_incomeは固定金融利息統合、work_capitalは固定資本範囲納品。rootはrunsを含むネイティブ実行ルート。logsとoutは空の出力先。

```bash
(cd "$claude" && sha256sum -c SHA256SUMS.txt && python -B Code/tests.py)
patch --fuzz=0 -d "$root/stages/bank_cb" -p1 < "$delivery/Code/AgentYear.patch"
mkdir -p "$root/runs" "$logs" "$out"
bash "$delivery/Code/Run.sh" "$root" "$prices" "$work_income" "$logs"
python "$delivery/Code/Collect.py" "$work_capital/Results" "$root/runs" "$prior" "$out"
python -B "$delivery/Code/Static_Waterfall.py" "$out" "$claude/Code"
python "$work_income/Code/Test_HTML.py" "$out/Comparison_Standalone.html"
```

事後確認は新規bareから固定納品Commitを取得し、先行金融利息統合のVerify_Custody.pyで集合・サイズ・SHA-256を照合する。Custody.csvは自己参照を避け別コミットに置く。
