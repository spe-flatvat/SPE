# M-25f 独立再実行手順

固定ソースはM-25e ddc41a6dc861d81174cc5e618e814e7e4414f5c6 の handoff/claude-m25e-integrated-circulation-20270101/、v7.0 d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74 の engine/m24_v7_candidate/、正式基底 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1 の engine/m24_v1/。GitHubの各パスを固定コミットから個別取得する。

1. 固定版の索引でM-25eの適用スクリプト・設定・比較対象を確認する。Verify_Inputs.py は取得した原本だけを照合する。正式・直前研究の比較原本は references/v7/CASE/ と references/m25b/CASE/ に区分し、M-25bのManifest.csvは references/m25b/ に置く。
2. 正式M24の `bash run.sh setup NEW_RUNTIME` を固定版の環境要件で実行する。Setup_Verification.logは作業環境での依存検査ログ。Setup_Git_Adapter.shはGit部分クローンの固定オブジェクトを再利用した場合の取得用補助。通常は正式Setupから直接取得できる。
3. `bash Run_Independent.sh NEW_RUNTIME V7 M24 M25E OUTPUT 8`。OUTPUTは既存の空ディレクトリ。正式対照のケース条件は複合6ケースを正式Representative.txtと比較し、平穏6ケースはM-25e固定設定を用いる。研究OFFはパッチ済みstageに研究スイッチを追加せず6複合ケースを実行する。i028のHBX／HBSは固定設定を使用する。
4. `python Verify_Independent.py NEW_RUNTIME/runs M25E references OUTPUT`。今回は遅い平穏対照と並行できるよう、研究ランタイムを別ルートに構築し、固定差分を照合後、i028・候補・OFFを1つのケース表で最大7並列実行した。検算には両ルートの受理出力を統合した。検算プログラムはM-25eの自己検査コードを呼び出さず、生CSVの受理年度とモデルの勘定を独自に再集計する。指定した固定版から取得した参照CSVのみ直接比較する。
5. 生CSVは元バイトを保持し、件数・サイズ・SHA-256を原本索引で確認する。ログのexitと受理年度を合わせて判断する。HBXの期待停止を成功ケースの完走判定に混ぜない。
