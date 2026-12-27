# 起動と固定原本

## Android Termux

GitHub上の固定納品Commitからこのフォルダを取得し、Termuxのホーム配下に作業領域を作ります。組立済みサイトは約1 GBです。取得・展開に使うGitと組立途中の追加容量を確保してください。

```bash
pkg install git python bash
bash Termux_Build.sh "$PWD" "$HOME/spe-pyodide-release-candidate"
python Serve.py "$HOME/spe-pyodide-release-candidate/site"
```

起動スクリプトはループバックのみに配信し、固定入力・ランタイムはHTTPで再検証します。

AndroidのChromeで [実計算画面](http://127.0.0.1:8765/) を開きます。F、背景リスク、家計保険料軽減T30を選ぶと、この納品の代表試算と同じ設定になります。結果の実効設定と個別の生CSVを画面から保存できます。「標準値に戻す」で4項目を復元します。

組立は固定Git原本から回収し、資産台帳のサイズとSHA-256を検証します。不足するキャッシュは固定Git blobから補います。失敗時は組立済みサイトが確定する前なら再試行できます。M22の初期セットアップ自体が中断した場合は、新しい作業フォルダを指定してください。

## 使った固定版

| 対象 | Commit |
|---|---|
| 先行可変入力UI | b4fb4d983aa7d995974fdb2c188cae6b2ae1ebaa |
| ランタイム・固定ケース・入力台帳 | bc26025c94cb5f920be7035ea8039e733aac231f |
| M24ajエンジン | 2aa1e96575d3ddc7dc542f056c4dfae9fd1df028 |
| M22依存・入口 | 9a96881749a195dc739e938c9da17b8ba026c015 |

既に固定原本を持つ場合は `python Build_Static.py ROOT CONFIG FIXED_UI SITE` で組み立てられます。固定ランタイム取得済みの場所は `--runtime-source` で指定できます。

エンジン版を差し替える際は、Owner指定のCommitに対応する設定・入力台帳・環境変数・アダプタ・標準比較を揃え、別の作業フォルダへ組み立てます。旧版のケース一覧や標準比較を組み合わせた場合はビルド時のエンジン照合で停止します。

ネイティブ再計算は、固定M22を組み立ててM24ajの `Runtime/bank_cb` を重ねた新規ルートで実施します。

```bash
OPENBLAS_NUM_THREADS=1 bash /path/to/m24aj/Repro_Code/repro.sh /path/to/m22 ROOT Jobs.txt /path/to/m24aj/Config 1
python Browser_Check.py http://127.0.0.1:8765/ browser-results --chrome /path/to/chrome-headless-shell
python Browser_Check.py http://127.0.0.1:8765/ webkit-results --browser webkit --once
```

固定納品から取り直したファイルを、納品フォルダで `sha256sum -c SHA256SUMS.txt` により照合します。
