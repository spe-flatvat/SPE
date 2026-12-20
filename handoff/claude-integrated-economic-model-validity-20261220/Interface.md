# Interface（次回Workの最小接続仕様・計画）

## 1. SQ／F／N3の接続点（固定出力から読み取れる範囲）
- 税・移転 → GOV/SS/HH の現金収支（部門別 cash_in/out）→ HH_disposable（screening_base_hh）→ HH_consumption → real_hh。
- 能力入力（baseline capacity）→ real_gdp（= capacity）。資本形成（real_firm）→ capital_close は別系列で、能力へは到達しない（S1）。
- 財政：gg_pb、gg_debt、AP_GOV（未払）、government_unraised（未消化）、government_issue。
- 銀行：reserves_close（代理）、existing_boj_paired_reserve_book（394.859固定）、signed_liquidity_at_screen、dividends_payable_close。

## 2. 共通比較条件（案）
1. 同一アンカー・同一能力入力・同一銀行順序（C1）・同一条件（E1 L3 H3 D2 M1）。C2は感度行のみ。
2. 比較指標は現金決済フロー、財政の三分解（債券調達／未消化／繰延）、未払の別掲、発生主義と現金の別掲。
3. GDPは入力決定系列と明記。GDP・税収・利益・未払・信用の増減を採用基準にしない。
4. 準備代理−BOJ対向残高、FIN その他負債（未識別）、M2は常時併記。正の中銀貸出利用は仮定しない。

## 3. 次回Workの最小計算計画（全36系列展開は対象外）
1. S4：2026→2027のブリッジ（アンカー定義・名目/実質）を確定し、再現表を出力。
2. S2：部門別 Δ預金 = 純現金 + 金融脚 + 未払決済 の恒等式を出力列に追加（許容 1e-6、緩めない）。
3. S3：財政成果を債券調達／未消化／繰延に分離する列を追加。
4. 上記を SQ／F／N3 × C1M1 の3本で実行し、共通条件下の比較表（順位付けなし）を出力。
5. C2は1本の感度のみ。再校正・閾値緩和単独の「改善」は行わない。
