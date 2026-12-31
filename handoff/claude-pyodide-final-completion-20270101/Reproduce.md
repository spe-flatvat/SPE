# 構築・配置・確認手順

本フォルダの `public/simulate/` は、基準納品 3a338bf2 からの**差分**（新規・変更11ファイル）です。

## 1. 完全な公開ルートを作る（推奨: 再構築）

Python 3 と git だけで作れます。

```sh
git clone --filter=blob:none --no-checkout https://github.com/spe-flatvat/SPE spe-src
cd spe-src
git sparse-checkout set handoff/claude-pyodide-final-completion-20270101
git checkout work/claude-handoff
F=handoff/claude-pyodide-final-completion-20270101
python3 -I -B $F/build/Build.py --repo . --out ../site/simulate --fetch
(cd ../site/simulate && sha256sum -c --quiet "$OLDPWD/$F/PUBLIC_SHA256SUMS.txt")
```

`sha256sum` が何も出力しなければ一致です。

## 2. 別法: 基準納品に差分を重ねる

1. 3a338bf2 の `handoff/claude-pyodide-runtime-completion-20270101/public/simulate/` を複写する。
2. `reference-sq.json` を削除する。
3. 本フォルダの `public/simulate/` の11ファイルを上書き・追加する。
4. `PUBLIC_SHA256SUMS.txt` で全ファイルを照合する。

## 3. RP-024 への配置

1. 作った `simulate/` 一式をサイトの `public/simulate/` へ置く（現行の案内ページ `index.html` は置換）。
2. `release.json` 記載のファイルと `sources/`・`derived/` は手で編集しない。`build/` 側で変更して再構築する。
3. `index.html` と `app.js` は配信台帳の対象外。共通CSSと解析スクリプトはここで組み込める。
4. 配備は既存の GitHub Actions（`path: ./public`）を想定。Jekyllを通すブランチ配信は使わない。

## 4. 端末での確認（Android／Termux、未実施の手順）

`pkg install git python` の後、手順1を実行し、続けて次を実行する。

```sh
cd ../site
termux-wake-lock
python -m http.server 8000 --bind 127.0.0.1
```

Android の Chrome で `http://127.0.0.1:8000/simulate/` を開く（`file://` や他端末のIPアドレスでは動作しない）。Python実行環境はCDNから取得するため、インターネット接続が必要。

確認項目:

1. 2つのグラフに固定公開値が出て「待機中」になる。
2. 標準SQを実計算し、完了後に2055年度が実質GDP 460.415兆円、所得 233.455兆円になる。
3. 画面の「内部CSV 107/107 一致」を確認する。
4. 「照合記録（JSON）を保存」で記録を保存し、返送する。

所要時間とメモリの目安: PC版Chromiumで2〜4分、WASMヒープ約188MB。端末上の値は未測定。

## 5. 試験の再現（PC、Playwright と Chrome が必要）

正規wheelを取得できる環境では `tests/test_lock.py` は使わないこと（試験用コピー専用）。

```sh
python3 tests/servers.py <site> <cache> <tls> 8792 8464 server.log
python3 tests/drive6.py http://127.0.0.1:8792/simulate/ 8464 out/ZERO_SQ SQ 0
python3 tests/negative6.py <site> <cache> <tls> work
```

`<site>` は `simulate/` の親フォルダ、`<cache>` は `runtime-lock.json` の14ファイル、`<tls>` は自己署名の `cert.pem`・`key.pem` を置くフォルダ。ブラウザは `/usr/bin/google-chrome` を使う。
