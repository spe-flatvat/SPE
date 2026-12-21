# 原本保全

納品ファイルの集合、個別サイズ、SHA-256を `Manifest.csv` と `SHA256SUMS.txt` で確認する。固定納品コミットを空のbareリポジトリへ事後取得し、`Code/Verify_Custody.py` で固定ツリーと引渡し原本を照合する。事後照合結果は固定納品コミットを参照する追補 `Custody.csv` に記録する。
