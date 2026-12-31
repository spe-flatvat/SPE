# 標準SQ 公開入力のWorker接続部

`SQInputs.mjs` は固定公開台帳から共通基準入力とSQ輸出経路の実バイトを取得・検証し、ファイルシステムへ書き込んで、正式下位ランナーが読む `SPE_COMMON_BASE_CSV`・`SPE_EXPORT_PATH_CSV` を設定する。配置は `/spe/public-inputs/` の公開名2点のみ。実行側ではPyodideのFSを渡せる。台帳やモジュールに内部論理パスとの対応表を含めていない。

隔離HTTPの実ChromiumでモジュールWorkerを起動し、返されたバイトと入力設定をネイティブPythonの正式 `CommonBase.validate`（固定ケースと同じ候補統計許可設定）・`ExportDemand._path` に渡して読込を確認した。輸出経路は固定原本の2027〜2075年度を読んだ。Worker試験は段階別であり、Pyodide仮想FSから30年計算までの通し検証ではない。再計算は実施しなかった。

試験時は先行 `public-boundary/` と今回の `worker-boundary/` を同じHTTPルートに配置し、`check-http.py` をChromium実行ファイルと正式 `Runtime/bank_cb` を引数に実行する。既存の正式値60点・内部CSV107点の結果は先行構成の実測として保持する。

標準SQの全配信は未達。固定下位ランナーの作業ツリー参照、Git原本取得、動的コード読込に対し、公開資産の正規の受け渡し契約が残る。今回の接続部は2入力だけを対象とし、旧論理パス台帳・対応表の配備や既存の拒否操作の再試行はしていない。RP-024の公開入口への配備は未実施。
