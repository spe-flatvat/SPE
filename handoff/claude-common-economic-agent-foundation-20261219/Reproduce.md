# 再現手順
1. 固定入力（B12-12, commit `2812582f56f0e9e2cf564cf3c00732934c14c6db`, `handoff/rp024-b12-12-integrated-full-series-20261219/`）を `git fetch --no-tags https://github.com/spe-flatvat/SPE 2812582f56f0e9e2cf564cf3c00732934c14c6db` で取得し展開。使用4ファイルの SHA-256 は `Data/Input_Identity.csv`。
2. `python3 -I Code/run_all.py <B12-12ディレクトリ> <この配信ディレクトリ>`（Python 3.13, numpy, pandas。約2秒）。
3. Results/ が上書き再生成される（同一入力で同一値）。判定は `Results/Identity_and_Test_Results.csv`、許容誤差はスクリプト先頭に宣言（台帳 1e-8兆円／再現 1e-6兆円）。
4. 統計は `Data/Source_Ledger.csv` の URL から再取得（日銀資金循環の一次XLSX・内閣府SNA・法人企業統計は本ビルドで二次報告または未取得。再配布不可の原本は同梱せず取得手順のみ）。
