# M22 実行基盤

| 接続 | 固定原本と役割 |
| --- | --- |
| Setup.sh | Pins.txt のGitコミットを空bareに取得し、完成ステージ、ランナー入力、M21固定入力を展開 |
| StageHook.py → RunSelected.py → NativeDispatch.py | 固定M21の初期条件を準備し、完成済み bank_cb に接続 |
| AgentYear.py、CashBridge.py | 年次試行、受理、現金台帳、ROW識別決済、S1 |
| NativeHHAsset.py、NativeCommonMarket.py | 固定済みの家計配分と金融市場の接続 |
| Run.sh、Representative.txt | 共通市場・家計配分ON、候補Aの既存条件を選択 |
| Compare.py | CM_ONの生CSV集合と固定SHA-256を照合。個別原本がある系列はサイズも直接照合 |

ステージのコードは固定納品 a04c73f507183dc091c28ef7dfd5ecc1ff6d5de7 の原本を使う。準備中に呼ぶ既存 Prepare.sh は固定データの配置を担当する。モデルの過去差分の再適用は不要。未識別項目、既存閾値、F・現金15の2051年限定STOPは先行版の状態を引き継ぐ。
