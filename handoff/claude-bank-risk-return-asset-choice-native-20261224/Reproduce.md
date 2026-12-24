# 再現手順（過去64段の再構築は不要）
1. M22固定パッケージ 9a968817 の `Setup.sh ROOT` で新規環境を構築（固定版依存が取得できない場合は前回 ad9428fc の補完環境。pypi.org は拒否されるため迂回しない）。
2. 固定ステージを**複製**して差分適用: `bash Code/native_overlay/Apply_Overlay.sh COPY_OF_ROOT/stages/bank_cb`（原本SHA確認→patch→expbank.py追加→結果SHA確認。差分は前回E/A＋今回Bの累積）。本納品では、stages 以外を原本ROOTへリンクした別ROOTを使った。
3. 各ケースは**順に1本ずつ**実行（並列は fiscal-source.git の共有で失敗）:
   - `bash Code/native_overlay/Run_Case.sh ROOT B0`
   - `bash Code/native_overlay/Run_Case.sh ROOT B SPE_BANK_RISK=BOOKED`
   - `bash Code/native_overlay/Run_Case.sh ROOT BF SPE_BANK_RISK=BOOKED SPE_BANK_RISK_PD=FLOOR`
   各約2分。出力は ROOT/runs/X_<タグ>、実行秒は ROOT の親ディレクトリの times.txt（（`TAG exit=0 sec=N` の行）を analyze.py が読む。
4. `python3 -I -B Code/tests_br.py`、`python3 -I -B Code/tests_eb.py`、`python3 -I -B Code/analyze.py ROOT/runs Results`（B0・B・B2・BF と、比較用に R0・E・A・EA の実行ディレクトリが必要）、`python3 -I -B Code/checks.py Results/Checks.csv`。
期待: B0は前回基準と85/85バイト一致、Bの再実行は85/85バイト一致、各ケース2026–2055。
