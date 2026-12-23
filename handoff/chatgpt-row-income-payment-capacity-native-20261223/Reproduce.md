# 再現

固定依頼 `0afffc45aa490b55f0b86ff397623cb27886ac49`、固定Work `8071c60047ed48bf1e25fea343e741fa41e6121e`、固定Claude `a7fe745c079f23a93c91f368a4020491e8e10979`。入力原本は各手順で固定SHAから取得し照合する。8主条件の固定規則の受取源照合には、Code/Audit_Cases.txt を同じランナーと AUDIT で使用する。

1. 固定Workの再現手順に従い M21固定依存と bank_cb を復元する。初期段階は銀行信用の Stage.sh、家計、クロス主体損失、銀行中銀の各 Stage.sh の順。後段パッチは `Code/Stage_Updates.sh` に記載の順序で適用する。
2. `Code/{AgentYear,NativeROW,Finance,RowCashTrace,CashBridge,NativeROWFunding}.patch` を bank_cb へ `patch --fuzz=0 -p1` で当て、`Code/{rowcap,NativeROWCapacity}.py` を同所に置く。
3. `python -B Tests/Test_Capacity.py "$root/stages/bank_cb"` を実行。固定Claudeの11本の `tests_*.py` を実行する。
4. `bash Code/Run.sh "$fixed_work/Code/Run.sh" "$root"` で新規候補を起動する。代表OFFおよび観測用AUDITは同じ固定Workランナーに `ROFF N3 BOTH CASH 1 BOTH 0 0 2055 A` および `RAUDIT N3 BOTH CASH 1 BOTH 0 0 2055 A` を個別に渡し、AUDITのみ `SPE_ROW_CAPACITY=AUDIT` を指定する。
5. `python -B Code/Collect.py "$root/runs" "$fixed_work/Results" Results` で確定年次を整理。 `python -B Code/Explain_Receipts.py "$root/runs/ROFF" Results` で固定規則の受取内訳を再集計する。
6. `python -B Code/Build_HTML.py "$fixed_work/Comparison_Standalone.html" Results/Annual.csv Results/Execution.csv Comparison_Standalone.html`。Nodeで全系列×指標を試験し、`Tests/Test_Browser.py` にHTMLと新規完走系列数を渡してChromiumで確認する。
7. 空bareに固定納品SHAを取得し、`python -B Code/Verify_Custody.py BARE COMMIT PREFIX DELIVERY` で保全を照合する。

追加の2041年診断は `SPE_ROW_PROGRESS=1 SPE_ROW_CAPACITY=ON bash "$fixed_work/Code/Run.sh" "$root" < Code/Probe_Case.txt`。進捗表示だけを追加し、2041年で打ち切る。
