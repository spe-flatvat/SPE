# B12-11 独立検算の再現手順

Python 3.13（納品原本の作成環境は3.12）。raw.githubusercontent.com へは到達できないため、固定入力は局所クローンから `git archive`／`git show` で取得し、ランナー内curlは局所クローンの `git show` を呼ぶ同名スクリプトで代替（B12-3〜B12-10と同じ環境適応。固定原本・ランナー・エンジンのバイトは不変）。

## 固定入力
- 依頼書 `90de186caf3379c8503c25f72b51fddd18ba7440`（B12-11成果の依頼書 `27248f462a22a89b492a6e7f5035922ab6b20996`）
- B12-11固定成果 `f27714111eef85defac5b4d70aa8950ed2642849`（40原本）
- B12-9固定成果 `72500ce72e7f2040d281feadce5809655da0dc7d`、Claude B12-9検算 `20d3c008085285beb08787bc6d8b953168f48781`、Claude B12-10静的診断 `399e70d13a81e1478d1a973e7e074aeb31cdbca6`

## 実行（`Code/Run_Repro.sh`）
環境変数 T B129 B128 B126 B125 B122 B1210 ENGINE F1 CACHE TREES W REPO を設定して実行。内容: (1) 固定 `Static_Filter.py`、(2) 固定 `Run_Filter.py` を ON（`--decision-filter`）と OFF 各1回、(3) 固定 `Analyze_Filter.py`、(4) `python3 -I Code/Check11.py in res`。

## 内訳（別計上）
再現（固定ランナー・同一コード）／内部評価（内部VAT_OFF補助90年次×ON・OFF）／独立検算（自作式）／静的診断・模式試験（INFO枠）。

## 保全
`Manifest.csv` は自身と `SHA256SUMS.txt` を載せない。`SHA256SUMS.txt` は `Manifest.csv` を載せ、自身は載せない。納品後は固定Commitを空のbareリポジトリへ取得し、両台帳を含む全原本の実バイトSHA-256・サイズを比較する。ZIPなし・既存上書きなし。
