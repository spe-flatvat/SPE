# RP-024 公開後アフターフォロー 計算・技術補完（Claude、2027-01-01）

依頼書固定Commit: 4365136b427fbdeefcd43c05f0d5cfeb407c84cb

| 区分 | 状態 | 入口 |
|---|---|---|
| A 平時6ケース | 6件完走、公開採用前の候補 | `A_peacetime/Report.md` |
| B 中級Pyodide差異調査 | 調査完了、基盤の変更なし | `B_pyodide_difference/Report.md` |

## 初級COMPARE担当向け

- 値: `A_peacetime/comparison/Comparison_Annual.csv`（`risk` は `NONE_PZ` と `COMPOUND`）
- 定義: `A_peacetime/comparison/Indicator_Definitions.csv`
- 注意: −0.5%の実質GDPは、N3とSQの大小が平時と複合リスクで大きく異なる（Aの報告第6節）。

## 既存成果の索引

| 成果 | 所在 |
|---|---|
| 正式Engine v7.0 | main d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74 `engine/m24_v7_candidate/` |
| 複合6ケースの正式年次表 | fe09cb5f `handoff/chatgpt-v7-main-install-finalization-20261231/data/Annual.csv` |
| 複合6ケースの生原本 | 41f11002 `handoff/chatgpt-v7-final-execution-20261231/data/Raw_Index.csv` が示す固定参照 |
| v7独立検算 | `handoff/claude-v7-final-independent-20261231/` |
| 公開実行基盤の確定 | c156f4bc `handoff/claude-pyodide-final-base-20270101/` |
| 差異の先行調査 | 2bdb36d0 `handoff/claude-pyodide-release-confirmation-20270101/` |

## 境界

正式Engine本体、main、公開ページ、正式値は変更していない。正式公開、再Acceptance、HOLD解除、RP-024 Closeはしていない。
