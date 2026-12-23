# 年次系列の列と単位

金額と残高は名目兆円。real_gdp はモデル基準価格の実質兆円。year はモデル年、case は実行識別子、fixed_case は先行Work条件識別子。比較値は同じ年のONから固定Workを引いた値。先行Workまたは今回の未確定年は比較から欠落する。

| 系列 | 定義 |
| --- | --- |
| deposit_open、deposit_close | 決済台帳の家計期首・期末預金 |
| cash_receipts、hh_old_cash_receipts | 当年取引の実払受取、旧債権の回収。旧債権回収は現在所得に含めない |
| accrual_disposable_income、HH_saving | 発生側可処分所得、既存勘定の貯蓄 |
| cash_living、living_due、accrual_consumption | 生活費の実払、識別済み現金請求の発生額、既存の消費額 |
| accrual_non_cash_or_unpaid_consumption | 発生消費と識別実払生活費の単純差。帰属、未払、範囲差を含み得る |
| net_cash_saving | 当年の受取から識別済みの生活費・利息・その他当年現金支出を差し引いた診断量。家計資金循環上の貯蓄と定義が異なる |
| principal_due_identified、principal_paid、interest_due、interest_paid | 識別できる期限到来元本、元本実払と識別利息の請求・実払。旧来元本の将来償還表は未識別 |
| floor、floor_shortfall、investable | 既存流動性床、床未達、債務・生活費・流動性床を予約した後の購入上限。2026は既存初期化で床の数値なし |
| *_demand、*_supply、*_approval、*_executed、*_unmet | 資産別希望、供給、当年の承認上限、実決済、未充足 |
| bond_funding_recipient | 新発国債の資金受取主体 GOV |
| hh_*_open_asset 等 | 既存期首・期末残高と評価変動。DEP・BOND・FUND・LOAN・OTHERを保持 |
| hh_equity_*、hh_foreign_security_* | モデルの同じ範囲で個別に識別できないため空欄。固定ROW契約の識別分は専用 ROW 列 |
| legacy_external_claim_cash | 維持した既存の輸出債権移転。新規の家計外貨・海外証券需要の決済には含めない |
| row_funding_*、row_capacity_* | 固定ROW契約・識別決済の既存系列。契約開始前・条件外は空欄 |
| household_*_net | 既存家計決済仕訳による現金純額、旧債権債務純額および純資金取引 |
| real_gdp、gdp_nominal、gg_pb、gg_debt | 実質・名目GDP、一般政府基礎的収支・債務 |
| approved_*、executed_*、arrears_hh_close | 国内信用の承認・執行、家計信用延滞期末額 |
| AP_HH、AP_ROW、AR_ROW、all_payables_close | 家計・ROWの未払、ROW債権、決済台帳の全未払 |
| government_unraised、total_issue_placed | 既存政府資金需要の未調達、政府市場の決済済み発行 |

株式・外貨証券の未識別供給は空欄、承認と実行はゼロ。観測範囲差は固定Claudeの Scope_Reference.csv と Unidentified.csv に記録されている。観測残高は加算していない。
