# 納品原本と検証順

- Original/ 10件の公式原本。Sources.csvに公式取得URL、表名、取得日、サイズ、SHA-256。
- Data/ 6件の分野別CSV。Diagnostics/ 1件のM24c上限診断入力。
- Identification.csv 未識別項目と接続位置。Report.md 結果と裁定留保。Claude_Handoff.md Claude用手順。
- extract.py 観測値の抽出・換算。verify_sources.py 公式原本照合。verify_adapter.py 固定M24cアダプタ試験。
- Verification.log 検証実行結果。SHA256SUMS 本ファイルを含むハッシュ一覧。SHA256SUMS自身の実バイトは固定コミットからの事後照合の対象。
