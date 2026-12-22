# 再現

固定依頼 5a409482339a1afc30e9fe294ab8ae6be36fcda5、基準Work 74b448efc1d570eafb88ff2ef8e88adeac5421bb、Claude 772436150277db453d4cc390b1bbe1cd6c5cbf89。基準Workの Reproduce.md で最新観測まで適用済みの実行ルートを組み立てる。基準Workの生CSVを保存した runs を旧基準パスとする。新規ステージを別の実行ルートへ複製する。

1. Code/Native.patch を新規ルートの stages/bank_cb へ patch --fuzz=0 -p1 で適用する。
2. Code/NativeROWFunding.py、rowfund.py、extacct.py を同じ stages/bank_cb に置く。固定FCE Codeと当該ステージをPYTHONPATHに追加し Code/Test_NativeROWFunding.py を実行する。Claude固定版で tests_row、tests_ext、tests_intl、tests_plan、tests_prev を実行する。
3. Code/Run_Cases.sh に新規実行ルート、固定投資財価格Sources、固定銀行利息納品を渡す。末尾に実行名を列挙すると該当ケースのみ起動する。Cases.csv 記載の購入希望額を使う。完了済みのCSVを保全し、同一実行名で再起動する場合は別の空の実行先を用意する。
4. Code/Collect.py に新規 runs、旧基準 runs、最新Work Results、出力先を渡す。Code/Build_HTML.py に最新Work Comparison_Standalone.html、出力 Annual.csv、新規HTMLの順に渡す。期中観測の Test_HTML.py で新規HTMLを試験する。
5. 固定納品の保全は空bareへ当該コミットを取得し、先行ROW決済観測の Verify_Custody.py に bare、commit、prefix、納品ディレクトリを渡す。
