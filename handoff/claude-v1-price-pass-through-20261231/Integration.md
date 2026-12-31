# 統合手順（研究差分）

基底：`6204bd4a8b13fa7cb7788bac6004f80da618c057` の `handoff/claude-v1-wage-scarcity-20261231/` の研究ステージ。

| ファイル | 変更 | スイッチ（既定） |
|---|---|---|
| `PriceCost.py`（新規） | 人件費比率の上昇の価格転嫁 | `SPE_PRICE_PASS`（未設定＝変更なし）、`SPE_PRICE_PASS_INDEX`（0.5）、`SPE_PRICE_PASS_SPEED`（0.5） |
| `StructPrice.py` | 国内物価上昇率に転嫁分を加える | 未設定なら加算ゼロ |
| `AgentYear.py` | 前年の行から転嫁分を計算し、賃金に係数を掛け、`PC_*` 列を記録 | 同上 |

`SPE_STRUCT_PRICE` を使う価格経路でだけ働きます。統合版の既定にはしないでください。
