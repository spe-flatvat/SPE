# SPE M-25f｜v7.5最終統合候補・正式環境実行／独立検算
Status: OWNER-AUTHORIZED upon Owner issuance / LIMITED VERIFICATION
Repository: spe-flatvat/SPE
## 固定入力
- 正式v7.0 main: d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74
- CAND: ddc41a6dc861d81174cc5e618e814e7e4414f5c6
- CAND独立検算: f84a94ef9c45144893dc8e9f65a509d9e53315b2
- CAL: 0e8087c24c95abad7710f27a2e2a03da3defcfc1
- CAL独立検算: be3c7c9cf9070a9fccf06a963e5021da6f9e5046
- HS: 246be8c8（handoff/claude-m25f-housing-scope-20270102/。後続固定版の参照から完全SHAを自己回収）
- SP: c77d209bc1ff56d109cbda071a2091bc7f72fa8d
- DF/DW: b37a1c501dbd2e2af0c27acedc6cfda52ad08c50、handoff/claude-m25f-housing-cash-cost-20270102/
## 実施
1. 最終固定版の報告、コード、設定、原本索引を取得し、CAL→HS→SP→DFの依存・適用順・重複適用なしを確認。DFを暫定最終候補とし、DWは研究保全。消費性向0.882を維持し再較正しない。DAMAGEとNORMALは組で維持。i028修正を維持。正式採用ではない。
2. 正式ランナー指定環境（既存Workの固定依存・pandas 2.2.3等を確認）でSQ/F/N3×非労働成長0/−0.5%×平穏/複合の12ケースを2055年度まで実行。既存CAND/CAL/v7.0対照PASSは再利用し、必要な差分・OFF回帰のみ補完。正式環境が取得不能なら明示し代替結果を区別。
3. 独立検算：年次資本・減耗・持ち家範囲・復旧の家計帰属、帰属家賃の非現金両建て、現金所得と市場消費性向の分離、FISIM・修繕等・税の支払先と相手勘定、二重計上なし、住宅費用支払後の現金制約、預金・債務・返済・銀行審査・供給制約、ストックフロー、GDP支出側と実納入を確認。Claude自己検査を独立PASSに代えない。
4. GDP支出側の既存不合格2件（N3、最大0.018兆円）を原本から追跡し、未納入金融部門投資発注との一致、発注/納入/決済/資本計上の区別を確認。出力定義だけの問題か実装欠陥か判定。元のFAILを消さず、追加検査を別記。重大な欠陥は対象限定STOP、修正案を提示し、無断の経済規則変更・許容差緩和・補間は禁止。その他ケースは継続。
5. 12ケースの年次・2055・2027–2055累計をv7.0/CAL/DFで比較（実質GDP、実質家計可処分所得、市場消費、帰属家賃、政府債務、企業/住宅投資、家計借入、返済、預金等）。政策順位の変化・較正留保を明示。企業信用・拡張投資ゼロ、持ち家価値比率代理値、消費性向未較正、i043–046等は未解決として維持。研究拡大やFinding Closeは不要。
6. Pyodide既存公開実計算経路への候補接続・互換性を実際に試験（可能なら公開対応複合6ケース、正式環境との年次比較、実行時間・エラー）。実ブラウザ/Android未実施は区別。公開版への反映はしない。技術制約があれば試行内容を記録し、他の成果を納品する。
## 納品
work/chatgpt-handoff の handoff/chatgpt-m25f-final-integrated-verification-20270102/ に Report.md、Comparison.md、Verification.md、Reproduce.md、Issue_Status.md、Pyodide.md、候補構成・必要なコード差分、年次比較・生CSV原本または同一性確認済み固定原本参照索引、サイズ/SHA-256索引を格納。新規原本は分割格納可、ZIP不可。既存原本の再格納不要。固定Commitから再取得し実バイトSHA-256・サイズ・欠落余分を確認。失敗時は未保全範囲を明示しPASSを偽らない。
## 境界
M-25fの実行・検算・引渡しまで。M-25g正式採否の判断材料を提示するが、Acceptance、main変更、公開反映、政策裁定、Finding Closeは行わない。RP-023 CLOSEDを維持、旧M19–25/R4 HOLDを維持、新M25は独立。RP-024完了済み公開版を維持。公開更新は別工程RP-025。追加開始承認不要（Owner発出後）。