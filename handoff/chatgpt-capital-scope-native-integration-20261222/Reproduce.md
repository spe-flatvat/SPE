# 再現手順

固定依頼 390cd487c9e6639ba025956427e4e3ae44a137a3、基準Work 2994516e1e3103c5297479a082464513f8ade7c8、Claude aacc74179b8fdba8f5d251d048cb9c53d161914e。Workの再現手順に従ってR0のネイティブ実行環境を作成する。前回の実行環境がない場合は先行財政統合の `Data/Fixed_Deliveries.csv` と固定main 2d168a8bc17e6879d3fa1614e0159568514729c6 の `engine/rp024/storage/Fixed_Dependencies.csv` を取得し、先行財政統合の `Code/Prepare.sh` で復元する。前回の合成済みR0ステージを保持している場合は、それをコピーして使用できる。

rootは空の実行先を持つネイティブ実行ルート。work_incomeは金融利息統合の固定納品ディレクトリ、work_r0はR0固定納品ディレクトリ、pricesは共通投資財価格統合のSources、priorは前回の生R0実行先、claudeは今回のClaude固定納品ディレクトリ。outとlogsは空ディレクトリ。

```bash
patch --fuzz=0 -d "$root/stages/bank_cb" -p1 < "$delivery/Code/AgentYear.patch"
cp "$delivery/Code/CapitalScope.py" "$root/stages/bank_cb/"
python -B "$delivery/Code/Test_CapitalScope.py"
(cd "$claude" && sha256sum -c SHA256SUMS.txt && python -B Code/tests.py)
mkdir -p "$logs" "$root/runs" "$out"
bash "$delivery/Code/Run_Cases.sh" "$root" "$prices" "$work_income" "$logs"
python "$delivery/Code/Collect.py" "$work_r0/Results" "$root/runs" "$prior" "$claude/Results" "$out"
python "$delivery/Code/Capacity_Attribution.py" "$out"
python "$delivery/Code/Event_Trace.py" "$root/runs/CAP_ON1_N3_BOTH_ANCHOR" "$out/ON1_N3_2041_Trace.csv"
python "$work_income/Code/Test_HTML.py" "$out/Comparison_Standalone.html"
```

事後確認は空のbareに固定納品Commitを取り、先行金融利息統合のVerify_Custody.pyで納品集合・サイズ・SHA-256を照合。Custody.csvは自己参照を避けるため事後の別コミットで記録する。
