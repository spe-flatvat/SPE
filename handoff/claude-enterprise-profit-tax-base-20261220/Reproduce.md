# 再現手順
前提: Python3 + pandas/numpy。入力は固定Git原本から取得（Work 79bda945 Results=先行ON対照、Work 95002c9a Results=統合ケース、SNA抽出 6d68061c Data/Extracted）。
```
sh Code/Run.sh <79bda945 Results> <95002c9a Results> <6d68061c .../Data/Extracted>
```
順に build_inputs → run_analysis → finalize → test_bridge → make_vectors/check_vectors を実行しLogsへ出力する。python は `-I -B`。2回実行して Results の全CSVがバイト一致することを確認済み。
