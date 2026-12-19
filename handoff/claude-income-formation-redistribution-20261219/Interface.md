# Interface.md — 共通所得形成・再分配モデルの接続契約と置換境界

## 1. 入力（Work連携契約）
`Data/Baseline_Intake_2026.json` は Work の `spe-agent-baseline-v1`（model_year=2026）形式。`observed_accounts`（FY2024観測 97件うち6件MISSING）、`opening_2026`（期首 11件）、`flows_2026`（2026モデルフロー 9件）を分離。各レコードに sector,item,period,timing,side,unit,definition,source_ref,value,status を持ち、MISSINGは value=null と missing_reason。Work `Code/Connect.py: load_baseline` の検証論理を移植して検証済み（Logs/Run.log）。**Work実体での `--baseline` 実行は未実施**（Work側Connect.pyを本環境で結合実行していないため、形式適合＝移植検証のみ主張する）。

## 2. 共通側が提供するもの / 受け取るもの
- 共通側（`Code/run_income.py` `IncRun`）: 付加価値側→所得形成（雇用者報酬・営業余剰・混合所得・生産税−補助金・CFC）、再分配（財産所得・所得税・社会負担・現金給付・その他経常移転）、部門勘定、台帳。政策固有の率・規則は持たない。
- 政策アダプタ（`extra_transfers(t, ctx)`）: 取引 `Transfer(payer,payee,item,amount)` のみを供給。共通側は決済し台帳へ記録する。政策別の税率・給付式は共通側に置かない（検査 INTERFACE 2件）。

## 3. 状態遷移
`trial(t)`: 台帳の深いコピーで年を計算し破棄（確定済み台帳・行を変更しない）。`year(t)`=commit（期首→取引→期末スナップショット→繰越し）。discard は trial の復元。繰越しは期末残高が翌年期首。検査 TRIAL 2件（二重計上なし）。

## 4. 既存モデルとの境界（置換境界）
| 領域 | 本実装での扱い | 置換していないもの |
|---|---|---|
| 名目GDP・実質経路 | B12-12固定経路をそのまま使用 | 再解決しない |
| 家計消費・設備投資 | 固定の需要経路（0.6×GDP基準の消費、実現形成）を観測部門比率で分配して決済 | 消費・投資の行動方程式の置換は未実施 |
| 財政 | 固定財政（税収・給付・利払・国債発行）を台帳へ決済 | 財政再解決・国債制約なし |
| 物価 | 固定デフレーター | 変更なし |
| 所得 | 本実装が新規に算出（所得形成・再分配）。旧 `b5_wage_bill`=家計の第一次所得と解釈（仮説H1、検証済み） | 旧賃金×消費の結合は残る |
| 実質キャパシティ | 固定B12-12経路 | 変更なし |

## 5. 機械可読出力（後続の消費・投資モデル向け）
- `Results/Scenario_Annual_All.csv`（シナリオ×年、部門別 NL・NW・預金・貸出・所得項目）、`Results/Sector_Annual_30yr_FULL.csv`（FULL条件の部門別30年表）、`Results/Unidentified_Items_Annual.csv`。列は sector 接頭辞（NL_/dNW_/NW_/DEP_/LOAN_L_）で一貫。
- 後続の消費モデルは `HH_disposable`・`DEP_HH`・`LOAN_L_HH` を入力に取り、投資モデルは `NFC_disposable`・`DEP_NFC`・`LOAN_L_NFC` を入力に取る想定（接続は未実装）。

## 6. 注意
- 2026は基準年（形成0、CFC 0）のため 2026 の営業余剰・残高は人工値。比較は2027年以降。
- 財産所得・その他経常移転は相手先行列が無いため清算勘定 CLR 経由。CLR の純貸出を配分せずに報告。
- 金利パラメータ（r_dep=0.0056, r_loan=0.0061, 増分ストックのみ）は未校正の診断値。
