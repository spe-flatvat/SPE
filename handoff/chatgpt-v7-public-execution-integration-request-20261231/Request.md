# SPE｜Engine v7.0正式版・公開実行環境への接続
Status: OWNER-AUTHORIZED / FINAL PUBLIC EXECUTION INTEGRATION
Repository: spe-flatvat/SPE
Branch: work/chatgpt-handoff
発行日: 2026-12-31 JST

## 固定参照
- 正式main: d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74 / engine/m24_v7_candidate/
- Ownerレシート: 2ddf1e6ad587e7333b620993155012ef0c1bc5e6 / handoff/chatgpt-v7-main-install-owner-receipt-20261231/Owner_Ruling_Receipt.md
- 最終公開接続資料: fe09cb5fd21de88af6df832cdb941cc21f6db590 / handoff/chatgpt-v7-main-install-finalization-20261231/
- Pyodide先行整備: 216da2810119e0e4d527a96694ffb692adb46ac9 / handoff/chatgpt-pyodide-final-readiness-20261231/Reproduce.md
- 軽量配信基盤: b239de79a62f175cbaae57faf094a74dacd49ebd
- 上級先行成果: 58f419ff98176c79732022c2e3c8e756a934b933（固定原本を確認して再利用）
## 実行
Ownerの既存承認に基づき追加開始承認不要。今夜の公開を優先する。正式mainのRuntime/bank_cb、inputs、config、基底engine/m24_v1の固定依存を同一SHAで取得し、run.shとReproduce.mdに従う。最終接続資料Publication.md、data/Annual.csv及び対応台帳を確認し、ケース・入力・依存・期待値・release.jsonを更新する。既存Build_Release.py、Browser.py、worker.js、experiment.js等は必要な接続境界のみ変更し、エンジン本体は変更しない。旧版混在・欠落・破損は停止。固定依存の遅延取得・SHA照合・キャッシュ・取消・資源解放・モバイル表示・説明・公開採用値復元を維持する。既存可変入力は正式版に接続可能なもののみ有効化し、未対応を明示する。
公開名称Version 1.0（初夢版）、Engine v7.0。第1グラフreal_gdp（実質GDP）、第2グラフhousehold_income_real（実質家計可処分所得）。所得は発生主義年度フローをprice_levelで除したモデル固定価格兆円。名目系列と混同しない。非労働成長率初期値0%、−0.5%へ切替可能（比率0、−0.005）。公開基準6ケースは複合リスク、対日支払50%、R100、SQ/F/N3、ケースID G0_CP_FINAL50_政策、GM_CP_FINAL50_政策。年次キーgrowth,policy,year、2026–2055、欠測はCSV空欄/JSON null。N3国債純発行ゼロは政策目標であり必達制約ではない。−0.5%の2053–2055年度は未達。正式資料と照合して説明する。
上級Python・Colab・QuickStart Notebookは既存原案を再利用し、固定main SHAを取得、新規実行ディレクトリで正式Reproduce.mdに従う構成へ更新する。基底・コード・入力SHAと期待値、版表示を整合させる。RP-024担当が組み込める相対パス・配置先を示す。
## 検証・納品
公開前に可能な起動、固定資材取得・照合、版整合、ケース設定、期待値、公開導線、ブラウザ実計算の接続確認を実施する。代表6ケースの再計算は不要。Android通期・Colab実機全工程は公開後補完可。UI起動と実計算成功、既存ネイティブ同等性未達と新版検証を区別し、未実施を明示する。時間制約時は実成果を先行納品し、未検証範囲を明示する。
成果格納先 handoff/chatgpt-v7-public-execution-integration-20261231/ 。中級・上級の実際の接続済み成果、必要差分、固定依存・入力台帳、配置・構築・起動手順、検証結果を格納する。既存固定資産は参照再利用し、RP-024担当が公開資材へ組み込める構造にする。固定Commitから再取得しSHA-256・サイズ照合する。固定納品Commit、入口HTML、Notebook、配置先、依存、接続手順、未検証範囲を報告。報告だけで実装完了としない。
大容量bundle・ZIP・Owner手動運搬、追加クレジット購入、main書込み、正式公開、既存M-24/RP-024管理文書追記、新規研究、エンジン変更は禁止。RP-024 PENDING、RP-023／旧M19–25 HOLD維持。
