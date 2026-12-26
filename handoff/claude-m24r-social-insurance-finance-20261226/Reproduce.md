# M24r 再生成手順
前提：M24q 納品（11297a65…）の Reproduce.md で用意する直接実行環境（stage `bank_cb`）。補償環境 Python 3.13.18 / numpy 2.5.3 / pandas 3.0.5（固定 Work 環境 3.12.16 ではない。固定原本とのバイト一致は主張しない）。
1. M24q の Overlay を stage に置いた後、本フォルダ Overlay/ の AgentYear.py・CashBridge.py・NativeSSFinance.py を上書き。
2. `Code/seq24r.sh <Config/Jobs.txt の絶対パス> 2`（作業パスは実行環境に合わせる。Jobs の各行は「タグ 政策 環境変数…」）。PBX*・HPD* は M24o/M24q の固定設定（Config/Cases.csv）で再生成。
3. 本フォルダ直下で `python3 -I -B Code/analyze.py <runs>`、`python3 -I -B Code/checks.py <runs>`、`python3 -I -B Code/raw_hashes.py <runs> Data/Raw_CSV_Hashes_M24r.csv`。
4. 生CSVは未格納。Data/Raw_CSV_Hashes_M24r.csv と照合する。
R3（記録修正前後の一致）は修正前出力（X_P*）がある場合だけ実行される。実施結果は Results/Checks.csv に残し、修正前の生出力は容量のため削除した。
追加スイッチ（すべて独立・既定OFF・未採用）：SPE_SS_STATE_LINK=ON / SPE_SS_PREMIUM_BALANCE=MED_LTC / SPE_SS_BENEFIT_LINK=FUNCTION / SPE_SS_NONMARKET_ALLOC=ADMIN
