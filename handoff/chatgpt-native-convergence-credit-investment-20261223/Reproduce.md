# 再現

固定依頼 807e34d05b2c824dc47ddc19270fe800ab1004cc、Work e2046ec0dfcecdb30b1658727e81b274acef1efd、Claude 8a1cc21850d76c5e114eb4a0c9ead1ff16f25712。固定Workの手順で期首申請機能までの実行ステージと既存ランタイムを構成。前段の数値候補用 Local_Polish.patch は必須ではなく、既定OFF。

作業用の bank_cb に AgentYear.patch を patch --fuzz=0 -p1 で適用し、ConvergenceTrace.py と convdiag.py を同じディレクトリに置く。事前にClaudeのSHA256SUMSとCode/tests_*.py、当納品Code/Test_Trace.pyを確認。

```bash
bash Code/Run.sh "$root" < Code/Diagnostic_Cases.txt
bash Code/Run.sh "$root" < Code/Replay_Cases.txt
SPE_CONV_SAME_OPEN=1 bash Code/Run.sh "$root" < Code/Same_Opening_Case.txt
python -B Code/Collect.py "$root/runs" "$fixed/Results" Results
python -B Code/Verify_Replays.py "$root/runs" "$fixed_native_runs" Results
python -B Code/Build_HTML.py "$fixed/Comparison_Standalone.html" Results/Execution.csv Comparison_Standalone.html
```

途中診断と数値候補は未収束または診断期末で終了する場合がある。各ケースの確定年数と停止ログを確認。元の経済式・閾値・制約は変更しない。固定納品Commitは空bareへ取得し、Verify_Custody.py で集合、サイズ、実バイトSHA-256を再照合する。

反復CSVの財務列は今回値と前回との差分を収録する。診断主経路SQ_DIAGでは前行の今回値を参照すると前回値を取得できる。分割先頭の前回値は別列にも保持。初期値や楔の再起動で前回値をリセットした行は前回値なし。残差ヤコビアンの全要素はSQの2042年診断点を収録し、全評価点の特異値、零方向、左右階数はJacobian_Summary.csvに収録する。
