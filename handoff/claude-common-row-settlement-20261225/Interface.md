# Interface
変更ファイル：`Code/NativeROW.py`（`clear_rows` のみ、差分 `Code/NativeROW.diff`、変更前 SHA256 6ae137c6…、変更後 3b48d059…）。他のステージ（AgentYear.py da8977f7…、NativeRebate.py 1f1ea770…）は2d14a183納品のまま。
スイッチ：環境変数 `SPE_ROW_CLR_LINEAGE_DIAG=ON`（既定OFF＝未設定）。診断専用・未採用。
挙動（ON時のみ）：ROW支払能力の「識別済み受取」に、CLR→ROW同一パス支払の国内由来按分を追加。release = min(w×Σpaid[CLR→ROW], Σpaid[国内4部門→CLR])、w = 国内由来/(国内由来 + ROW由来(ROW→CLR・旧債権回収))。excluded_cash はその分だけ減る。年末遅れ受取・期首制限残高・ROW債は不変。ROW_Capacity_Transactions の source 列は ON でも CLR を "unidentified" と表示する（release 額は ROW_Capacity.eligible_cash − 識別済み行の差で復元、Results/ROW_Deposit_Roll.csv の lineage_release_CLR）。
入出力：新規出力ファイルなし。既存の ROW_Capacity.csv（eligible_cash/excluded_cash/restriction_close）に反映。
診断：`python3 -I -B Code/rowsettle.py <RUNS_DIR> <OUT_DIR>`（ケース SQL/FL/N3L=OFF、SQN/FLN/N3N=ON、FLR=OFF回帰、FLN2=ON再実行）。
