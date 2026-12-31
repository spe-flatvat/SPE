# 統合手順（研究差分）

基底：`55e8801ec4e4d63e93d0bb91bb832734605eb633` の `handoff/claude-v1-capital-target-investment-20261231/` の研究ステージ。

| ファイル | 変更 | スイッチ | 既定 |
|---|---|---|---|
| `WageScarcity.py`（新規） | 労働の不足度、賃金の上乗せ、目標資本の倍率 | `SPE_WAGE_SCARCITY`、`SPE_WAGE_SCARCITY_DECAY`（0.2）、`SPE_INVEST_WAGE=ON` | 未設定＝変更なし |
| `AgentYear.py` | 上の値を賃金と目標資本に掛け、`WS_*` 列を記録 | 同上 | 同上 |

依存：投資接続は `SPE_STRUCT_CAPITAL=USER_COST` の目標資本に効きます。`SPE_PW_WAGE` との併用は未検証です。

推奨：**統合版の既定にしないでください。** 3つとも研究用です。
