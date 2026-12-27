# 独立検算への引継ぎ（M24ar）

本納品の検査はすべて作成者の自己検査で、独立検算ではない。

## 入口

- 固定条件：`Config/Public_Candidate_Profile.json`、`Config/Jobs.txt`
- 再現：`Reproduce.md`。期待値は `Results/Raw_Run_Hashes.csv`（全出力の実バイトSHA-256）
- 回帰：`Results/OFF_Regression.csv`（追加した切替をすべて外すと M24ap と一致するか）

## 検査条件

- 許容差：残差 1e-8、保存則は `Code/checks_ar.py` の各IDに記載。緩和していない。
- 反復回数：C13（従来の定義）と C13Y（1年分の実評価回数、M24arで追加）の両方。

## 優先して見てほしい点

1. `Runtime/bank_cb/WedgeSolve.py` の端点判定。下端の解が元の残差・価格・資金の受入条件を満たすか。
2. C13の行番号の指摘。`AgentYear.py` の `record()` が `len(history)+1`（全年の通し）を `iteration` に書く。
3. 端点判定の前後で差が残る出力（`Results/Solver_Before_After.csv`）。
4. N3の医療負担（`NativeSSBurden.py` の N50・N50CAP）と、20.4%の近似の置き方（`Code/copay_effective.py`）。
5. 決済順序と記帳順（`CashBridge.py`、`Intraperiod.py`）、自己負担の非課税と価格指数（`CommonBase.py`）。
6. 帰属家賃が現金所得に入っていないこと（`ledger.csv` の営業余剰の流れ＝os_hh＋家計の固定資本減耗−持ち家分）。
7. 介護基金の2026〜2027年の受取と支払予定の差。
