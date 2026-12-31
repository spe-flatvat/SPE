# 標準SQ 公開財政ランタイム接続

公開資産 `sq.fiscal-ledger` は、固定コミット `a6387536959966f1e5a027286065fcb9355439e5` の財政計算コード原本そのもの。Worker用 `stageFiscalAsset` は公開相対パスから取得し、固定サイズ・SHA-256を検証して `/spe/public-code/fiscal-kernel.py` に配置する。公開用財政ランナーの変換コードは、この検証済みコードを再照合して動的ロードする。対象の動的ロードでは従来の作業ツリー参照とGit blob取得が不要になる。正式原本・既存監査経路は変更していない。

先行 `SeparateFiscal.py` で生成した固定公開候補を引数に `python BindFiscal.py FiscalRunner.candidate.py > FiscalRunner.bound.py` で変換し、同じ候補を `CheckFiscalEdge.py` に渡してテストする。Worker側では同じ配信ディレクトリに `FiscalAsset.mjs` と `assets/fiscal-kernel.py` を置き、計算開始前にPyodideのFSを引数として `stageFiscalAsset` を呼ぶ。

分離したHTTP環境のChromiumモジュールWorkerで固定コード7,640バイトの配置を確認。Pythonで実ソースの動的ロードと、そのコードの破損時に実行を拒否する試験を実施した。全計算との通し接続は未検証。下位ランナーの他のGit取得、仮想worktree展開と動的参照は残存しており、本ディレクトリだけでは標準SQを完走できない。旧台帳や内部論理パス対応表を配備していない。標準SQ公開配信一式およびRP-024への引渡しは未完了。先行実計算・正式値・内部CSVの照合を再実施していない。
