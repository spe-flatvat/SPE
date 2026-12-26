# M24ac 再現手順

1. 基準は M24ab 固定納品 `0bca2a04662495b10190a5c752289cddd01d26b9` の実行段（M24aa の段に M24ab の `Overlay/` を適用した状態）。
2. 本納品 `Overlay/` の3ファイル（NativeROW.py・NativeROWFunding.py・CashBridge.py）をその段へ上書きする。差分は `Code/Diff.patch`。
3. `Config/Jobs.txt`（1行＝TAG 政策 環境変数。`ROWMODE=CASH` はROW資金経路の指定）を `Code/seqac.sh <jobsの絶対パス> 2` で実行する。ランナー内のパスは本実行環境のもの。
   MQ／MF／MN はM24aa、KQ／KF／KN はM24abの実行を再利用。実行時のフォルダ名は一部 `AC_` なしで作成後に改名した（出力内容はTAGに依存しない）。
4. 納品ディレクトリ直下で順に実行する。

       python3 -I -B Code/analyze.py <runs>
       python3 -I -B Code/checks.py <runs>

- `AC_CSLQ` は収束せず出力がない（`Config/Jobs.txt` 最終行）。停止箇所は2026年の初期年、`NativeROW.py` の "ROW gross clearing did not converge"。
- 生の実行CSVは格納しない。ハッシュは `Results/Raw_Run_Hashes.csv`。
- 実行環境は補償環境（Python 3.13.18／numpy 2.5.3／pandas 3.0.5）。固定Work環境3.12.16との一致は主張しない。
