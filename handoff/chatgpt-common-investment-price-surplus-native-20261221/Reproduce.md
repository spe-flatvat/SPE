# 再現

固定 `86202aa525d10a58f7897aa39e213b4dd762fae4` と `9a27b13adbb5d5e05df5a070a74ea1f110dcdd00` の再現手順に従い、共通法人税・個人税・CF分岐までの固定実行環境を別の作業ルートに構成する。既存の実行ルートの引数は `Run.sh POLICY COMMON LABEL`。この階層の前回成果は比較に再利用し、CF1〜3は再実行不要。依存原本とClaude配布物は各配布元のSHA256SUMSで照合する。

```bash
delivery=/absolute/path/to/this/delivery
root=/absolute/path/to/native/work
fixed=/absolute/path/to/fixed/transmission/Results
personal=/absolute/path/to/fixed/personal/Results
out=/absolute/path/to/new/results

patch --fuzz=0 -d "$root/stages/bank_cb" -p1 < "$delivery/Code/AgentYear.patch"
cp "$delivery/Code/"{NativeInvestmentPrice,invest_surplus}.py "$root/stages/bank_cb/"
python -B "$delivery/Code/Extract_SNA.py" "$delivery/Sources"
for p in SQ F N3; do
  bash "$delivery/Code/Run.sh" "$root" "$delivery/Sources" "$p" COMMON "${p}_INV"
done
bash "$delivery/Code/Run.sh" "$root" "$delivery/Sources" N3 BOTH N3_BOTH_INV
bash "$delivery/Code/Run.sh" "$root" "$delivery/Sources" N3 BOTH N3_BOTH_REPEAT
bash "$delivery/Code/Run.sh" "$root" "$delivery/Sources" SQ COMMON SQ_OFF ''
python -B "$delivery/Code/Collect.py" "$root/runs" "$fixed" "$personal" "$out"
python -B "$delivery/Code/Test_HTML.py" "$out/Comparison_Standalone.html"
```

集計では確定年だけを収録する。国内・輸入の機器価格参考値はモデル入力に使用しない。原本保全は空bareに固定納品コミットを取得し、`Code/Verify_Custody.py BARE COMMIT PREFIX DELIVERY` でファイル別照合結果を標準出力に出す。
