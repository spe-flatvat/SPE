# Interface（次Work接続仕様）  ※全関数は既定OFF・純関数・未同定は None
モジュール `Code/plan.py`（＋前段 `expect.py`、`fundalloc.Ledger`）。

## 置換点と接続
| 置換点 | 現行（最新Work） | 接続関数 | 条件 |
|---|---|---|---|
| R2返済資金 | `max(0, 評価時預金 + 元本戻し − 総借入)` | `reconcile_funds`, `floor_identity` | 22/30で床（預金−借入=0）により資金＝元本支払。診断用。定義を変えない |
| NFC預金収支 | 台帳4列 | `deposit_bridge` | 閉じる(残差1.4e-13)。`nfc_ledger_repayment_net`の符号意味は未同定 |
| 契約返済 | 資金の残りで元本 | `apply_payment(instalments,funds,order)`（OLDEST/NEWEST/PRO_RATA） | 繰延・借換なし。順序は延滞の年齢構成だけを変え総額は不変（採用順序なし） |
| 期待営業現金 | 空欄 | `expected_operating_cash(PERSIST/SCALE_BOTH)` | PERSISTは前年のモデル営業現金（`trial_operating_cash`）で仮置き。SCALE_BOTHは請求書受取−支払に適用すると全24行で負となり定義棄却 |
| 事前計画 | なし | `investment_plan(opening_deposit, expected_op_cash, due, wanted, opening_cap)`、`reapprove` | 契約返済を先に置き、残りを投資へ。当年実現売上を入力にしない。再審査は既承認額を再利用しない |
| 輸出決済 | 現金0（terms UNIDENTIFIED, cap 0） | `export_settlement(accrued, row_cash, offset_cap)` | ROWは自己資金のみ。offset_capはNone=未同定=相殺0 |
| 必要現金割合 | なし | `required_export_cash_fraction` | 算術のみ。目標でない |

## 時点別入出力
OPENING（期首預金・契約期日・延滞・開放与信上限・前年実績）→EXPECT（期待産出・期待営業現金）→SCREEN（開始時上限）→DELIVERY→SETTLE（受取・返済・輸出決済）→CLOSE。`expect.InfoSet` で後段値の前段読みを拒否。

## 契約・決済台帳
契約: (満期年, 未払額)のリスト。支払は資金で上限、重複支出は `fundalloc.Ledger` が拒否。輸出請求: accrued = paid + offset + unpaid（試験済み）。

## OFF回帰・限定ON判定基準（事前固定）
(1) ネイティブでOFF時に既存出力とバイト一致 (2) 試験（117＋106）全通過 (3) 資金保存・対向・上限の恒等式 ≤1e-8 (4) 候補ごとの根拠が Results/Unidentified.csv の解消条件を満たす。
輸出現金・相殺は支払条件・通貨・合意の根拠が揃うまで内生ONにしない。契約優先計画（契約返済を先、残りを投資）は、ネイティブでは投資が先に決まり元本が残余になる点との差（PERSIST計画は24/24で満期全額返済、ネイティブは7/24）を限定ONで検証する対象。分岐の消滅だけを妥当性の根拠にしない。

## 未同定と解消条件
Results/Unidentified.csv 参照。次Workで4政策30年内生比較・代表枝感度を行えるのは、上記(1)–(4)を満たす候補に限る。現状は輸出決済・期待営業現金が限定STOP。
