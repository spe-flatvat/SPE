# 固定Commitからの事後取得照合（自己照合。独立検算ではない）

- 固定Commit：`990f3906b00ad9e8817e0d922f7f8b4aa6f7ae16`（`work/claude-handoff`）
- 方法：新しい空のリポジトリへGitHubから当該Commitを取得し、本フォルダを展開。
- 結果：`Manifest.csv` の5457ファイル（375,268,472バイト）が、サイズ・SHA-256とも全て一致。
- `Manifest.csv`、`SHA256SUMS`、本ファイルは目録の対象外。
