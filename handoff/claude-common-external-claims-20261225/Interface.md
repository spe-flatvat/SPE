# Interface
変更ファイル：`Code/NativeChoice.py`（`portfolio` の候補判定直後のみ、差分 `Code/NativeChoice.diff`、変更前 SHA256 014ce446…、変更後 9dc25ec3…）。他は 2d14a183／c7f4b62d 納品のまま（NativeROW.py 3b48d059…、AgentYear.py da8977f7…）。
スイッチ：環境変数 `SPE_EXT_HURDLE_WAIVER_DIAG=ON`（既定OFF＝未設定）。診断専用・未採用。
挙動（ON時のみ）：ROW（EXTERNAL_CLAIM）候補の decide 結果を ok=True、reason=OK とする。価格比1.0（額面）、資本・流動性上限、共通枠、記帳（BANK_PURCHASE）、優先順位は不変。評価減・保証・価格調整なし。
診断：`python3 -I -B Code/extclaims.py <RUNS_DIR> <OUT_DIR>`（OFF: SQL/FL/N3L、ON: SQW/FLW/N3W、FLR2＝OFF回帰、FLW2＝ON再実行）。
