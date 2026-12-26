# 再現手順（M24w）

環境：代償環境（Python 3.13.18 / numpy 2.5.3 / pandas 3.0.5）。固定Work環境（3.12.16）ではありません。

1. M24v納品（a21480c6）の再現手順どおりに実行段を用意する（M24vの `Overlay/` の4ファイル）。**M24wで追加・変更したモデルコードはありません**（切替はM24mの `InvestFunds.py` とM24oの日銀貸付で、実行段に入っています）。
2. `Config/Jobs.txt`（24本）を `Code/seq24w.sh <Jobsの絶対パス> 2` で実行する。パスは本環境のもの（/home/claude/m22w）。
   - AQR0・AFR0・ANR0・AQG0・AFG0・ANG0 はM24vの固定設定の再利用（本作業では再実行していない出力を読んだ。WREGはAQR0の再実行）。
3. 納品ルートで（いずれも `python3 -I -B`）：`Code/analyze.py <RUNS>`、`Code/checks.py <RUNS>`、`Code/raw_hashes.py <RUNS> Data/Raw_CSV_Hashes_M24w.csv`。
   - 年次の追跡表は `Code/trace.py <タグ>...`。
