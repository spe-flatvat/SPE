# B12-13 静的診断の再現手順（新規ネイティブ実行なし）
1. 固定Commit（依頼 `8ec1b2f5…`、B12-12 `2812582f…`、Claude B12-12 `868306a0…`、B10-5 `e841d10f…`、B10-4 `c8c7f178…`）をローカルcloneへ取得。B12-12の68原本を空ディレクトリに展開（SHA256SUMS照合）。
2. 入力ルート `in/` に T12（B12-12原本）、C12（Claude B12-12原本）、REPO（clone）をリンク。
3. `python3 -I Code/Diag13.py <in> Results`（約数秒）。入力はCSV・固定コード文字列のみ。ネイティブ実行・感度・反実仮想なし。
4. 閾値: 零判定1e-9、『極小』0.05兆円未満（診断用の分類閾値）、再構成の許容1e-6。事後に緩めない。
5. 結果: Results/Checks.csv（27項目）、Allocation_Binding_*.csv、Recovery_Stall_*.csv ほか。初回実行の自作側不備は Logs/Checker_initial_notes.log。
