# 起動・比較・固定版更新

## Android Termuxで起動

TermuxにGit・Python・Bashを用意する。固定納品Commitのこのフォルダを端末から読める位置に取得し、フォルダ内で実行する。作業領域はTermuxのホーム配下に置く。組立済み静的サイトは約1 GB。準備用Gitとビルド途中を含む追加の空きが必要。

```bash
pkg install git python bash
bash Termux_Build.sh "$PWD" "$HOME/spe-m24aj-custom"
python -m http.server 8765 --bind 127.0.0.1 --directory "$HOME/spe-m24aj-custom/site"
```

Chromeで [SPE実計算画面](http://127.0.0.1:8765/) を開く。背景リスクのSQで技術成長率に `0.01` を入力するか、台湾有事のSQで公的復旧負担75%を選ぶ。「実計算を開始」後、「この結果の実効設定」から入力を保存できる。実行はWorker内で完結し、取得したファイルは端末のダウンロード先で管理する。

スクリプトはM22、M24aj、先行UIの固定版を自己取得する。入力台帳にあるキャッシュが欠けるときは同じ固定Git原本から読み、サイズとSHA-256を照合して配信フォルダに入れる。既存原本が不一致の場合は停止する。組立の失敗で最終 `site` は生成されない。通信等の要因を解消して同じコマンドを再実行できる。公開用フォルダを上書きしたい場合は別の作業フォルダで組み立てて切り替える。

## Linuxでの再現

固定ワークスペースがある場合は直接組み立てられる。必須の生成処理にネイティブ実計算は含まれない。実測の組立では既取得のPyodideにバイト数とハッシュを再適用した。

```bash
python Build_Static.py /path/to/m22-m24aj /path/to/m24aj/Config /path/to/fixed-ui ./site
python -m http.server 8765 --bind 127.0.0.1 --directory ./site
```

以下のネイティブ比較は、新しい実行ルートまたは未使用のケース出力ディレクトリで実施する。PlaywrightのChrome実行ファイルは `SPE_CHROME` で指定する。

```bash
bash /path/to/m24aj/Repro_Code/repro.sh /path/to/m22 /path/to/m22-m24aj "$PWD/Experiments_Jobs.txt" /path/to/m24aj/Config 2
node Browser_Test.cjs http://127.0.0.1:8765/ growth SQ BACKGROUND 0.01 ""
node Browser_Test.cjs http://127.0.0.1:8765/ recovery SQ TAIWAN "" 75
node Lifecycle_Test.cjs http://127.0.0.1:8765/ growth/measurement.json
```

`Analyze.py <納品フォルダ> <完全な先行納品フォルダ>` は添付のネイティブ・ブラウザCSV、実測レシート、固定標準から差分を再集計する。先行の `Compare.py` を固定参照して再利用する。復旧ケースの照合後は `python Journal_Check.py results/recovery` で経済キー照合・診断数値の再分類・長い差分CSVの分割を行う。

比較標準は先行2固定版の検証済みブラウザCSVから生成した4件の要約。元のサイズとハッシュを先行Manifestで照合する。標準元は各ケースと一緒に記録し、UIは同じエンジンSHA・同じ標準ケースIDの組合せだけを表示する。標準元の取得・再生成に `Generate_Standards.py` を使用できる。

## 後続固定版に更新

1. 固定候補のM22相当入口、M24実行エンジン、Config、ケースID、実効設定、資産台帳を対応付ける。
2. `Compatibility.json` の対応情報と先行側のハッシュを更新する。Worker入口、Pythonアダプタ、CSV列、可変入力の環境変数と値範囲を実装原本で再確認する。
3. 欠損補完に使うGit commitとパスが新台帳のサイズ・SHA-256と一致することを確認し、別の版付き配信フォルダに組み立てる。Worker、WASM、入力を同一オリジンで配信する。同じURLに異なる版の成果を混在させない。
4. 標準要約を新エンジンで取り直し、代表標準、独自条件、停止処理、静的HTTPと端末の測定を再実施する。固定版が異なる標準は表示対象から外れる。

第三者ランタイム、固定データ、変更のない先行生CSVは固定参照で回収する。PyodideのMPL 2.0および依存ごとの配布条件、入力統計の転載可否、ホスティング側容量は公開前の確認対象。本作業での測定はローカルHTTPとHeadless Chrome。今回追加分のAndroid実機、実際のPagesおよびWebKitは未検証。

## 固定納品の事後照合

固定納品を空のGit作業領域へ取り直し、納品フォルダで `sha256sum -c SHA256SUMS.txt` を実行する。Manifestのパス・サイズ・SHA-256も元の個別原本と照合する。
