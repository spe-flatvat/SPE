# Reproduce.md｜B12-8独立検算 再現手順（DRAFT）

## 固定入力
依頼書 `96846833fdec26ec132ecf19a68d75357bb6efb7`／B12-8成果 `025521d3fd21630717533081f995aac663acce4b`（38原本）／B12-8依頼書 `4c34712d…`／B12-6成果 `6da3e3eb…`／Claude B12-6検算 `f76a555f…`／B12-5 `72b5b97e…`／B12-2 `ef855fca…`／B11-4固定エンジン・F1・固定キャッシュ（Source_Receipts.csvの13件をR-SRCがgit showで照合）。

## 手順
1. `Code/Run_Repro.sh`: B12-8固定の `Run_Investment.py` を**無改変**で ON（`--new-expansion --common-income`）・OFF（`--common-income`）各2回、並列1で実行。
2. 固定 `Analyze_Investment.py` で出力25ファイルを再生成。
3. `python3 -I Code/Check.py <ROOT> <OUT>`（自前コード。固定のRun/Analyze/Signalは読み込まない）。

## 実測
- 実行時間: ON 30.53/30.09 s、OFF 30.71/30.47 s（2コア。納品記録は ON 38.43 s／OFF 42.02 s で機械差）。
- native 7原本×ON/OFF、固定Patches.json、Analyze再生成25/25が納品原本と実バイト一致。実行1＝実行2。OFFの4台帳はB12-6固定ONと実バイト一致。固定検証 6,678件×2・追加3,386件・失敗0。
- 再現（同一コード）・独立検算（自前）・内部評価（内部VAT_OFF補助）は別計上。

## 環境適応（結果に影響しない）
Python 3.13（納品は3.12）。raw.githubusercontent.com遮断のためcurl代替shim（ローカルクローンからgit showで同一バイトを供給）。固定原本・依存原本は無改変。新規感度・反実仮想・モデル改修・全系列再計算は実行していない。Repro/には再現ラン1の主要台帳8本のみ同梱（他は固定成果と同一バイトであることをCheck.pyが実バイトで確認）。
