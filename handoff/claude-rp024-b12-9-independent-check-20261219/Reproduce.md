# B12-9 独立検算の再現手順

環境: Python 3.13（納品原本の作成環境は3.12）。固定入力は固定Commitから取得し、変更しない。ネットワーク制限のため raw.githubusercontent.com へは到達できず、固定入力は局所クローンから `git archive`／`git show` で取得し、ランナー内の curl は局所クローンの `git show` を呼ぶ同名スクリプトで代替した（B12-3〜B12-8と同じ環境適応。固定原本・ランナー・エンジンのバイトは不変）。

## 固定入力（Commit）
- B12-9依頼書 `259f35fcfcaf37d66b48612df116b25bb09bb150`（work/chatgpt-handoff）
- B12-9固定成果 `72500ce72e7f2040d281feadce5809655da0dc7d`（38原本）
- B12-8固定成果 `025521d3fd21630717533081f995aac663acce4b`（B12-9のOFFの対照。固定ランナー引数 --b128）
- B12-6固定成果 `6da3e3eb…`、B12-5、B12-2、F1、B11-4エンジン、キャッシュ、作業木（B12-8/B12-6の再現手順に同じ）
- Claude B12-8検算 `fcae2b75a7f885a96c123fb3abbbac178b6be140`

## 実行
`Code/Run_Repro.sh` を、環境変数 T B128 B126 B125 B122 ENGINE F1 CACHE TREES W REPO を設定して実行する。内容は次のとおり。
1. 固定 `Run_Maintenance.py` を無改変で ON（`--maintenance --persistent-demand`）と OFF を各2回実行（作業ディレクトリ on1 on2 off1 off2。各約30秒）。
2. 固定 `Analyze_Maintenance.py` を on1／off1 に対して実行（出力 out）。
3. リンク根 `in/`（T B128 B126 REPO ON1 ON2 OFF1 OFF2 REGEN）を作り、`python3 -I Code/Check.py in res` を実行。

## 本検算の内訳（別計上）
- 再現（固定ランナー・同一コード）: native 7原本×ON・OFF、2回実行一致、パッチ一覧、固定Analyze再生成、納品38原本のSHA-256、Source_Receipts、OFF=固定B12-8 ON。
- 内部評価（別計上）: 内部VAT_OFF補助90年次×ON・OFF（収束・共通所得構造・技術0%・A/B信号の記録）。
- 独立検算（自作式）: A/B判断連鎖、恒等式、静的算術、再集計、年次分解。
- 静的算術・模式試験は動学実証と区別して INFO／別枠。

## 保全
`Manifest.csv` は自身と `SHA256SUMS.txt` を載せない。`SHA256SUMS.txt` は `Manifest.csv` を載せ、自身は載せない。どちらの台帳も他の成果物の実バイトを列挙し、ZIPは作らない。納品後は固定Commitを空の bare リポジトリへ取得し（`git init --bare` → `git fetch <URL> <SHA>:refs/heads/chk`）、全原本（両台帳含む）のSHA-256とサイズを実バイトで比較する。
