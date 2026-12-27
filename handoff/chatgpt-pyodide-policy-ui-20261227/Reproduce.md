# 起動と検証の再現

次の固定版を使用する。SPE本体の経済式や政策条件を変更する作業はない。

| 入力 | Commit |
|---|---|
| 先行Pyodideと固定入力台帳 | `a962adaa63acd607fbfbded6cfc452240796da2d` |
| M24ajエンジンとケース | `2aa1e96575d3ddc7dc542f056c4dfae9fd1df028` |
| M22セットアップ・依存 | `9a96881749a195dc739e938c9da17b8ba026c015` |

## 固定入力の準備

納品フォルダで実行する。Python・Git・Bashが必要。ネイティブ比較にはM22指定のPythonとライブラリを用いる。既に同じ固定版で検証済みの作業ディレクトリがあれば、`native-work` と上流Configを再利用できる。

```bash
set -euo pipefail
kit="$PWD"
mkdir -p fixed
git init --bare fixed/sources.git
git -C fixed/sources.git fetch --depth=1 https://github.com/spe-flatvat/SPE.git \
  9a96881749a195dc739e938c9da17b8ba026c015 \
  2aa1e96575d3ddc7dc542f056c4dfae9fd1df028
m=handoff/chatgpt-m22-integrated-runtime-20261224
a=handoff/claude-m24aj-crisis-finance-recovery-20261227
git -C fixed/sources.git archive 9a96881749a195dc739e938c9da17b8ba026c015 "$m" | tar -x -C fixed
git -C fixed/sources.git archive 2aa1e96575d3ddc7dc542f056c4dfae9fd1df028 "$a" | tar -x -C fixed
m="$kit/fixed/$m"
a="$kit/fixed/$a"
(cd "$m" && sha256sum -c SHA256SUMS.txt)
(cd "$a" && sha256sum -c SHA256SUMS.txt)
bash "$m/Setup.sh" "$kit/native-work"
mv "$kit/native-work/stages/bank_cb" "$kit/fixed/m22-bank_cb"
cp -a "$a/Runtime/bank_cb" "$kit/native-work/stages/"
awk '$1 ~ /^(K_(BG|TW|NA|CP)_|KP_PZ_)(SQ|F|N3)$/' "$a/Config/Jobs.txt" | cmp "$kit/Fixed_Jobs.txt" -
```

## 静的HTTPで起動

`Build_Static.py` は個別の固定入力をサイズ・SHA-256で検証し、相対パスで配信できる通常ファイルとして出力する。ランタイムも固定サイズ・SHA-256照合後に配置する。既取得のランタイムを用いる場合は `--runtime-source <runtimeフォルダの親>` を指定する。

```bash
python Build_Static.py "$kit/native-work" "$a/Config" "$kit/static-stage"
python -m http.server 8765 --bind 127.0.0.1 --directory "$kit"
```

ブラウザで [ローカル試作UI](http://127.0.0.1:8765/static-stage/) を開き、施策とリスクを選んで「実計算を開始」を押す。結果欄は今回のWeb Workerが出力したCSVだけを表示する。計算に使ったケースID、エンジンSHA、全実効設定を保存できる。

本試験では基準URLの下にUI、Worker、WASM、入力を同一オリジンで配信した。HTTPのHEADとGETがあり、WASMのMIME型は `application/wasm`。ファイルを直接開く方式はWorkerの読込み条件と異なる。別オリジンへの資産分割をする場合は、Workerと同期XHRに必要な応答ヘッダをその配信構成で再確認する。新しいエンジンは別の版付きパスに出すと既存URLのキャッシュとの混在を避けられる。新規ブラウザコンテキストで計測した。形式上の静的配信と、実際の公開サービスにおける容量・再配布許諾の判断は別工程とする。

Androidで試す場合は、組み立て済みの `static-stage` を端末の同じフォルダに置き、Termuxでその親をカレントディレクトリとして上記HTTPサーバーを起動し、端末のChromeで同じURLを開く。非公開の試験LANから接続する場合は、試験用サーバーのアドレス・ポートへ端末から到達できることを確認する。ブラウザを前面に置き、必要なストレージ・メモリを確保する。実機の時間・メモリ・通信量は当該端末で測る。

## ネイティブ・実ブラウザ比較

```bash
awk '$1=="K_BG_F" || $1=="K_BG_N3" || $1=="K_TW_SQ"' Fixed_Jobs.txt > local-jobs.txt
bash "$a/Repro_Code/repro.sh" "$m" "$kit/native-work" "$kit/local-jobs.txt" "$a/Config" 1

url=http://127.0.0.1:8765/static-stage/
node Browser_Test.cjs "$url" browser-check/K_BG_F F BACKGROUND
node Browser_Test.cjs "$url" browser-check/K_BG_N3 N3 BACKGROUND
node Browser_Test.cjs "$url" browser-check/K_TW_SQ SQ TAIWAN
node UI_Test.cjs "$url"

for id in K_BG_F K_BG_N3 K_TW_SQ; do
  python Compare.py "$kit/native-work/runs/X_$id" "$kit/browser-check/$id/raw/runs/X_$id" \
    "$a/Results/Raw_Run_Hashes.csv" "$kit/browser-check/$id/comparison" --case "$id"
done
```

PlaywrightとChrome Headless Shellが必要。Chromeの実行パスは `SPE_CHROME` で指定できる。先行SQの同一ケースは引継ぎ検証を利用する。

## 後続版に差し替える場合

画面は `cases.json`、Workerは同じ台帳と個別の `specs/<ID>.json`、Pythonはその実行設定と入力カタログに依存する。次の固定版の実在するケースから選択台帳を作り直し、Pythonの入口・出力ファイル名・年次列・財政資金列の互換性を確認する。

実効設定はM22と上流再現スクリプトが `RunSelected.py` を起動する直前に採取した。採取を再現する場合は、`Capture_Launch.py` を一時 `PYTHONUSERBASE/lib/python3.12/site-packages/sitecustomize.py` に配置し、`SPE_PROBE_ROOT` に固定作業ルート、`SPE_PROBE_CONFIG` に固定Config、`SPE_PROBE_OUT` に新規出力先の絶対パスを与える。ケース行のIDに `PROBE_` を付けて上流再現スクリプトを呼ぶ。この採取は起動直前で終了し、計算を実施しない。通常の再計算では採取用環境変数を使用しない。

入力互換性が変わるときは `Git_Inputs.txt` と `Input_Catalog.json` を新固定版の実原本から更新する。その上で、代表ケースの実バイトと主要指標、会計・資金制約、未収束挙動、中断・再起動、静的配信、時間・転送・メモリを再測定する。資産を配布する際は各原本のライセンスと配信サービス上限を確認する。

## 固定納品の照合

納品Commitを空の作業ディレクトリへ取得し、このフォルダで `sha256sum -c SHA256SUMS.txt` を実行する。`Manifest.csv` のパス・サイズ・SHA-256も照合対象とする。相互参照を避けるため、Manifest自身とSHA256SUMSはManifestの台帳行から外している。
