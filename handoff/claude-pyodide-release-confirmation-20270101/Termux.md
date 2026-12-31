# Owner向け 実機確認手順（Android・Termux）

目的: 正規wheelと実CDNを使い、公開構成で3ケースを実行して照合記録を残す。

必要なもの: Wi-Fi（通信量約100MB、Termuxのパッケージ導入分は別）、空き容量約300MB、Termux、Chrome。

## 1. 準備と起動

Termux で次を順に実行する。

```sh
pkg update && pkg install -y git python curl
curl -fsSL https://raw.githubusercontent.com/spe-flatvat/SPE/work/claude-handoff/handoff/claude-pyodide-release-confirmation-20270101/termux-check.sh -o spe-check.sh
bash spe-check.sh
```

スクリプトは取得するCommit（9f7cec89…）を固定している。`照合OK（333ファイル）` と出れば、公開ファイルは固定版と一致している。`停止:` やエラーが出たら、そこで止めて画面の文字を返送する。

## 2. 実行（Chrome）

`http://127.0.0.1:8000/simulate/` を開く。Termux は閉じない。計算中は画面を点けたままにする。

| 順 | 施策 | 非労働成長率 | 2055年度の実質GDP／所得（兆円） | 内部CSV一致 |
|---|---|---|---|---|
| 1 | 現行制度（SQ） | 0% | 460.415／233.455 | 107/107 |
| 2 | F | −0.5% | 379.740／216.308 | 12/108 |
| 3 | N3 | 0% | 439.133／183.046 | 14/107 |

1件ごとに「実計算」を押し、完了後に「照合記録（JSON）を保存」を押す。右の2列はPC試験の値で、同じになる見込み。2と3の内部CSVが一致しないのは想定どおり。

PC試験では1件2〜4分だった。端末の所要時間は未測定。

## 3. 返送

ダウンロードフォルダの次の3ファイルを、このプロジェクトのチャットに添付する。

- `SPE_ZERO_SQ_verification.json`
- `SPE_M05_F_verification.json`
- `SPE_ZERO_N3_verification.json`

記録には端末とブラウザの種類（User-Agent）が含まれる。

受け取った側は `python3 -I -B tools/check_records.py SPE_*_verification.json` で判定する。公開版の release id で完走した記録は、固定サイズ・SHA-256どおりの実行環境と正規wheelが使われた証拠になる（不一致なら画面側で停止する）。

## うまくいかないとき

- 「固定Python実行環境を取得・検証し初期化中」で停止: 通信を確認して再実行する。同じなら画面の文字を返送する。
- 途中でページが再読込される: 他のアプリを閉じて再実行する。繰り返す場合はメモリ不足の可能性があるので、そのまま報告する。
- 終了: Termux で Ctrl+C。`termux-wake-unlock` で抑止を解除する。
