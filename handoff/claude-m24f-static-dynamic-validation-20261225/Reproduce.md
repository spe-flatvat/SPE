# 再現手順（M24f）
前提：M24e納品のオーバーレイを適用した直接起動基盤に、本フォルダの `Overlay/AgentYear.py`・`CommonBase.py`・`TaxAudit.py` を適用（前後のsha256は `Config/Overlay_Ledger_M24f.csv`）。逐次実行のみ、Pythonは `-I -B`。
1. 実計算34本：`Logs/seq24g_run_order.sh`（環境変数と順序を記載。`Logs/runcase.sh`。パスは環境に合わせる。入力表はM24e納品の `Data/`）
2. 受領以降、本フォルダの直下で順に：
   - `Code/annual.py RUNS Data Config/Cases.csv`（出力2件を `_M24f` 名へ変更）
   - `Code/checks.py RUNS STAGE`
   - `Code/effects.py RUNS`、`Code/extras.py RUNS`
   - `Code/raw_hashes.py RUNS Data/Raw_CSV_Hashes_M24f.csv`
   - `Code/Build_UI_M24f.py UI/Comparison_M24f_Standalone.html`（隣のM24e納品を読む。`?selftest` で162項目）
スイッチ（すべて既定OFF）：`SPE_TAX_AUDIT=ON`、`SPE_CF_COMMON_TAX=SEP|OFF`、`SPE_CF_COMMON_PRICE=SEP|OFF`。
