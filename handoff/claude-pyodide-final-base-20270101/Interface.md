# 公開実計算基盤の接続仕様（後続 ChatGPT Work 向け）

対象: Commit 9f7cec8904c3b04e1a9ff7c8784f64caec5f4c05 の公開構成（333ファイル）。
release id `bb0f5c0b34001fe366e6f5d3b82283d00ba4b37ca9402b36ca164c59e56c6001`、正式Engine v7.0 `d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74`。

## 1. 最初に: 接続できる設定は2つだけ

入力は `caseId` の1つで、**施策（SQ・F・N3）× 非労働成長率（0%・−0.5%）の6件**から選ぶ。

| 旧候補画面（216da281）の設定 | この基盤 |
|---|---|
| 施策 SQ／F／N3 | 接続できる |
| 非労働成長 0%／−0.5% | 接続できる |
| 非労働成長の自由入力 | 不可 |
| 危機条件（平時・台湾有事・南海トラフ） | 不可（複合リスク固定） |
| 追加需要の対日支払100% | 不可（50%固定） |
| 復旧費の公的負担75% | 不可 |
| Fの保険料軽減30% | 不可 |
| N3の法人税率感度 | 不可 |

固定条件は、複合リスク、対日支払50%、R100、背景経路 C_NEGATIVE_M05、2026〜2055年度。

不可の項目は、実行設定が `release.json` で固定され、Worker も追加入力を受け取らないため。旧設定は旧Engine（5b03c4e0）の画面のもので、v7.0では検証していない。**復元するには計算基盤の変更と新しい検証が必要で、UI接続の範囲を超える。** UI には選べるように見せない。

## 2. 基盤と UI の境界

| 区分 | ファイル | 扱い |
|---|---|---|
| UI | `index.html`、`app.js` | 置換できる |
| UIの追加物 | 新しいCSS・JS・画像・データ | 追加できる |
| 基盤 | 残り331ファイル（`worker.js`、`verified-runtime.js`、`release.js`、`release.json`、設定・台帳、`sources/`、`derived/`） | 変更しない |

`worker.js`、`verified-runtime.js`、`release.js` は release id に含まれない。release id だけでは改変を検出できないので、必ず次で照合する。

```sh
python3 -I -B tools/check_base.py public/simulate PUBLIC_SHA256SUMS.txt
```

照合表は `handoff/claude-pyodide-final-completion-20270101/PUBLIC_SHA256SUMS.txt`。

## 3. 配置と前提

- UI のページとスクリプトは `simulate/` 直下に置く。基盤は相対URLを使い、Service Worker の範囲もこのフォルダになる。
- HTTPS か localhost で配信する（`file://` は不可）。
- 利用者側は `cdn.jsdelivr.net` と `files.pythonhosted.org` への接続が必要。
- 配置物は固定Commit 9f7cec89 から次の順で作る（`simulate/` の333ファイル）。
  1. `handoff/claude-pyodide-runtime-completion-20270101/public/simulate/` を複写する。
  2. その中の `reference-sq.json` を除く。
  3. `handoff/claude-pyodide-final-completion-20270101/public/simulate/` を上書き複写する。
- 上の手順と照合をまとめたものが、Commit 2bdb36d0 の `handoff/claude-pyodide-release-confirmation-20270101/termux-check.sh`（`NO_SERVE=1` で配信せず構築のみ）。

## 4. 呼び出し手順

動作する最小例は `tools/connect-example.js`（`release.js` の後に読み込む）。

```js
const {release, cases, reference} = await SPE.catalog();
const job = SPE.run("ZERO_SQ", release.id, message => status.textContent = message);
stopButton.onclick = () => job.cancel();
const data = await job.done;          // 失敗・STOPは例外
```

手順の中身:

1. `SPERelease.open()` で `release.json` を読み、`SPERelease.json(release, 名前)` で台帳記載のファイルを照合して読む。
2. `verified-runtime.js` を登録し、`navigator.serviceWorker.controller` ができるまで待つ。
3. `new Worker("worker.js?release=" + release.id)` を**1実行につき1つ**作る。
4. `{type: "run", caseId, releaseId}` を送る。
5. 受信後は `terminate()` する。中断も `terminate()`。

最小例の `cancel()` では `done` は完了しないので、画面の状態は中断操作の側で戻す。

## 5. 入力

| 項目 | 内容 |
|---|---|
| `caseId` | `ZERO_SQ`、`ZERO_F`、`ZERO_N3`、`M05_SQ`、`M05_F`、`M05_N3` |
| `releaseId` | 読み込んだ `release.json` のSHA-256 |

`ZERO` は成長0%、`M05` は−0.5%。選択肢は `cases.json` から作る（`policy`、`growth`（文字列 `"0"`／`"-0.005"`）、`spec`、`observed`）。

## 6. 出力（Worker からのメッセージ）

| type | 主な内容 |
|---|---|
| `progress` | `message`（表示用の文字列。書式に依存しない） |
| `error` | `stage`、`message`、`log` |
| `result` | `caseId`、`engine`、`release`、`launch`（使った設定）、`result`、`files`、`memory`、`phases`、`worker_total_ms` |

`result` の中:

| 項目 | 内容 |
|---|---|
| `complete` | `true` のときだけ成功として扱う |
| `stop`、`error`、`returncode`、`execution` | 停止理由と診断ログ |
| `rows` | 30年分の `{year, nominal, real, disposable, debt}`（兆円） |
| `files` | 内部CSVのパス一覧 |
| `seconds` | 計算秒 |

- `real` は実質GDP、`disposable` は実質家計可処分所得、`nominal` は名目GDP、`debt` は政府債務。
- `nominal`、`real`、`debt` は文字列なので `Number()` で変換する。`year` と `disposable` は数値。
- **`debt` の2026年度は空文字**。0として描かない。
- 外側の `data.files` は `{パス: Uint8Array}` で、生CSVの保存に使える。

## 7. 正式値と注意表示

- `reference.json` の `cases[ID].rows` は正式値 `[年度, 実質GDP, 実質家計可処分所得]`。`cases[ID].csv` は内部CSVの正式SHA-256。
- 名目GDPと政府債務の正式値は基盤にない。比較を出す場合は、固定Commit fe09cb5f の `Annual.csv` を UI 側のデータとして追加する。
- `cases.json` の `observed` は PC試験の差の実測値。差のあるケース（特に `M05_F`、`ZERO_N3`）では、正式値と差があることを表示する。「参考値」という呼び方はOwner未裁定。
- N3の国債純発行ゼロは政策目標で、必達制約ではない。
- 現行 `app.js` の「照合記録（JSON）を保存」は実機確認に使った。残す場合は `app.js` の `compare()` と `show()` を参照する。

## 8. 引き継ぐと良いもの（基盤の外）

- 共通ヘッダー、共通CSS、解析タグ: 現行 `public/simulate/index.html` から引き継ぐ。共通CSSは実計算ボタン（`id="run"`）の背景を濃色にするので、文字色を白にする。
- 旧候補の `notices/`（第三者ライセンス表示）: この構成には含まれていない。216da281 の同名フォルダを追加できるが、openpyxl と et_xmlfile の分はそこにないので補う。
- 初回取得の案内: 固定入力約50MB＋実行環境約43MB。

## 9. 固定依存

実行環境は Pyodide 0.27.7、numpy 2.0.2、pandas 2.2.3、scipy 1.14.1、openpyxl 3.1.5、et_xmlfile 2.0.0。定義は `runtime-lock.json`（URL・サイズ・SHA-256）と `packages.json`。

| ファイル | bytes | SHA-256 | 取得元 |
|---|---:|---|---|
| pyodide.js | 14913 | `b4cb23a53aba19c221659b9fb40a2f18281d685691dc06647fb0afd0681baf98` | jsDelivr |
| pyodide.asm.js | 1255688 | `6b4c90de5b7172873f04f21884d0e9d2274e305fe32116558fe3e4fbe3618d51` | jsDelivr |
| pyodide.asm.wasm | 10105545 | `a50dd1843f805a0b7c45b61037ee0d7b26dfe85efe0e18ef95a34ad24e401f5f` | jsDelivr |
| python_stdlib.zip | 2360737 | `16611534726e5d8ac2bd8f926410b2dcb8d6f49aa24913463533b457a2115c16` | jsDelivr |
| pyodide-lock.json | 112205 | `9c45b916001a750f4102fc287494f3eab215909c7535c626a20db80fd6333e2c` | jsDelivr |
| numpy-2.0.2-cp312-cp312-pyodide_2024_0_wasm32.whl | 3061133 | `ebb61241d962b98b21597d7ce43b67668a6d5bab3acec4fbe958657320d7cd08` | jsDelivr |
| openpyxl-3.1.5-py2.py3-none-any.whl | 250910 | `5282c12b107bffeef825f4617dc029afaf41d0ea60823bbb665ef3079dc79de2` | PyPI |
| et_xmlfile-2.0.0-py3-none-any.whl | 18059 | `7a91720bc756843502c3b7504c77b8fe44217c85c537d85037f0f536151b2caa` | PyPI |
| openblas-0.3.26.zip | 6117592 | `787ea9a8a5cd160204388d03324b3b7ce5c9aea14b5680cec987f837e76c5198` | jsDelivr |
| pandas-2.2.3-cp312-cp312-pyodide_2024_0_wasm32.whl | 5707178 | `5502f0f94f93a482b851d0b8ca43be692c1b8d20215a168313656847ff74d63a` | jsDelivr |
| python_dateutil-2.9.0.post0-py2.py3-none-any.whl | 229892 | `02811ea3714f6697d639c07dc5ec63f5774dc7a688e4e1cbbe9beb2f33c3e6c9` | jsDelivr |
| pytz-2024.1-py2.py3-none-any.whl | 505474 | `fcfc168155da8d19057b17bee735fef71dc3a39f1dccd83514e16ecc6abaddc4` | jsDelivr |
| scipy-1.14.1-cp312-cp312-pyodide_2024_0_wasm32.whl | 13477451 | `997c50a61564a8ce6a56ea98a42e7f4427e5eb98475a73233e83df6a184f415c` | jsDelivr |
| six-1.16.0-py2.py3-none-any.whl | 11053 | `f61235bc3a15086f0369585e5071ae9ba0bd244a111d12b37f683862e6850c0a` | jsDelivr |

## 10. 接続後の確認

1. `check_base.py` が、変更0件・release id OK になる。
2. 標準SQ 0% を1回実行し、2055年度が実質GDP 460.415兆円、実質家計可処分所得 233.455兆円になる。
3. 中断と再実行ができる。
4. 6件が選べて、対象外の設定が選べない。
