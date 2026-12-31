# Engine v7.0 中級Pyodideの構築

先行公開接続の上級・固定年次閲覧は `873789324c8e6e67df61922971e0b1957381fbf4`。この差分は中級の標準SQ・非労働成長0%・複合リスク・対日支払50%・R100を、先行Workerに接続する。

## 固定資産と配置

リポジトリのクリーンなチェックアウトから実行する。配信先は新規ディレクトリを使う。依存版は先行 `runtime-lock.json` のPyodide 0.27.7とハッシュ固定14資産。Worker・Service Worker・固定入力形式は先行 `216da2810119e0e4d527a96694ffb692adb46ac9` を再利用する。WASMとネイティブPythonの依存構成は異なる。

```sh
prior=216da2810119e0e4d527a96694ffb692adb46ac9
engine=d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74
site=handoff/rp024-v1-publication-candidates-20261227/public
delta=handoff/chatgpt-v7-public-execution-integration-20261231/pyodide
git fetch origin "$prior"
git fetch origin "$engine"
stage=$(mktemp -d)
git archive "$prior" "$site/simulate" | tar -xf - -C "$stage"
git archive "$engine" engine/m24_v1 engine/m24_v7_candidate | tar -xf - -C "$stage"
python "$delta/Build.py" "$stage/$site/simulate" "$stage/engine" \
  "$delta/public/simulate" "$stage/live/public/simulate"
python -m http.server --bind 127.0.0.1 --directory "$stage/live/public" 8768
```

`http://127.0.0.1:8768/simulate/` を開く。RP-024組み込み時は構築済み `public/simulate/` をディレクトリ単位で置き、共通ナビの相対パスを保持する。公開配信にはHTTPSが必要。既存上級の `public/docs/` は先行納品を使う。

構築処理は正式候補のSHA台帳、同一版の基底依存台帳、組立後runtime 143点のSHAを検証する。正式ランナーの差分適用順序を使い、正式 `Representative.txt` の `ZERO_SQ` で旧ブラウザの明示設定を置換する。標準比較の6系列は先行納品の公開年次値を参照する。他条件と任意入力のブラウザ実計算は対象外。

生成された `release.json` が実行版、内容アドレス付き入力、固定ランタイム台帳を束ねる。元の配信入力335点と増分28点は、既存配信と正式エンジンから組み立てる。固定外部資産の遅延取得・キャッシュ検証・取消を維持。ブラウザ実計算から実質GDPと、発生主義名目所得÷モデル物価指数の実質所得をCSVに出力する。
