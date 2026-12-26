# M24ab 再現手順

1. 基準は M24aa 固定納品 `1544fe285d768c084dc5cddba0df3c23a880dbc4` の実行段（M24aaの `Overlay/` を適用した状態）。
2. 本納品 `Overlay/` の4ファイルをその段へ上書きする。差分は `Code/Diff.patch`。
3. `Config/Jobs.txt`（1行＝ TAG 政策 環境変数。`END=年` は打切り）を `Code/seqab.sh <jobsの絶対パス> 2` で実行する。ランナー内のパスは本実行環境のもの。
   MQ／MF／MN はM24aaの実行を再利用。MCGQ は保護の初版（閾値 −1e-6）での実行、DBGQ は一時出力を入れた版での実行で、本納品のコードでは同じ出力にならない。
4. 納品ディレクトリ直下で順に実行する。

       python3 -I -B Code/analyze.py <runs>
       python3 -I -B Code/checks.py <runs>

- `Data/Convergence_*_M24ab.csv` は実行ログ（`Execution.log`）から抽出した。
- 生の実行CSVは格納しない。ハッシュは `Results/Raw_Run_Hashes.csv`。
- 実行環境は補償環境（Python 3.13.18／numpy 2.5.3／pandas 3.0.5）。固定Work環境3.12.16との一致は主張しない。
