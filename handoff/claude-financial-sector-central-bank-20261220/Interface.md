# Interface｜Work向け最小接続点と内生比較候補

## A. 最小接続点（純関数、Code/fin_sector.py）
| 関数 | 入力 | 出力・規則 |
|---|---|---|
| `reclassify(book, src, dst, asset, x, counter, y)` | 既存資産x・対向負債y | 同時移動。x≠yは純資産移転として拒否。連結・各部門純資産不変 |
| `swap_with_central_bank(book, bank, x)` | 銀行債券x | 銀行BOND−x・準備預金＋x、日銀BOND＋x・準備預金負債＋x |
| `boj_buy_existing(book, seller, x, authority)` | 既発債売却 | authority無しは拒否。準備預金創出あり |
| `boj_buy_primary(book, x, authority, funding_path)` | 新発債 | 権限と資金経路の双方が無ければ拒否（主診断では呼ばない） |
| `tax_payment` / `government_payment` | 預金↔政府預金 | 準備預金・預金負債が同時に動く。政府資金が無い支払は拒否 |
| `interbank_transfer` | 準備預金 | 準備預金総額・日銀負債は不変 |
| `currency_withdrawal` | 預金→通貨 | 預金・準備預金減、通貨負債増 |
| `boj_income(...)` | 保有・利率・準備預金 | 納付金は利益の範囲、損失は繰越（補填なし） |
| `bond_cash_split(...)` | 額面・利率・価格変化 | 利払いは現金、評価は非現金、元本は満期のみ |
| `insurer_budget` / `foreign_budget` / `shared_budget` / `finite_purchase` | 資金・意思 | 流動性下限、確認済み円資金とFX上限、共通予算の二重使用拒否 |
| `forbid_diversion` | 制度資産→政府/家計 | 拒否 |
| `Session.trial/commit/discard` | 年次 | 二重commit拒否、OFFで状態保存 |

Workへの接続順（提案）：①開始残高に対向負債つきの部門表を持たせる（観測欄と代理欄を分離）→②日銀勘定を人工試験専用の別勘定として追加（主計算では権限なし）→③Work既存の政府債市場（Government_Market）の購入主体に、確認済み預金を持つ主体のみ追加→④非銀行購入はFIN信用容量と共通予算を介さずに預金移転として記帳。

## B. 内生比較候補（実行していない）
1. 保険・年金の保険料／給付フロー内生化（K3の資金源）。2. 海外の円預金と国際収支制約（自動BOP補完ゼロのまま）。3. 日銀BS対向負債（通貨・政府預金・当座預金）の開始残高同定。4. 国債価格・利回りと評価損益の内生化。5. 借換・償還の主体別配分。6. 家計購入余力の年次再導出。
いずれも次回Workで固定入力・許容誤差を事前宣言してから実装する。
