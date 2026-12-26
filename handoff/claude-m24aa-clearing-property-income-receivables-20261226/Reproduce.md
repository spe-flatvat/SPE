# M24aa 再現手順

1. 基準は M24z 固定納品 `e63bcfa11835d62fc679548051316ee0e117cbbc` の実行段（銀行・日銀段に M24z の `Overlay/` を適用した状態）。
2. 本納品 `Overlay/` の4ファイル（`NativeClearing.py` は新規）をその段へ上書きする。差分は `Code/Diff.patch`。
3. `Config/Jobs.txt`（1行＝ TAG 政策 環境変数。`END=年` は打切り）を `Code/seqaa.sh <jobsの絶対パス> 2` で実行する。ランナー内のパスは本実行環境のもの。
   ZQ/ZF/ZN は M24z の実行を再利用（再生成する場合は M24z の手順）。`MCQ`・`MCF`・`MCN`（30年）は非収束で止まる行。
4. 納品ディレクトリ直下で順に実行する。

       python3 -I -B Code/analyze.py <runs>
       python3 -I -B Code/checks.py <runs>

- 全OFF回帰：`AAREG`↔`ZQ`、`AAREGF`↔`ZF`、`AAREGN`↔`ZN`。
- 生の実行CSVは格納しない。ハッシュは `Results/Raw_Run_Hashes.csv`。
- 実行環境は補償環境（Python 3.13.18／numpy 2.5.3／pandas 3.0.5）。固定Work環境3.12.16との一致は主張しない。
