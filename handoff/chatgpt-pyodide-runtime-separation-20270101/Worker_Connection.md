# 標準SQ用Worker接続差分

`Connect.py` は先行固定Worker、共通ランナー原本、派生ランナー原本をSHA-256で固定し、公開側の別入口につなぐ候補ソースを生成する。先行の `SeparateRunner.py` と同じディレクトリに置き、次の順に引数を渡す。

```sh
python Connect.py Worker.original.js CommonRunner.original.py DerivedRunner.original.py candidate-wiring
node --check candidate-wiring/worker.js
```

Worker原本は先行配信の `worker.js`。共通原本は先行納品のReport.mdを参照。派生原本は `afa4cfd7c39bb146fc405811a3d964af04054:handoff/rp024-model-integration-recalculation-20261214/Run.py`。変換時に原本が異なる場合は停止する。

生成Workerは固定releaseから公開資産契約を取得し、マウント台帳と照合する。先行のService Workerによる資産取得・内容アドレス検証は維持する。派生ランナーは公開クラスを選び、Workerが固定台帳で検証した契約のSHAを渡す。公開クラスは計算前に契約に載った実バイトを再検査する。契約はレビュー済みマウント台帳から `contract_for` で生成する。閉包の選定、公開許可、ペイロード生成はこの関数の責務外。旧台帳を公開契約に転用しない。

固定入力から候補3ソースを生成し、Pythonの構文チェックとNodeのWorker構文チェックを実施。生成物はまだ公開配信に使用できない。候補ランナーの実行時配置、標準SQの動的参照を含む計算依存閉包と公開配信台帳の確定、隔離Chromiumでの実計算と正式値照合が残る。F・N3・−0.5%への拡張は未着手。
