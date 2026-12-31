# Engine v7.0 公開接続の引渡し

Engine v7.0 正式main `d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74`。公開年次値は `fe09cb5fd21de88af6df832cdb941cc21f6db590` の `data/Annual.csv` と実バイトSHA-256を照合した。

| 格納先の相対パス | RP-024向け配置と用途 |
|---|---|
| `public/docs/SimulateAdvanced.html` | RP-024の同名ファイルに配置する上級入口 |
| `public/docs/SPE_QuickStart.ipynb` | 上級入口と同じディレクトリに配置する自立Notebook |
| `public/docs/execute_v7.py` | 上級入口と同じディレクトリに配置するLinux実行入口 |
| `public/simulate/index.html`, `preview.js`, `release.json` | 固定年次閲覧用の中級プレビュー。3点を同一ディレクトリに置く。Pyodideの実計算入口としての採用は接続完了後に判断する |

上級の取得時に同一SHAから `engine/m24_v7_candidate/` と `engine/m24_v1/` を展開し、候補の `Main_Install_SHA256SUMS.txt`、固定依存台帳、公開年次値のSHA-256を確認する。実計算では正式スクリプトと同じ setup → Apply → Fガード適用 → runtime SHA検証を経て、正式Run_Cases.shに選択した1ケースの原本行を渡す。Python 3.12.16および固定依存は上級入口を参照。取得・計算出力には新規ディレクトリを使う。

```sh
python public/docs/execute_v7.py acquire ./spe-fixed
python public/docs/execute_v7.py verify ./spe-fixed
python -m http.server --bind 127.0.0.1 --directory public 8765
```

中級プレビューは `http://127.0.0.1:8765/simulate/`、上級入口は同ホストの `/docs/SimulateAdvanced.html`。Colabの直リンクはこの納品ブランチを参照。公開資材固定後はNotebookの採用先へ更新する。

## 検証範囲

正式SHAの取得、正式台帳による候補ファイル照合、基底依存台帳一致、公開年次CSVのSHA-256・6ケース180行・年次キー、Notebookコードの構文を確認。上級の30年実行とColab全工程は未確認。代表6ケースの再計算は実施していない。
ChromiumのローカルHTTPで中級画面を起動し、320 CSS px、0%初期値、−0.5%切替、復元、台帳改変時の停止を確認。Notebookの閲覧セルと実計算OFFの分岐をLinuxで確認した。

中級でのPyodide v7.0実計算接続は未完了。今回の中級資産は固定年次の表示と切替まで。先行Pyodide `216da2810119e0e4d527a96694ffb692adb46ac9` のWorkerと仮想FSにv7の組立済みruntime、正式6ケースと入力を接続し、版・SHA・結果を確認する工程が残る。先行版のネイティブ同等性未達は維持し、v7.0の同等性は未判定。Android実機、Colab実機の全工程、GitHub Pagesは未確認。

RP-024 PENDING、RP-023／旧M19–25 HOLD。
