# 軽量配信の取得・更新・確認

候補コミット 541873d3e9a357a300e97e7af9d149932236817f。正式mainエンジンは 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1。中級入口は public/simulate/index.html。HTTPSの静的HTTP配信、またはlocalhostでService Workerを使う。GitHubのファイルプレビューはブラウザ実行入口ではない。

```sh
git -C SPE fetch origin 541873d3e9a357a300e97e7af9d149932236817f
python Prepare_Static.py SPE Distribution_SHA256.csv ./spe-intermediate-preview
python Verify_Distribution.py ./spe-intermediate-preview/public/simulate --upstream
python -m http.server --directory ./spe-intermediate-preview 8765
```

http://localhost:8765/public/simulate/ を開き、代表条件を選んで実計算を開始する。配信前の取得検証は Verify_Distribution.py、Chromiumでの検証は Browser_Check.py を用いる。後者は --policy SQ 又は --policy F --custom を指定できる。Check_Lifecycle.py の故障注入は別ポートで実行し、本番の固定台帳には触れない。

GitHubは中級用HTML、JS、ブラウザアダプタ、固定条件、335個の内容アドレス付き入力を保持する。通常の文言・UI変更では必要な小さい差分だけを更新する。固定WASM・wheel・上流標準ライブラリは再納品不要。実行開始時にCDN・正規配布元から取得し、Service Workerが固定版、サイズとSHA-256を確認して配信する。異常時はworkerを終了する。上流の既存アーカイブはそのまま取得し、配信用ZIPを生成しない。変更時は台帳、ライセンス、CORS、代表計算、GitHub事後照合を再確認する。

335個は先行標準・改変とブラウザ比較の取得トレースで使われた内容アドレスの和集合。未使用2,685個は今回の配信対象から除いた。未検証の組合せについて全資産充足を保証しない。必要な追加入力が判明した場合は、その入力のみ固定原本から検証し、該当パスを追加する。

依存はPyodide 0.27.7、NumPy 2.0.2、pandas 2.2.3、SciPy 1.14.1、OpenBLAS 0.3.26ほか。URL・整合性の固定値は候補の runtime-lock.json、同梱告知は notices/、追加の純Python依存のライセンスは各固定wheelのdist-infoを参照。外部サービスの提供継続に依存する。
