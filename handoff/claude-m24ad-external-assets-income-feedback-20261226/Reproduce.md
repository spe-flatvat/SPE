# M24ad 再現手順

1. 基準は M24ac 固定納品 `d3f2d40c2d7eb2e4d8a547174d578a3917947454` の実行段（M24abの段に M24ac の `Overlay/` を適用した状態）。
2. 本納品 `Overlay/` の4ファイル（NativeROWFunding.py・CashBridge.py・NativeCredit.py・NativeROWCapacity.py）を上書きする。差分は `Code/Diff.patch`。
3. `Config/Jobs.txt`（1行＝TAG 政策 環境変数）の `AD_` 行を `Code/seqad.sh <jobsの絶対パス> 2` で実行する。ランナー内のパスは本実行環境のもの。
   ほかの行は M24ab・M24ac の実行を再利用。`Config/Cases.csv` が各ケースの役割を示す。
4. 納品ディレクトリ直下で順に実行する（<runs> は X_<TAG> を含むフォルダ）。

       python3 -I -B Code/analyze.py <runs>
       python3 -I -B Code/checks.py <runs>

切替（すべて既定OFF）：`SPE_ROW_FA_ALLOC=SECTOR`（`SPE_ROW_FA` が必要）、`SPE_ROW_FA_SHARES`、`SPE_ROW_FA_MIX`、
`SPE_ROW_FA_YIELDS`、`SPE_ROW_FA_NET`。

生の実行CSVは格納しない。ハッシュは `Results/Raw_Run_Hashes.csv`。`AD_TRQ`（〜2034年の試走）は比較表に使っていない。
