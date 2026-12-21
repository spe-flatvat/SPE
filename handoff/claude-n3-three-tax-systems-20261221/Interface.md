# Work接続仕様（N3三系統税制）
## 置換点
- 既存の家計「所得に課される税」（Work `income_tax_accrued`、SNA 2.1(1)＝所得税＋住民税）を、N3の WAGE/BUSINESS/FIN 系統税で置換（REPLACE）または併存（COEXIST）。その他の経常税（SNA 2.1(2)）、社会保険料、消費税、法人税は変更しない。
- 相続・贈与税は Work に系列がない。置換対象の既存額は NTA 令和5年分 3.0053兆円（課税価格 21.6335兆円）。資産移転であり GDP・所得を創出しない。
## API（Code/n3_tax.py、純関数）
`personal_base(items)`（共通：項目分類と課税標準形成、None保持）／`reject_taxable(name)`／`line_tax(line, base, coverage)`／`phase`／`n3_income_tax`／`replacement(existing, n3, mode)`／`inheritance_tax(base, gift_tax_credit)`／`asset_transfer(estate, tax)`／`settle(old_arrears, new_accrual, cash_room)`／`journal`／`Ledger.trial() -> accrue/discard/commit(year)`。
共通個人税形成（分類・課税標準・収納・台帳）は政策率を持たない。N3固有は `RATES` と `n3_income_tax`/`inheritance_tax` のみ。
## 状態
年次: 系統別未払アーレアーズ（旧債）、Ledgerのコミット済みキー（年・系統・源泉）。年1回コミット。
## 年内順序
1. 主体台帳から項目を取得（賃金・混合所得・利子・配当・実現益(None可)・帰属/非現金/評価益/元本/資産移転を分類）。2. 課税標準形成。3. phase×系統税。4. 既存税の置換額を差引き（REPLACE）。5. 家計現金余力に対し収納：旧債先、新規は余力内、不足は未払。6. 政府対向記帳（家計預金CR／政府預金DR）。7. 相続贈与は資産移転として別掲。8. trial→commit（年1回）。
## 保存則
家計可処分所得差＝−所得税純変化（診断CSV C05）。相続贈与は家計資産→政府の移転であり GDP効果=0、所得創出=0。同一源泉の二重計上・同年二重コミット・元本/評価益/帰属/非現金/法人留保の課税は拒否。税収下限0、還付なし、損失は系統別0床で相殺なし。
## S1〜S5回帰
OFF（phase=0、または COMMON シナリオ）は純変化0で Work の既存S1〜S5値を変えない（診断 C01）。
## ネイティブ比較に必要な最小条件
(1) 個人所得の項目別台帳（賃金・混合所得・利子・配当・実現益・賃貸料）の年次値、(2) 既存所得税・住民税の分離、(3) 免税点・所得分布・損益通算の方針、(4) 相続贈与の課税価格・贈与統計、(5) 現金余力の定義（家計預金と課税の同期）、(6) 配当の法人段階との調整方針。いずれも本文で未定義の部分は政策として補わない。
