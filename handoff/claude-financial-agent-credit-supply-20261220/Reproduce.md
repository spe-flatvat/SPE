# 再現手順
固定入力: Work 79bda945（先行ON Results）、95002c9a（Sector_Ledger）、881cee67（最新結合ON：Corporate_Sectors、Latest_JOINT_Transactions）、6d68061c（一次統計抽出）。
```
sh Code/Run.sh <79bda945 Results> <95002c9a Results> <881cee67 Results> <6d68061c .../Data/Extracted>
```
build_fin_inputs → run_fin → finalize_fin → test_fin → make_fin_vectors/check_fin_vectors の順（python は `-I -B`）。再実行でResults・Dataの全CSV/JSONがバイト一致することを確認済み。
