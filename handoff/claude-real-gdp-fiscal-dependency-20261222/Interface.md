# Work接続仕様（Interface）— 実質GDP依存性解析

本件の純関数は診断専用（既定OFF・状態を持たない）。モデル本体・UI・全体ネイティブ統合は変更しない。`None`＝未識別（0扱いしない）。

## 純関数（`Code/gdp_dep.py`）
| 関数 | 入力 → 出力 | 用途 |
|---|---|---|
| `implied_labor_index(capacity,K_open,tech,K0,e=.35,y0=580)` | → 労働指数×技能（無効入力はNone） | 供給能力式の逆算 |
| `capacity_value(...)` | → 供給能力 | 式の再現 |
| `log_decomp(Ya,Ka,La,Yb,Kb,Lb,e)` | → dlnY, 資本項, 労働項, その他項 | 2系列の差の対数分解 |
| `level_decomp(Ya,Ca,Yb,Cb)` | → dY=供給+需要+交互作用（厳密恒等） | 供給／需要／交互作用 |
| `capital_roll`, `k_diff_from_formation` | 資本遷移、形成差→資本差 | 資本差の再構成 |
| `demand_margin(desired,cap)`, `binding_branch(...)` | 潜在需要の余裕、拘束分岐（未記録はNone） | 次Workの出力追加用 |
| `adverse(diff,higher_is_better,tol)` | ADVERSE／FAVOURABLE／NONE／UNID | 評価軸の方向判定 |

## 次Workへの接続（提案のみ・未実装）
1. **出力追加のみ**：FR/BI系列の年次出力に `desired_real`（=latent/d）、`branch`、`supply_slack` を記録。GDP式・係数・固定点は不変。`demand_margin(desired_real,capacity)` で余裕を算出。
2. **R0系列**：貸出・預金金利は固定OFFのまま決済区分修正のみ（SQ/F/N3/N3_BOTH×ANCHOR＝4系列、BS任意で+4）。R1−R0＝金利効果、R0−OFF＝決済区分効果。
3. 禁止事項の維持：係数変更・政策固有GDP補正・残差埋め・全83系列再計算・全体ネイティブ統合は行わない。

## 入出力
入力：固定Commitから取得した固定ファイル10点（`Data/Input_Sources.csv`）。出力：`Results/*.csv`（`Report.md` §9）。
