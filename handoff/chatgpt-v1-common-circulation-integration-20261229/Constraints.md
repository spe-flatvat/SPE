# 共通制約の根拠と研究用変更

| 規則とコード | 分類と作用 | 今回の扱い |
|---|---|---|
| SPE_ROW_FA=GDP:0.023、NativeROWFunding.prepare | M24acの対外取得モデル枠。WITHINでは追加家計需要が他主体の枠を圧縮 | ORDERSでは主体注文と資金余力の合計で総量を形成。2.3%は既存基礎注文の尺度として残す |
| WEIGHT、MIX、YIELD、満期99年 | コード注記では日銀資金循環FY2025の構成とBOP/IIP。99年は期間内の償還を省く実装 | 維持。償還・評価替えの長期感度は未識別 |
| HH_PASS=.5 | 採用済みの追加家計需要の対日支払接続率 | 維持。実取引は対象円建て契約が成立した場合のみ |
| cap_borrower_nfc、signed_operating_cash | 前年利益倍率6と残元本、返済能力の審査 | 上限据置。既存VIABLEの条件付き借換えを有効化 |
| k_min、liq_min、CB_CEILING | 総資産約3.71%、準備代理約13.16%、中銀借入10%預金上限。実制度比率の直接再現を意図しない | 据置。貸出・貸出損失・中銀適格性を別々に評価 |
| 利益連動宣言、FIN自己現金、旧支払優先 | 宣言と支払が別条件。未払配当と資本控除が資金不足中も増える | CAPACITYは受理済み前年の利益、資本余力、自己資金・準備、既存債務で宣言額を制限。数値条件が回復すれば宣言可能 |
| f_repay_paid／surplus_paid | 償還がない年に前年支払を参照し得る | 年次試行で初期化。FIXが修正だけの対照 |
| TOL、WEDGE_SOLVER、SOLVER_GUARD | 計算上の受理判定 | 許容差と反復条件を維持 |

2.3%枠はM24acを示す実装注記と正式設定で確認した。2.3%自体を恒久能力として指定したOwner裁定や、同値を導く一次統計原表は確認できた固定資料では特定できなかった。正式構成採用の証拠を、個別係数の制度的・実証的根拠とは区別する。

[正式V1](https://github.com/spe-flatvat/SPE/tree/5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1/engine/m24_v1)  
[正式構成Owner裁定](https://github.com/spe-flatvat/SPE/blob/de4b0200f1d6c2261f214e209b114692a9111ef5/handoff/chatgpt-post-m24-final-public-structure-owner-rulings-20261229/Owner_Ruling_Receipt.md)

財務省の2025年速報は、金融収支を直接投資、証券、デリバティブ、その他、準備に分け、資産・負債をそれぞれ記録している。同年の対外株式・投資ファンド持分の資産増は0.28兆円で、直接投資の資産増は32.785兆円。国際収支の複式性は、日本の経常黒字を居住家計の円建てROW債へ一律に振り向ける条件を意味しない。金融庁のNISA調査は口座と買付を扱う。NISA買付を国外最終エクスポージャー、円建て新発債需要、対日輸出決済原資へ直接換算する観測値は得られていない。今回の追加家計注文は既存SPE家計資産選択の受理済み希望を使い、NISA係数を追加していない。

[財務省 2025年国際収支速報](https://www.mof.go.jp/policy/international_policy/reference/balance_of_payments/preliminary/pg2025cy.htm)  
[金融庁 2025年12月末NISA調査](https://www.fsa.go.jp/policy/nisa/20260703.html)
