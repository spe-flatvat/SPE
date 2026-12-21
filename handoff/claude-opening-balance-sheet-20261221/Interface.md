# Work接続仕様（opening_bs.py）

## 状態と接続点
- 状態: `{(sector, instrument): (asset, liability[, free_use])}`。sector=HH/NFC/FIN/GOV/SS/ROW/NPISH/UNID/GG/BOJ、instrument=DEP/LOAN/BOND/FUND/OTHER/RESV。値None=未同定（伝播、0にしない）。
- 入力元（実在列）: Work系譜の `Balance_Sheets.csv`（year, sector, instrument, open_asset, open_liability, close_asset, close_liability）の2026行。2027期首=2026年のclose列。GOVプール2.6319／社保5.5351は最新Workの `Model_Opening_Boundary.csv`・`Cash_and_Counterparty.csv` と一致。
- 関数: `counterpart_gap(bs, instr)`／`sector_net(bs)`／`reclassify(bs, instr, from, to, amount)`／`replace_pair(bs, items, instr, evidence, target_period, model_boundary)`／`add_unrecorded(bs, holder, instr, amount, issuer, evidence)`／`OpeningBS(opening, enabled=False).trial()` → `.replace_pair`/`.reclassify` → `.commit()`/`.discard()`。evidence = {key, period, boundary, source[, bridge]}。

## 年内順序（期首のみ・一回）
1) 既存期首（Balance_Sheets 2026 close）を読み込み → 2) `counterpart_gap` で既存対向を確認 → 3) 必要な場合のみ trial で置換/再分類 → 4) `commit()`（初期化1回、2回目は拒否）→ 5) 以後の年次清算・利子・信用供給・政府資金（`gov_funds.GovFunds`）は既存API。預金増減の複式は `gov_funds.deposit_posting` を再利用し、期首で既に載せた分は二重記帳しない。

## 保存則・拒否条件
商品別: 資産合計−負債合計＝置換前後で不変または両側同額（replace_pair後に差0を要求）。再分類: 総額保存。追加: 両側必須、自由利用フラグFalse、新規準備供給ゼロ。拒否: 片側のみの置換、相手方不明、証拠なし、時点不一致（観測橋渡しなし）、境界不一致、証拠キー重複、2回目の初期化、保有残高超過。

## OFF回帰
`enabled=False`（既定）では `commit()` が既存期首値をそのまま返し、証拠キーも消費しない（T11）。既存Work出力は変更しない。

## 限定ネイティブ比較の条件（未承認・未実施）
UNID預金（105.760）の由来と一般政府預金（観測105.2327）の関係の承認、2026-03末の中央・地方・社保分割の観測、発行金融機関の識別。成立前はD0（OFF）のみ。CF4保留、投資価格・税率・政策条件・資金利用規則は不変。
