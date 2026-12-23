# 再現

固定依頼 a66cfcdacfd692121bc23c8e28f62802b2cd7f64、固定Work 29c2e60d4d45992a995a09b906f81654eedd4a6c、固定Claude cdf8d447a8a60a94dd635098e27587fd2a09045f。

1. 各固定納品の SHA256SUMS.txt を照合。固定Workの手順で候補A・ROW支払能力・固定FCEまで構成する。
2. bank_cb へ Code/{AgentYear,CashBridge}.patch を fuzz=0 で適用し、Code/{SSInstitution,ssalloc}.py を置く。Code/ssalloc.py は固定Claude原本。既存の NativeSS、ss_funds、制度配賦表を維持する。
3. `SPE_SS_INSTITUTION=S1 SPE_ROW_CAPACITY=ON bash "$prior_runner" "$root" < Code/Probe_Cases.txt` で2040年まで。長期は同じコマンドで Code/Cases.txt。代表OFFは `SPE_ROW_CAPACITY=ON` のみで Code/OFF_Case.txt を渡す。
4. `python -B Code/Collect.py "$root/runs" "$prior_root/runs" "$fixed_work/Results" Results`。記録は `python -B Code/Record_Execution.py "$root" Results`。
5. `python -B Code/Build_HTML.py "$fixed_work/Comparison_Standalone.html" Results/Annual.csv Results/Execution.csv Comparison_Standalone.html` を実行。Tests/Test_UI_Counts.py と Tests/Test_HTML.py で検証する。
6. 空bareへ固定納品を取得し `python -B Code/Verify_Custody.py BARE COMMIT PREFIX DELIVERY` で照合する。
