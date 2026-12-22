# Work 接続仕様（次回Work 限定ネイティブ統合用）

## 1. 結論に基づく接続方針
既存の貸出利息は「期首の総貸出残高（増分コホート含む）× 利率」で既に発生しており、`NativeCredit` の増分利率ゼロは二重計上防止。**増分貸出に別途利息を足してはならない**（`bank_income.eligible_cohort` と Results/Interest_Path_Trace.csv が証跡）。改善対象は「利率の水準と利益→資本・流動性の伝達」で、いずれも観測根拠が単年・範囲差のため、既定OFF・診断のみ。

## 2. 純関数（Code/bank_income.py、既定OFF）
| 関数 | 役割 |
|---|---|
| `eligible_cohort(origination_year, first_live_year)` | 2026年末の既存残高は既存利息経路に任せ、重複付与を防止 |
| `incremental_interest`, `margin_bounds` | 利息と純利ざやの区間（預金費用は上限のみ観測。点推定しない） |
| `interest_entries`, `settle_interest` | 借り手預金DR／銀行利息収益CR（準備に触れない）、発生と現金の分離 |
| `required_reserve_release`, `reserve_effect_of_profit` | 利息・留保は預金を減らし必要準備を liq_min×額だけ解放。準備代理は自動増加しない（0） |
| `equity_update` | 資本=期首+留保−引当（既存の厳密式）。追加所得は税が同定された場合のみ算入 |
| `capital_status` | 資本制約の拘束／非拘束を明示（現行出力では全系列非拘束） |
| `profit_chain`, `sector_remainder` | 利益連鎖（営業余剰+受取財産所得−支払）、部門分離の残余（比率配分しない） |
| `BankIncomeLedger(enabled=False)` | trial/commit/discard、年1回、重複・期首不連続・非均衡・BOJ権限・反実仮想を拒否 |

## 3. 置換点・入出力
置換点は `fin_credit` の利息・留保・配当計算の直後（`net_int_new`、`pre_equity`）と、`NativeReproduction` の準備ロール。入力: opening loans HH/NFC、deposits_open、interest ledger（direct_loan_interest, direct_deposit_interest）、retention、provision、liq_min、k_min。出力: 利息accrual/cash、必要準備解放、資本比率・資本制約状態、台帳状態。

## 4. 二重計上防止・年次収束・翌期繰越
(1) 既存残高・増分コホートとも既存経路の利息に含まれるため追加付与なし。(2) 利息の借り手側費用は必ず対向記録（片側のみの銀行収益は不可）。(3) 年次: 期首=前期末（equity, deposits, reserves）を台帳で検査、年1回確定。(4) 翌期の自由流動性への伝達は預金減少→必要準備解放のみ。

## 5. OFF回帰・限定ON比較
OFF=現行出力（Profit_Formation_Trace: 利益連鎖差0、資本ロール差〜1e-13）。ON比較は次の条件のみ: 固定8系列（SQ/F/N3共通個人税/N3置換100%のS3a・BS）、C−0.5%平時、2026名目600/実質580、制度枠不変、BOJ引受0・新規準備供給0、引受能力緩和なし、観測利率はFY2025単年のため2027–2055の経路としては使わず**感応度**としてのみ（R1: 貸出利回り1.24%、R2: R1+預金費用を上限0.287%）。借り手側の現金費用（家計・企業の可処分資金の減少）を同時に評価しないONは認めない。

## 6. GDP・消費・投資・財政への伝達経路（未評価）
銀行利益↑→（留保）預金↓→必要準備↓→翌年の自由流動性↑→企業貸出・国債引受の承認 ／ 同時に借り手の利払い↑→企業・家計の資金↓→投資・消費↓。後者を評価していないためGDP効果は未確定。内生効果と固定入力算術を混同しない。

## 7. 未同定と必要証拠（Results/Required_Additional_Outputs.csv）
銀行単体の損益計算書（利息・手数料・経費・税・配当）、利息基礎台帳、部門別BS（銀行／非銀行／保険年金）、保険年金現金台帳、2027–2055の金利経路根拠。
