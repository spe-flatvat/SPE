# 固定Commitからの事後取得照合（M24as）

このファイルは照合の記録で、`Manifest.csv`・`SHA256SUMS` の対象外。

- 照合した Commit：`96b9449ea03f4a933e48df7a609f77e60fec90d1`
- 方法：新しい空のディレクトリへ取り直し（部分クローン）、実バイトを読んで照合した。
- `SHA256SUMS`：8,491件すべて一致（不一致0）。
- `Manifest.csv`：8,490件のサイズと SHA-256 が一致。
- `Raw/` とM24arの `Results/Raw_Run_Hashes.csv`：8,467ファイルすべて一致。
- 判定：上記の範囲で CUSTODY PASS（固定版からの再生成物の保全。M24arの原本の回収ではない）。
- 自己照合であり、独立検算ではない。
