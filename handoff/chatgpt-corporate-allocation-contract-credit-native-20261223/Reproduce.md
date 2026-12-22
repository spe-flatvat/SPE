# 再現

固定Work 75a59408ed58b0b492ee4b2b83de52afb68eec96 の再現手順で従前ステージを構成する。既定OFFの診断パッチは任意。候補Aは Code/{NativeCredit,AgentYear,Intraperiod}.patch を bank_cb へ patch --fuzz=0 -p1 で適用し、alloc.py と ContractPriority.py を置く。既存の5年R2コホートと企業資金計画を利用する。旧債回収や新規借入の二重加算を避けるため、試行元本を戻し、総借入と期末ROW受取を除いた預金に、同行の実払設備向け外部現金だけを戻す。同年試行を年次の元の受諾基準で評価する。

```bash
bash Code/Run.sh "$root" < Code/Cases.txt
python -B Code/Collect.py "$root/runs" "$fixed_workingcapital/Results/Annual.csv" Results
python -B Code/Build_HTML.py "$fixed_convergence/Comparison_Standalone.html" Results/Annual.csv Results/Execution.csv Comparison_Standalone.html
```

保全は固定納品版を空bareで取得し Code/Verify_Custody.py を使用する。

SQの2042年は別の作業ルートで再実行する。候補Aの上に固定Workの観測用 AgentYear.patch を適用し、ConvergenceTrace.py と convdiag.py を置く。演算候補と射影はOFF。次の診断は2042年で意図的に止める。

```bash
bash Code/Run.sh "$diagnostic_root" < Code/Diagnostic_Cases.txt
python -B Code/Compare_SQ_Trace.py "$diagnostic_root/runs/ASQ_TRACE/Convergence_2042.jsonl" "$fixed_convergence/Results" Results
```

Comparison_Standalone.html は旧HTMLへ候補Aの年次CSVを追加する。既存の表示試験は期中資金循環固定納品の Code/Test_HTML.py を再利用する。
