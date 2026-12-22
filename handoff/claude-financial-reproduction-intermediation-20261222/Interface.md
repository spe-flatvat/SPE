# Work 接続仕様（次回Work 限定ネイティブ統合用）

## 1. 置換・追加点（既定OFF、OFFは現行出力と同一）
| 点 | 現行 | 追加（`Code/fin_reproduction.py`） |
|---|---|---|
| 銀行自由流動性 | `proxy_at_screen − enc − liq_min × deposits_at_screen` | `free_liquidity_screen`（同式。None→None） |
| 候補順位 | HH→NFC→GOV→ROW、共有プール消費 | `sequential_candidates`（承認・不足・理由・必要流動性・前後プール。資金追加なし） |
| 貸出実行 | 預金+、準備−leak(5%)、必要準備+ | `loan_creation`（預金・貸出・準備・自由流動性の増減を明示） |
| 返済 | 預金・貸出−、準備不変 | `loan_repayment`（準備は自動で増えない。自由流動性は liq_min×返済額だけ回復） |
| 準備・預金の更新 | 厳密恒等式 | `reserve_roll`, `deposit_roll`, `continuity`（ハードチェック） |
| 保険年金プール | investable=預かり−floor−給付代理、購入=min(investable, willing, 残り発行)、期末=期首+利札−購入 | `investable`, `insurer_purchase`, `custody_roll`（保険料・給付現金が同定されたときのみ加算、未同定は UNIDENTIFIED_POLICY_CASH で預かりに入れない。公的社保は拒否） |
| 台帳 | — | `ReproductionLedger(enabled=False)`: trial/commit/discard、年1回、重複・期首期末不連続・非均衡・BOJ権限・反実仮想を拒否 |

## 2. 必要入力（年次、固定出力に既存）
Bank_Annual: reserves_open_proxy, bank_cash_flow, reserve_leak_memo, proxy_encumbered, liq_min_parameter, deposits_open, legacy_deposit_net, principal_repaid, deposits_created, equity_open/close, retention_for_equity, provision。Candidate_Liquidity: requested, screened, reason, 費用係数。Insurance_Annual: custody_open, coupon_paid, floor, policy_benefit_diag, willing, ins_actual。

## 3. 出力
承認・不足・理由・必要流動性・前後プール（候補別）、準備・預金・資本ロール差、保険カストディ ロール差、状態フラグ（UNIDENTIFIED_POLICY_CASH 等）。

## 4. OFF 回帰
Results/Candidate_Sequence_Reproduction.csv（928候補、差0）、Free_Liquidity_Reproduction.csv（240行、差0）、Bank_Roll_Audit.csv、Insurance_Pool_Audit.csv が既存出力との一致証跡。

## 5. 未実装（根拠不足のため実装を強制しない）
保険・年金の保険料・給付・満期償還の現金台帳と再投資、銀行の貸出・債券利息による利益形成（net_interest_new=0）、bank_cash_flow の相手方別内訳、非銀行金融法人。必要追加出力は Results/Required_Additional_Outputs.csv。

## 6. 限定ネイティブ比較条件
SQ/F/N3/N3置換100%のS3a・BS対（既存8系列の範囲）、C−0.5%平時、2026年名目600/実質580、制度枠不変、BOJ引受0、新規準備供給0、引受能力の緩和なし、地方余剰・政府預金・社保積立の自由使用なし、C3不採用、C4/CF4 HOLD。ONは同一入力でOFFとの差を診断表示するのみで、既定にはしない。
