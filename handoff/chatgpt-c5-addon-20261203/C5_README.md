# SPE C5｜需要・供給分解の出力用add-on

固定感度24ケース・720行（2026–2055、A／C、四つの共通非労働成長経路、SQ／F／N3）から年次CSVと比較HTMLを生成した。F／N3の480行をClaude分解原本と照合し、SQは比較基準として差分ゼロを付与した。Python実行環境でClaude Sens_Run.pyを固定6ffd83bb2ce4944ea59690b63e93aca1f6826c40のworktreeに対して実行し、別途生成したトレースからC5を再計算。全720行の数値差は最大1.55e-15兆円、試験4件PASS。固定CSV由来の成果が配布版。M20のファイル、既存ランナー、C4に変更はない。

## 実行方法

Colabでは C5_Colab.ipynb を開いてコードセルを1回実行する。コードと設定を内蔵し、GitHubの固定SHAから2原本を取得してCSVとHTMLを生成する。追加Python依存はない。セル本体はLinuxでクリーンなGit取得から実行し、配布版2成果との実バイト一致を確認済み。Google提供のColabランタイム上での実行は未確認。

Python 3.10以上のローカル環境では C5.py と C5_Config.json を同じディレクトリに置く。用途に応じて以下のいずれかを実行する。出力は入力ディレクトリ／リポジトリ外の新規パスを指定する。

```sh
# 固定診断CSVが入ったGit cloneを利用
git -C SPE fetch --no-tags origin 5092714fa0fea288e346934c0231e78f3304156a 0311d99ee2efe96591c2f592167d5f0c742a71b9
python -B C5.py --repo SPE --out c5-run
# または、固定原本2件を入れたローカルディレクトリを利用
python -B C5.py --inputs c5refs --out c5-run
# 新規の感度計算を同じ形式で出力
python -B C5.py --raw c5raw --out c5-raw-run
# M20 Run.py成功後、その --outdir を後処理
python -B C5.py --m20-output m20-output --out c5-m20-run
```

固定原本の取得元とハッシュは設定に記録。新規トレースには各 `{condition}_{path}/` の `f.json`、`f/F_Runtime_Trace.json`、`common_n3.json` が必要。改善版で吸収率・経路・年範囲を変更する場合、計算ランナーに合わせて明示的に設定を渡す。N3はランナーが出した分解項を読む。試験再現は上記3種類の出力を `c5-run`、`c5-raw-run`、`c5-m20-run` としてテストファイルの親ディレクトリの一つ上に置き、`python -B test_C5.py -v`。

M20直接接続は固定Colab成果 fa0597bae0ff61c2a6cef9c1e24c48af0f9b08ed の `regenerated_outputs` に対して実行済み。比較入口の一般政府主系列270行を読み、同条件・年・施策で実質GDPが一致する動学原票に供給量がある180行で供給上限・余裕・拘束を出力した。残り90行の供給量と、F／N3の分解項は原票不足のため空欄。将来の完全分解にはトレースの受け渡しが必要。固定感度24ケースの項をM20主系列へ転記していない。M20直接接続のCSVは C5_M20_Annual.csv。

## 指標と制約

Claude供給側調査 Report.md §4–5および Audit_Analyze.py に従う。供給はコア差と吸収済み供給差の和。需要は消費差と投資差の和を示す。その他は独立列で、Fは残差、N3はその他と未充足需要の寄与。供給余裕＝供給上限−希望需要。潜在供給能力はモデル内の既存供給上限。未充足需要＝max(0, 希望需要−上限)、拘束は未充足需要が1e-9兆円を超えるとき。配布した720行では拘束0、最小余裕は約1.677兆円。別のslack掃引結果には適用しない。算術分解は施策の因果推計や全国推計妥当性を示さない。

## 実行環境と保全

この会話では、公開GitHubからの直接Git取得、固定原本の実バイトSHA-256照合、Python実行、個別成果生成を確認。GitHub連携のBase64応答をプログラムで実行環境へ渡し、供給側 Verification.json 1件をGit blobと全バイト照合した。SHA-256は 8bd9fa4ea535c996d5ecc024eb456ce980fb9e7c79f13d4bea902786601fa20d。新規Androidスレッドの実行環境はこの会話から確認できない。公式案内では新規会話の入力欄でWorkを選択する。統合UIの表示とツール割当の対応は端末上で未実測。

成果は個別ファイルで引き渡す。C5のGitHub格納は未実施。M19・RP-023 HOLD、RP-024 PENDING、既存留保を維持する。
