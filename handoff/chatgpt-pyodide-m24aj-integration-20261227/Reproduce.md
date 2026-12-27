# M24aj ブラウザ試作の再現

この試作は限定検証用。ケースは固定の `K_BG_SQ`（SQ、条件C、NEGATIVE_M05、BACKGROUND、2026–2055年）。全設定は `Representative.txt` と `launch.json`。ブラウザの開始操作は新しいWorkerを生成する。中断時はWorkerとその仮想ファイルシステムを破棄する。

## 固定入力の取得

以下は Bash、Git、Python 3.12、M22の固定依存ライブラリを使う。核のソースはM24aj納品の `Runtime/bank_cb`。依存の固定版一覧、サイズ、SHA-256検証にはM22の `Pins.txt`、`Fixed_Dependencies.csv` と `Setup.sh` を使う。準備用フォルダは新規に作る。

```bash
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
cmp "$kit/Representative.txt" <(awk '$1=="K_BG_SQ"' "$a/Config/Jobs.txt")
```

## ネイティブとブラウザ

```bash
bash "$a/Repro_Code/repro.sh" "$m" "$kit/native-work" \
  "$kit/Representative.txt" "$a/Config" 1
mkdir -p web-stage
cp index.html app.js worker.js Browser.py launch.json web-stage/
python Prepare.py "$kit/native-work" "$a/Config" "$kit/web-stage"
python Fetch_Runtime.py "$kit/web-stage"
python -m http.server 8765 --bind 127.0.0.1 --directory web-stage
```

ブラウザで `http://127.0.0.1:8765/` を開き、計算を開始する。別端末から接続する場合は適切な非公開配信環境が必要。試作用のローカルHTTPサーバーは上流資産を外部配布しないことを前提とする。Pyodideランタイム・ホイールは個別取得時に `Runtime_Assets.json` のサイズとSHA-256を確認する。ライセンス・通知の同梱と再配布可否の確認は公開候補の組成時に必要。

ヘッドレス試験にはNode、PlaywrightおよびChromeを使用する。実行ファイルが既定の `/usr/bin/chromium` 以外の場合は `SPE_CHROME` にパスを指定する。

```bash
node Browser_Test.cjs http://127.0.0.1:8765/ browser-check
python Compare.py native-work/runs/X_K_BG_SQ browser-check/raw/runs/X_K_BG_SQ \
  "$a/Results/Raw_Run_Hashes.csv" reproduced-comparison
```

## 納品ファイルの照合

固定納品Commitを別の空ディレクトリへ取得し、本納品フォルダで `sha256sum -c SHA256SUMS.txt` を実行する。`Manifest.csv` は各原本のバイト数とSHA-256を掲載し、相互参照を避けるためManifest自身とSHA256SUMSは台帳行から外している。

## エンジン差替え

WorkerとUIを共通にし、エンジンの固定版、ケース設定および仮想入力のカタログを分けている。次版は固定ソースから新しい作業ディレクトリを用意し、`launch.json`、ケース設定、`Git_Inputs.txt` と実行時の子プロセス境界を照合してから `Prepare.py` で入力を再生成する。カタログ上の既存固定出力をロードして実計算結果に置換する経路は用意していない。計算経路上で上流が参照する既存の較正・補助データは固定ソースのまま使う。
