# 原本保全

この納品ディレクトリの原本集合、サイズ、実バイトSHA-256は `Manifest.csv` と `SHA256SUMS.txt` に記録する。固定納品の事後取得は新規bareリポジトリで行い、`Code/Verify_Custody.py` で原本集合、各サイズ、SHA-256を照合する。事後照合の実行結果は納品コミットを参照する別コミットの `Custody.csv` に記録する。
