# 事後照合記録

- 照合対象の固定Commit：`5ac3406d5d8a0bd8b6827eca528c66f2b29028ca`（branch `work/claude-handoff`）
- 方法：新しい空のリポジトリへ同Commitを取得し、実バイトのSHA-256とサイズを照合した。
- 結果：`Manifest.csv` の3,350件すべて一致（不一致0、合計251,453,961バイト）。`SHA256SUMS` も一致。
- `Manifest.csv` SHA-256：`52cbc2397f1132ba2c3393583641af50ea5281fb327251d925d8befc9d14aa7b`
- `SHA256SUMS` SHA-256：`35bd9f6c038fd35073cf9b57c39fa272db5f6e9b8f180b34605675d0426f45f1`
- `Report.md` SHA-256：`b7e644af1664b66a4e22027f1c6308f65d68320ee8f3dac7cee8421ca5d62233`
- 本記録はManifestの作成後に追加したため、Manifestには含まない。
- 格納していないもの：対照3本の生出力（M24atの生出力とバイト一致。`CTL_Identity_Check.csv`）、各ランの作業用ディレクトリと検査の中間JSON。
- これは自己照合であり、独立検算ではない。
