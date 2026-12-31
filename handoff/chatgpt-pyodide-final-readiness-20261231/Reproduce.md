# SPE Pyodide差替え手順

中級公開候補は `handoff/rp024-v1-publication-candidates-20261227/public/simulate/`。正式V1エンジンは `5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1` の `engine/m24_v1/`。比較計算の来歴は `21882d6961c67abf0a6af2b65a1ef1c31611d02d`、標準年次値の生CSV出典は `b89f42059660db3952b0901e191f758e4749a551`。配信構成と比較は現行V1のものです。

## 現行版の構築と起動

納品コミットを取得し、クリーンな作業ツリーで次を実行します。既存の335入力を保全済み配信台帳に照らして検証するため、先行納品コミットも取得します。

```sh
git fetch origin work/chatgpt-handoff
git fetch origin b239de79a62f175cbaae57faf094a74dacd49ebd
base=handoff/chatgpt-pyodide-v1-delivery-restructure-20261229
work=handoff/chatgpt-pyodide-final-readiness-20261231
site=handoff/rp024-v1-publication-candidates-20261227
ledger=$(mktemp)
git show "b239de79a62f175cbaae57faf094a74dacd49ebd:$base/Distribution_SHA256.csv" > "$ledger"
python "$work/Build_Release.py" "$site/public/simulate" \
  --engine 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1 \
  --comparison 21882d6961c67abf0a6af2b65a1ef1c31611d02d \
  --raw b89f42059660db3952b0901e191f758e4749a551 \
  --input-ledger "$ledger"
git diff --exit-code -- "$site/public/simulate/release.json"
python -m http.server --bind 127.0.0.1 --directory "$site" 8765
```

`http://127.0.0.1:8765/public/simulate/` を開きます。静的配信はHTTPSを使用し、同一オリジンの相対パスを維持します。GitHubのファイル表示はソース確認用です。

## 最終版へ切り替える

1. 正式エンジン、確定比較計算、生CSV保全の各固定コミットを確定し、別作業ツリーに取得します。ケースID、基準年と最終年、実質・名目の区別、単位を確定台帳で確認します。
2. 現行の公開側へ引き継ぐケースを `cases.json` にまとめ、正式入口の引数・実効環境変数を `specs/<case ID>.json` へ反映します。比較する同一ケース・同一年の確定値から `Standards.json` を構成します。現行スキーマは2026〜2055年、兆円、2026年の政府債務欄は欠損を許容します。年・単位・列仕様が変わる場合は構築時検証と画面・CSVのアダプタも更新します。
3. 固定入力を `inputs.json` の論理パス・サイズ・SHA-256に対応させ、配信する資産を `inputs/<SHA先頭2桁>/<SHA>` に配置します。同一内容は一つのパスを再利用します。先行版は取得実績に基づく335資産を配信しています。対象ケースを広げる際は必要入力のトレースを確認して、実配備一覧を新しい固定台帳に記録してください。入力の名前・配置・実行入口が変わる場合は `Browser.py` と `worker.js` の仮想FS／起動境界を更新します。四つの仮説入力とエンジン設定の対応が変わる場合は `experiment.js` を更新します。
4. Python依存が変わる場合は `packages.json` と `runtime-lock.json` を対応させ、固定URL、CORS、配布条件、サイズ、SHA-256を照合します。構築スクリプトは現行14資産の契約を確認するため、依存構成を変更する場合は契約も更新します。
5. 上記の構築コマンドに新しい3コミットと配備入力台帳を指定し、`release.json` を再構築します。エンジン、比較結果、ケース設定、配信台帳を同一コミットで差し替えます。Workerは画面が読んだ配信台帳のSHAを要求し、Python配信は固定依存台帳のSHA付きURLを使います。
6. ローカルHTTPで新しい版を開き、最初の固定台帳取得と代表30年計算を確認します。比較結果、実効設定、年次CSV、生CSVを確認し、固定候補から再取得して照合します。最終版の同等性は新しい固定条件で別途判定します。

## キャッシュと診断

固定外部資産のみ、配信スコープと内容SHAで保存します。キャッシュ内容は毎回再ハッシュし、不一致なら削除して固定出典から再取得します。同じ内容の同時要求は共有されます。入力本体は内容アドレスを再利用し、構築時と実行時の取得でサイズ・SHA-256を照合します。仮想FSのサイズ照会には配信台帳を使い、入力本体は読まれるまで取得しません。外部のキャッシュ領域を使えない場合は実行時の検証付き取得に戻ります。画面の計算状態は実際の工程と経過時間を表示します。停止・エラー時はWorkerを終了し、結果の一時URLは中断・再実行・離脱で解放します。
