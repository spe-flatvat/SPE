# M24z 再現手順

1. 基準はM24y固定納品 `aaf998a6f108e62aafb19d2d58191006b358bd09` の実行段（銀行・日銀段。`claude-m24y-...` の `Overlay/` を適用した状態）。
2. `Overlay/` の2ファイルをその段へ上書きする。差分は `Code/Diff.patch`。新しい値 `SPE_BANK_RECV=NOPAYER` は既定OFF。
3. `Config/Jobs.txt`（1行＝ TAG 政策 環境変数）を `Code/seq24y.sh <jobsの絶対パス> 2` で実行する（10本）。ランナー内のパスは本実行環境のもの。
   X0Q/F/N は M24x の既存実行を再利用（再生成する場合は M24y の Jobs から `SPE_BANK_CFC`・`SPE_BANK_BOOK` を除く）。
4. 納品ディレクトリ直下で順に実行する。

       python3 -I -B Code/analyze.py <runs>
       python3 -I -B Code/checks.py <runs>
       python3 -I -B Code/raw_hashes.py <runs> <出力CSV>

- `Data/Opening_Mapping_M24z.csv`・`Data/Source_Ledger_M24z.csv` は一次統計抽出値の手入力表（出所欄参照）。
- 回帰：`ZREG`↔`X0Q`。
- 生の実行CSVは格納しない。ハッシュは `Results/Raw_Run_Hashes.csv`。
- 実行環境は補償環境（Python 3.13.18／numpy 2.5.3／pandas 3.0.5）。固定Work環境3.12.16との一致は主張しない。
