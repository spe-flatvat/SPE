# 原本保全

固定納品の原本集合、個別サイズ、SHA-256をManifestとSHA256SUMSに記録する。事後取得は空bareリポジトリから行い、`Code/Verify_Custody.py` で固定コミットの原本集合と実バイトを照合する。照合結果を別コミットのCustody.csvに格納する。
