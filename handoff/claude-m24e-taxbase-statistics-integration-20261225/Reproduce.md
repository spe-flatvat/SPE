# 再現手順（M24e）
前提：M22直接起動基盤＋M23〜M24cのオーバーレイに、本フォルダの `Overlay/` 3ファイルを適用（前後のsha256は `Config/Overlay_Ledger_M24e.csv`、`tax_policy.py` は M24 納品版 83b55278…）。実行は逐次のみ、Pythonは `-I -B`。1本の実行中だけ約800MBの一時領域を使う。M24dの原本は Commit `af199f4d…` の `handoff/chatgpt-work-m24d-taxbase-statistics-20261225/` から取得する。
1. 受領照合：M24dフォルダで `sha256sum -c SHA256SUMS`、続けて `Code/verify_m24d.py M24D_DIR Data/M24d_Observation_Check.csv`（openpyxl と pdftotext が必要）
2. 入力表：`Code/build_common_base.py M24D_DIR Data`。単体テスト：`Code/test_common_base.py STAGE Data/Common_Base_Input_IO2020_M24e.csv Data/F_Base_Input_EDU_UpperBound_M24c.csv`。静的試算：`Code/static_forecast.py RUNS STAGE Data/Static_Forecast_M24e.csv`
3. 実計算22本：`Logs/seq24f_run_order.sh`（環境変数と順序をすべて記載。`runcase.sh` は `Logs/runcase.sh`。パスは環境に合わせる）
4. 検査：`Code/m24e_checks.py RUNS STAGE` → `Code/annual.py RUNS Data Config/Cases.csv`（出力2件を `_M24e` 名へ変更）→ `Code/effects.py` → `Code/raw_hashes.py RUNS Data/Raw_CSV_Hashes_M24e.csv`
5. UI：`Code/Build_UI_M24e.py UI/Comparison_M24e_Standalone.html Results/UI_Data_M24e.json`（隣の M24c 納品フォルダを読む）。`?selftest` で25項目

スイッチ（すべて既定OFF）：`SPE_COMMON_BASE_CSV`、`SPE_COMMON_BASE_ALLOW_CANDIDATE=ON`、`SPE_COMMON_BASE_MODE=HOLD|TRUE`、`SPE_F_BROADEN_COMMON=EDU,RENT`、`SPE_F_BROADEN_CREDIT=ON`。
生CSVは格納していない。31ケースの個別SHA・サイズは `Data/Raw_CSV_Hashes_M24e.csv`。環境は補完環境（Python 3.13.18／numpy 2.5.3／pandas 3.0.5／scipy 1.18.1）で、固定Work環境ではない。
