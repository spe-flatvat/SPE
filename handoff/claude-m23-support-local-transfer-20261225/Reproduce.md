# Reproduce

環境：先行M23（54ac96cf）と同一（M22パッケージ＋e6e0b359累積差分＋先行M23 tax_policy。補完環境 Python 3.13.18 / numpy 2.5.3 / pandas 3.0.5 / scipy 1.18.1。固定Work環境との一致は主張しない）。
1. 先行M23適用済みステージのコピーに `bash Code/native_overlay/Apply_Overlay.sh <COPY>`（SHA検証→patch→SHA検証、新規コピーでバイト一致確認済）。
2. 逐次実行 `Run_Case.sh ROOT TAG POLICY [ENV=…]`：M0B SQ（全OFF）／SQLB SQ LAW／SQLG SQ LAW+LTG／SQLG2（反復）／FLG F LAW+LTG／N3LG N3 LAW+LTG。参照既存：M0, SQL, FL, N3L（先行納品、同一環境で実行済）。
3. `python3 -I -B Code/analyze.py RUNS_DIR Results`、支援金台帳 `python3 -I -B Code/support_ledger.py Results Annual_Cases(3ケース抽出).csv Results/Support_Ledger_Annual.csv`、`Code/checks.py Results/Checks.csv`。
4. 単体：`tests_m23b.py STAGE_DIR`（29/29）、`tests_m23.py STAGE_DIR`（53/53、先行）。
Raw CSVは格納しない（各約12MB×85）。
