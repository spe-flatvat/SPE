# 公開実行依存分離の部分納品

固定共通ランナーの原本に対し、開発証拠の取得を独立メソッドに抽出する構築コードを実装した。従来の `Model` は初期化時に同じ15件を同じ順序で取得する。サイズ・SHA記録は既存の `blob` が引き続き担当する。公開用エントリー候補 `PublicExecutionModel` は事前に固定公開台帳と資産の実バイトを検証し、その範囲の証跡を保持する。既存の計算入力取得コードは維持した。正式Engineは変更していない。

`Check.py` は固定原本を使い、抽出した監査契約と公開用検証契約を限定試験する。監査15件の取得、原本欠落での停止、公開資産の正常照合、台帳版混在、資産破損・欠落の停止を確認した。これは契約レベルの試験であり、ランナー全体の回帰試験ではない。

## 固定原本からの構築

共通ランナー原本は固定コミット `9b687e8c56206df5f28eb7eb9b06651f74f46204` の `handoff/chatgpt-common-integrated-runner-20261211/Run.py`。Git取得済みのリポジトリで次を実行する。

```sh
git show 9b687e8c56206df5f28eb7eb9b06651f74f46204:handoff/chatgpt-common-integrated-runner-20261211/Run.py > CommonRunner.original.py
python SeparateRunner.py CommonRunner.original.py CommonRunner.candidate.py
python Check.py CommonRunner.original.py
```

## 未完了

公開候補はWorker・上位派生ランナーに未接続。経済計算の入力閉包、固定公開配信台帳、隔離HTTPでの標準SQ30年実計算・正式値照合、F・N3・−0.5%対応は未完了。共通ランナーでは監査系フォルダーに置かれている資産のうち、Frames設定、Fの年次入力および資金調達コードを実際に計算で利用する。これらは文書証拠と一括除外せず、実行用入力として出典・依存・公開適否を確定する必要がある。公開用検証対象とWorkerがロードする資産を同一の台帳で拘束する接続も残る。現時点でRP-024への組み込み・公開は不可。先行のブラウザ実計算証拠は新候補の証拠に転用していない。
