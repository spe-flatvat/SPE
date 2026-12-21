# 再現手順

固定Work `86202aa525d10a58f7897aa39e213b4dd762fae4` の手順で共通個人税までのステージを構成し、前回の作業ルートと別の出力先を使用する。既存内部出力としてSQ_PERSONAL、N3_PERSONAL、N3_BOTH、N3_COEXISTを用いる。今回の集計で使った既存Runのディレクトリ名は `SQ_PERSONAL_retry`、`N3_PERSONAL`、`N3_BOTH_retry`、`N3_COEXIST`。前回の内部出力が利用できない場合は、前回の同条件で必要な4系列だけを再現し、固定年次と照合する。今回の実行では再利用した。

```bash
for f in AgentYear PersonalTax; do
  patch --fuzz=0 -d "$root/stages/bank_cb" -p1 < "$delivery/Code/$f.patch"
done
cp "$delivery/Code/NativeTransmissionDiagnostic.py" "$root/stages/bank_cb/"
for mode in CF1 CF2_25 CF2_50 CF2_75 CF3; do
  bash "$delivery/Code/Run.sh" "$root" "$old_runs/N3_PERSONAL" "$mode" "$mode"
done
bash "$delivery/Code/Run.sh" "$root" "$old_runs/N3_PERSONAL" CF1 CF1_REPEAT
python -B "$delivery/Code/Collect.py" "$old_runs" "$root/runs" "$fixed_work/Results" "$out"
python -B "$delivery/Code/Test_HTML.py" "$out/Comparison_Standalone.html"
```

`$root/Run.sh` は前回の共通法人税・個人税ランチャー。診断値は `Settings.json` に記録した。CF1は2026–2055年の基準デフレータを読む。CF3は2027–2055年の確定判定・実行率・待ち行列を読む。既存22系列のデータ行は固定納品の `Annual.csv` から取得する。

固定Claudeのディレクトリで `sha256sum -c SHA256SUMS.txt` と `python -B Code/tests.py` を実行する。ネイティブ境界試験には `PYTHONPATH="$root/stages/bank_cb" SPE_TRANSMISSION_REFERENCE="$old_runs/N3_PERSONAL" python -B "$delivery/Code/Test.py"` を使用する。保全は固定納品コミットを空bareへ取得後、`Code/Verify_Custody.py BARE COMMIT LOCAL PREFIX RECEIPT` で照合する。
