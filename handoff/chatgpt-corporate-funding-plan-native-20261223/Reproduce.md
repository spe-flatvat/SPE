# 再現

依頼固定 0625c1f85c1a924cafc443338238e66a8346310f、先行Work 81ee12e2b4892bb6fef81c2ee1ce973ad9e6e732 および 74b448efc1d570eafb88ff2ef8e88adeac5421bb、Claude 9d4fd7aa4cb5cbb84d455bbbf2bf6198af728ec4。

1. Work固定版の Reproduce.md に沿ってROW資金調達までの実行ルートを作る。ステージ保持がない場合は、財政統合の Code/Prepare.sh と固定M21台帳から依存を回収する。固定の Fixed_Tax_Diagnostic.csv、BOJ_Heterogeneity_2026Q1.csv、SNA_FY2024_Corporate.csv を既存ランナー指定位置に戻す。先行Workおよび参照Workの生CSVはケース名を保持して別の runs に置く。
2. Code/AgentYear.patch を stages/bank_cb に patch --fuzz=0 -p1 で適用し、CorporateFunding.py、contract.py を同ディレクトリに置く。Code/Test_CorporateFunding.py とClaude固定版の tests_contract、tests_row、tests_ext、tests_intl、tests_plan、tests_prev を実行する。
3. Code/Run_Cases.sh に実行ルート、固定投資財価格Sources、固定銀行利息納品を渡す。末尾に実行名を列挙すると指定分だけ実行する。確定CSVと内側の実行ログを先に保存し、再試行は別の実行先に置く。全115系列の再計算は不要。
4. Code/Diagnose.py にROW Workの生runs、参照Workの生runs、出力先を渡す。 Code/Collect.py に新規runs、ROW Work生runs、参照Work Results、ROW Work Results、出力先を渡す。 Code/Build_HTML.py にROW Workの単体HTML、Annual.csv、新規HTMLを渡す。既存期中観測の Code/Test_HTML.py で表示の動作を検証する。
5. 保全は空のbareへ納品SHAを事後取得し、先行Work Code/Verify_Custody.py に bare、納品SHA、納品prefix、ローカル納品ディレクトリを渡す。
