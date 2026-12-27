# 固定Commitからの事後取得照合（M24at）

- 対象Commit：`7e8dc8b25233a890c640c945577b434c24f90d72`（`work/claude-handoff`）
- 方法：新しい空のリポジトリに当該Commitを取得し、本フォルダを展開して実バイトを照合
- 実施：2026-12-28 00:25 JST
- SHA256SUMS：9,964件すべて一致
- Manifest.csv：9,963件、サイズとSHA-256の不一致0
- 生CSV 8,573件は `Results/Raw_Run_Hashes.csv` とも一致（コミット前の照合）
- 本ファイルは照合後に追加したため、Manifest と SHA256SUMS の対象外です。
