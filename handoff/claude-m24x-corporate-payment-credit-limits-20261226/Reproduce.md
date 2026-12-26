# M24x 再現手順

1. 基準はM24w固定納品 `33d59cdf489790751cba548183fa6eb9ef31ee88` の実行段（銀行・日銀段）。
2. `Overlay/` の5ファイルをその段へ上書きする。変更点は `Code/Diff.patch`。
3. `Config/Jobs.txt`（1行＝ TAG 政策 環境変数）を `Code/seq24x.sh <jobsの絶対パス> 2` で実行する。ランナー内のパスは本実行環境のもの。
4. 納品ディレクトリ直下で、順に実行する。

       python3 -I -B Code/analyze.py <runs>
       python3 -I -B Code/checks.py <runs>
       python3 -I -B Code/raw_hashes.py <runs> <出力CSV>

- `Config/Cases.csv`：比較に使うケース（origin＝M24wは既存出力の再利用）。`XRG2` は切替なしの回帰用で `TRQ2` と比較する。
- `Code/trace.py <TAG…>`：年次の上限と未払の確認用。
- 生の実行CSVは格納しない。ハッシュは `Results/Raw_Run_Hashes.csv`。
