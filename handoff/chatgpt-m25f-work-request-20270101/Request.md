# SPE M-25f｜M-25e固定候補の独立実行・検証（ChatGPT Work担当）
Status: OWNER AUTHORIZATION BY TRANSMISSION / INDEPENDENT EXECUTION AND VERIFICATION
## 固定入力
- M-25e: ddc41a6dc861d81174cc5e618e814e7e4414f5c6
  handoff/claude-m25e-integrated-circulation-20270101/
- 正式Engine v7.0: d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74
  engine/m24_v7_candidate/
- Claude並列依頼: e8a1fdb40407ff538ff9e7fbdd942aac71df3cfe
  handoff/chatgpt-m25f-claude-request-20270101/Request.md
## 実務
1. M-25eのReport、Integration_Matrix、Issue_Register、Calibration、Reproduce、固定設定・コード・原本索引を取得し、実行依存物と比較対象原本を自ら実バイトSHA-256・サイズ照合する。Claudeの6713ファイル保全報告を自己検証とみなさない。未取得範囲を明記し、容量制約時は必要原本を分割取得する。
2. 正式v7.0の固定実行環境を再構築する（Python 3.12.16、NumPy 2.3.5、pandas 2.2.5、SciPy 1.17.0を既存固定依存仕様で確認）。取得不能なら具体的制約と代替環境を記録し、可能な実行を継続。正式環境再現PASSと代替環境再現を区別する。
3. M-25e CANDのSQ/F/N3×非労働成長0%/−0.5%×平穏/複合リスク12ケースを2027〜2055年度独立実行する。正式v7.0規則の同条件対照12ケースも実行し、既存の同一固定版・同一環境・同一設定の自己検証済み結果があれば再利用する。OFFの6複合ケースを正式原本およびM-25e直前研究原本と比較し、i032の4ケース微差（報告最大0.00012兆円）を環境差・設定差・コード差に切り分ける。原本同一性と数値再現性を区別し、差異の最大値・発生箇所・判定根拠を示す。許容差を事後的に緩めない。
4. i028の修正前停止と修正後完走を同条件で独立再現し、銀行配当現金上限・相手勘定・残差・反復回数・実行時間を確認する。許容差・反復上限の不変性を確認。修正前の期待停止は修正後の失敗と区別する。
5. Claudeの自己検査2097項目を参考にしつつ、独立検算コードで資産別資本ロールフォワード、連結総額、減耗・復旧重複、帰属家賃と市場消費、GDP・所得・貯蓄・政府債務、融資申請/承認/実行、返済・延滞、銀行資本/流動性、相手勘定、ストックフロー、非負制約を確認。年次値・累計値を生CSVから独立再集計し、M-25e報告との一致・差異を示す。i033〜i035は観測値と因果仮説を区別し、Claudeの較正補完を重複実装しない。
6. 正式v7.0の政策条件、F guarded LEDGER、N3純発行ゼロ目標（強制ゼロではない）、FX BASE OFFを保持していることを確認。企業信用・拡張投資ゼロ等の残課題を再現性PASSで解消扱いしない。Pyodideは実行可能なら代表ケースの互換性を確認し、未実施なら明記。公開更新はRP-025の範囲であり今回行わない。
## 並列境界
Claudeはi033〜i035の原因分解・較正補完を別固定成果として実施中。WorkはM-25e固定版を変更せず、Claudeの終了を待たず独立実行する。今回の検証PASSはM-25e固定版に限定し、後続変更版に自動継承しない。変更版受領後は差分・影響範囲に応じて追加検証するが、本依頼で未発行の追加作業を自動開始しない。実行用の補助コードは分離し、モデル修正が必要なら対象をSTOPして根拠を報告、他の実行を継続する。
## 成果引渡し
work/chatgpt-handoff の handoff/chatgpt-m25f-independent-verification-20270101/ に Report.md、Environment.md、Reproduce.md、Verification.md、Comparison.md、独立検算コード、固定設定、年次・累計比較、生CSV原本、サイズ・SHA-256索引を個別格納。既存原本は固定参照で再利用可。ZIP禁止。容量監視・分割格納、最終固定Commitから再取得し実バイトSHA-256・サイズ・欠落余分を照合する。巨大CSV転送が阻害される場合は軽量成果を先行保全し、生原本の所在・索引・未引渡し範囲を明示、CUSTODY PASSを未格納原本に拡張しない。実行・検証・引渡し・保全を区別する。
正式Engine、main、公開版、政策裁定、Acceptance、Finding Close、Freezeを変更しない。旧M19–25/M-19/R4 HOLD、RP-023 CLOSED、RP-024 COMPLETEDを維持。追加開始承認不要。Ownerへの問い合わせは不可欠な権限・政策判断に限定する。
