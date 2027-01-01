# 再現手順

前提：正式v7.0の実行環境（handoff/chatgpt-v7-final-execution-20261231 の run.sh、または同等の組立）。1件の実行は一時的に約800MBを使う。今回は出力先をメモリ上の領域にし、2件並行で実行した。

1. 正式の手順で実行環境 ROOT を作る。
2. ROOT/stages/bank_cb を別に保存する。
3. `python3 -I -B code/apply_m25a.py ROOT/stages/bank_cb`（差分は code/M25A_switches.patch）。
4. code/jobs_all.txt の26件を、正式版の Run_Cases.sh で実行する。入力は正式版の inputs/。`GIT_DIR=ROOT/fiscal-source.git` を設定した。
5. `python3 -I -B code/compare.py <正式版のcode> <正式版生CSV> <研究版runs> <出力先>` で data/ の表を作る。

- code/fetch_raw.py は正式版の生CSVを索引から取得してSHA-256を照合する。code/jobs.py はジョブ一覧を作る。code/run.sh は実行コマンド。いずれも今回の作業場所のパスを含むので、環境に合わせて書き換える。
- 生CSVは raw/<タグ>/ に置いた。V0_ZERO_F は正式版の ZERO_F と全109点がバイト一致したため、重複格納していない（正式版の data/Raw_Index.csv を参照）。
- タグ：V0=切替OFF、H=住宅ローン0.8、N=現金目標1、HN=両方、H4=住宅ローン0.4、N5=現金目標0.5。
- 全ファイルのサイズとSHA-256は Manifest.csv。
