# Interface（Work接続仕様）
## 置換点（既定OFF）
1. 下限: AgentYear.patch の floor_open = floor_n×NFC_dep_obs/600×前年名目GDP → `workingcap.operating_floor(outflows_ex_contract, days, includes_contract=False)`。入力は前年の営業支出（モデルの売上−営業利益、Workで出力が必要）と日数（未同定）。
2. 営業現金: `operating_cash`（当年試行値）→ 期首の `expected_cash(history, gdp_history, rule)`。history は前年以前のみ。当年の試行・確定値は計画改訂 `plan_revision` と期待誤差に記録。
3. 資金連鎖: `CorporateFunding.plan` と同等の `fund_chain(...)` が下限→使用可能預金→契約後資金→投資不足→信用申請を一括計算（Work台帳377行と一致）。
## 時点別入出力
期首: opening, restricted(=0, 未同定), floor（前年情報）, expected_cash（前年以前）。年中: 契約支払(commitments)、維持・拡張需要、承認額(銀行側)。期末: 当年営業現金実績→期待誤差を次年の履歴へ。
## 台帳対応
operating_floor・operating_cash・contract_commitments・opening_discretionary・investment_self_funds・credit_request・credit_approval・unfunded_prior_uses・maintenance/expansion は Corporate_Funding_Ledger の列と同名。追加列案: expected_operating_cash、expectation_error、plan_revision、floor_days。
## OFFで従来一致
本モジュールは呼ばれない限りモデルに影響しない。fund_chain は既定値でWork台帳を差0で再現（Chain_Replay.csv）。ネイティブ側の既定は環境変数（例 SPE_WORKCAP=OFF）。
## 限定ON事前判定基準（案）
(a) 未来情報遮断（摂動不変）、(b) 非負・二重使用なし・信用は申請以下、(c) OFFで従来と差0、(d) 日数・期待則は人工感度として明示し、採用基準にGDP・税・利益増、延滞減、信用拡大、正の戻し資金を用いない、(e) 銀行承認・供給制約は変更しない。
## 未同定
Unidentified.csv 参照（売掛買掛在庫日数、必要流動性日数、売上費用フロー写像、現金ギャップ内訳、期待係数）。
