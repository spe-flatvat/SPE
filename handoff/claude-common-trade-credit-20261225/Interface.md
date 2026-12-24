# Interface
コード変更なし。経済挙動・既存診断スイッチ（SPE_ROW_CLR_LINEAGE_DIAG、SPE_EXT_HURDLE_WAIVER_DIAG）は既定OFFのまま。
追加物：`Code/test_trade.py`（既存 NativeTrade.settle の手計算期待値T1–T7、`python3 -I -B Code/test_trade.py <STAGE_DIR> <OUT.csv>`）、`Code/tradeform.py`（年次貿易台帳・回収ageing・検査、`python3 -I -B Code/tradeform.py <RUNS_DIR> <OUT_DIR>`、入力 X_SQL/FL/N3L/SQN/FLN/N3N/SQW/FLW/N3W）。
接続点（確認のみ）：AgentYear（ROW決済・外部金融）、NativeTrade.settle（信用条件）、NativeROW/NativeROWCapacity（ROW支払）、NativeExternal（E2）。
