# Interface.md — Work向け接続仕様（F広基化・仕入控除・損税）

## 1. API（Code/f_base.py、`tax_policy.py`・`fulfilment.py`は759be749と同一バイト）
- `sales_tax(S0,r,phi)`、`embedded_tax(P,r)`、`vat_return(T,C)->{payable,refund_liability,net}`
- `taxable_ratio(rho0,share)`、`input_credit_split(P,r,rho0,share)->{credit,elimination,nondeductible,...}`
- `compensation_overlap(K,elimination,"KEEP"|"ABOLISH")`、`payer_split(T,phi,shares)`
- `classify_real_estate`/`consumption_addition`/`taxable_base`/`education_base`（未識別=None）
- `RefundLedger`（claim/pay/outstanding）、`medical_year(...)`（閉合する移転を返す）、`f_pool(delta_identified, medical_gov_net)`
- 既存: `tax_policy.TaxLedger/RebateLedger/rate_f/broaden_share_f`、`fulfilment.Session`

## 2. 入力表
| 項目 | 供給元 | 状態 |
|---|---|---|
| 医療税込受取（現金払い） | SS_MED国内市場購入（Work `medical_domestic_cash_base`） | モデル観測 |
| 課税仕入割合θ | Data/Parameters.csv（標本感度0.46〜0.59） | 診断（全国値未識別） |
| ρ0・κ・φ・補てん方針 | Parameters.csv／Work設定 | 診断 |
| 支払構成比 | Parameters.csv（国民医療費制度区分） | 観測の支払構成を転嫁配分に仮定 |
| 教育/土地/賃貸の売上 | 未取得 → Noneを渡す | 未識別 |

## 3. 置換点・年内順序
Workの`FBroadening`（売上税のみ）を `medical_year` に置換。年内: 納品確定（fulfilment.Session.commit）→ MED請求書のTaxLedger.accrue（現金分のみ現金収納、信用履行分はtax_payable/tax_receivable）→ 仕入控除は**納品済み課税仕入**に限り`input_credit_split`→ `vat_return`で納付/還付債務 → 還付は現金上限で`RefundLedger.pay`（不足は債務維持）→ 補てん方針（KEEP時は重複フラグ）→ 2036以降のみ`f_pool`が正のときに`RebateLedger.plan`（前年確定現金、重複プール拒否、危機時繰延）。
trial/commit/discard は`fulfilment.Session`に従う。対応する政府・企業・保険者の相手方仕訳はTaxLedgerのentries（seller.tax_payable/GOV.tax_receivable）を使う。

## 4. 回帰条件（S1〜S5）
OFFで全関数が0。S1〜S5のSQ・F既存系列は税源台帳を呼ばない限り不変（Work 989a56b7のON/REPEAT/OFFバイト一致を維持）。新規系列は診断で、固定結果と混在させない。

## 5. 次回限定30年比較の最小条件
(a) 教育・土地・不動産の売上総額（一次統計）またはNone維持の明示、(b) 医療の課税仕入割合の全国値または感度の固定、(c) 補てん廃止・診療報酬改定規則の所有者決定（なければKEEP重複フラグのみ）、(d) F還元の基準線（確定現金のF−SQ）と50:50対象の定義、(e) SQ消費税22%残余の扱い、(f) 医療以外（患者負担・介護・輸入）の範囲、(g) 還付の資金源（現金上限・債務維持、自動調達なし）。N3・既存モデル構造は範囲外。
