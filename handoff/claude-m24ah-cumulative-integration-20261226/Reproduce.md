# 再現手順（M24ah）

前提：Linux、bash、git、Python 3.13、numpy、pandas（版は `Ledger/Environment.md`）。UI検査は Node、Playwright、Google Chrome。

1. 固定基盤を新しい場所に作る。`PKG`＝リポジトリの `handoff/chatgpt-m22-integrated-runtime-20261224`。
   ```
   SPE_GIT_URL=<SPEのURLかローカルclone> bash $PKG/Setup.sh $ROOT
   ```
2. 実行ステージを本納品のものに置き換える（`$ROOT` は手順1で作った新しい場所）。
   ```
   rm -rf $ROOT/stages/bank_cb
   cp -r Runtime/bank_cb $ROOT/stages/
   ```
3. 実行する（1ケース約80秒。2並列）。
   ```
   bash Repro_Code/repro.sh $PKG $ROOT Config/Jobs.txt Config 2
   ```
   `Config/Jobs.txt` は34行。G01–G10とG12は停止するのが期待値（`Results/Guard_Tests.csv`）。
4. 出力のハッシュを `Results/Raw_Run_Hashes.csv` と照合する（`$ROOT/runs/X_<TAG>/*.csv`）。
5. 集計・検査・UI。
   ```
   python3 -I -B Code/analyze.py $ROOT/runs <出力先> <repo>/handoff/claude-m24-policy-consistency-f-decomposition-20261225/Data/Raw_CSV_Hashes_M24.csv
   python3 -I -B Code/build_ui.py <出力先>
   cd <出力先> && node <このフォルダ>/Code/ui_check.js
   ```
   `analyze.py` は版間差の比較に M24ae・M24af・M24ag の実行結果（`AE_*`、`AF_*`、`AG_*`）も読む。先に各固定納品の `Reproduce.md` で作り、同じ `runs` に置く。`<出力先>/Data` と `<出力先>/Results` は先に作る。

自己確認（独立検算ではない）：別の新規 `$ROOT` で手順1–3を行い、AH_SQ と AH_N3 の104ファイルが一致した。手順4–5の別環境での再実行はしていない。

`Code/seqah.sh` は本納品を作ったときの実行行の原本（固定パスを含む。再現には `Repro_Code/repro.sh` を使う）。
