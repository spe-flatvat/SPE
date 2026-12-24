# Interface — 候補CR（信用リスク形成・貸出金利提示・企業借入判断）

全スイッチ既定OFF。OFF時は既存出力と85 CSVバイト一致（CR0=B0）。

| 環境変数 | 値 | 内容 |
|---|---|---|
| SPE_CR_RISK | ON | 信用リスク形成のみ（延滞フロー/回復/損失の分離、履歴保持、PD累積・年率EL、LGD、右側打ち切り）。銀行の貸出評価（PD/LGD）に反映 |
| SPE_CR_PRICE | ON（要RISK） | 銀行が貸出金利を提示：quote=max(帳簿0.0061, 預金0.0056+年率EL+マージン0.0004)。引出し済コホートの契約利息に上乗せ（NativeBankIncome）。評価専用の変更ではない |
| SPE_CR_HURDLE | ON（要PRICE） | 企業の借入判断：直前に承認された年の自己資本収益率ρ(os_nfc/資本)が提示金利未満なら借入要求0。強制借入・plugなし |
| SPE_BANK_RISK | — | CRと排他（B/BFとは併用不可、起動時エラー）。E/Aは独立で併用可（本納品ではE/A併用は未実行） |

状態更新：AgentYearで年次受理(commit)後に1回のみ（record_accepted/record_return/record_quote。重複記録は例外）。
追加診断列（CR ON時のみ、Credit_Annual）：cr_quote, cr_el, cr_pcum, cr_loss_given, cr_status, cr_demand_plan, cr_hurdle_rho, cr_hurdle_declined。既存列は不変。
変更ファイル：AgentYear, NativeBank, StagedNFC, NativeChoice, NativeCredit, NativeBankIncome（Overlay.patch、E/A/B/CR累積）、新規 expbank.py。
定数（artificial、校正なし）：LGD 0.5、水平5年、PD下限0.001、EL下限0.0001、マージン0.0004、NOISE 1e-9。tolerance 1e-8/1e-12・反復上限1800は不変。
