# M24ar 最終実行条件（案）

出発点は `Config/Public_Candidate_Profile.json`。承認された条件ではない。

## 固定するもの

- パッケージ：`handoff/chatgpt-m22-integrated-runtime-20261224`（最終変更commit `9a96881749a195dc739e938c9da17b8ba026c015`）
- 実行コード：本納品の `Runtime/bank_cb` で `ROOT/stages/bank_cb` を置き換える
- 入力：`Config/Common_Base_Input_IO2020_M24ao.csv`、`Config/Export_Path_M24j_SQ.csv`
- 本納品の固定commit（納品後のレシートを参照）

## 実行行列

| 区分 | ケース | 本納品で計算済み |
|---|---|---|
| 本線P：SQ・F・N3 × 0%・−0.5% × 平時 | 6 | 済 |
| 本線P：台湾・南海・複合 × −0.5% | 9 | 済 |
| 本線P：台湾・南海・複合 × 0% | 9 | 未 |
| S0〜S5をPの条件で | 必要な範囲 | 未（M24apは旧条件） |
| 感度：V2、N3法人税3読み | 10 | 平時−0.5%のV2、0%・−0.5%の法人税は済 |

公開する条件は、すべてM24arで最終commitから計算し直す。

## 実行前に決めること

1. 元本の記帳順（`SPE_PRINCIPAL_BOOKING=AFTER_RECEIPTS`）を含めるか。
2. 反復回数の超過（C13）の扱い。
3. N3自己負担の率（本文5割／指定5.5割）。
4. S系列をPにそろえるか。

## 通すべき検査

`Code/checks_aq.py`（A01〜A06、C、P系）。追加スイッチを切った回帰はM24apの `Results/Raw_Run_Hashes.csv` と比べる。

## 独立検算で優先して見る点

- 決済順序と記帳順（`CashBridge.py`、`Intraperiod.py`）
- 自己負担の非課税と価格指数（`CommonBase.py`）
- 家計の現金所得と台帳の一致
- 反復回数超過年の収束
