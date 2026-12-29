> 2026-12-29追記：本記録はM24ar候補段階の履歴。正式計算基盤・公開候補の現時点の説明は [V1_Integration_Notes.md](V1_Integration_Notes.md) を参照。以下の旧候補値・検査状態をVersion 1.0確定結果として使用しない。

# SPE RP-024｜M24ar限定文書反映準備・引継ぎノート

Status: LIMITED DOCUMENT PREPARATION / RP-024 PENDING / CANDIDATE ONLY / NO PUBLICATION OR FORMAL ACCEPTANCE

基準日：2026-12-27 JST

- 依頼書固定Commit：`897b01ee76326d7b230df6133069b74cdba169bf`（[Request.md](https://github.com/spe-flatvat/SPE/blob/897b01ee76326d7b230df6133069b74cdba169bf/handoff/chatgpt-m24ar-rp024-handoff-20261227/Request.md)）
- M24ar固定納品：`f3bdfe37b500424b39c769cb84410a768531dd45`（[納品ディレクトリ](https://github.com/spe-flatvat/SPE/tree/f3bdfe37b500424b39c769cb84410a768531dd45/handoff/claude-m24ar-final-comparison-20261227)）
- 既存RP-024候補：`5f84b4940c22355ee8e002980f86a6910a8bd980`（概要図解・トップ構成を維持）
- 直前のhandoff候補確認版：`d6befc21e98841d38fdecadcade51192960dbab9`（15文書30原本を固定取得。読み物・個別提言の既存改訂及び共通リスクの図表を維持）
- バナーの原本参照版：`2d168a8bc17e6879d3fa1614e0159568514729c6`（先行回収済みmain固定版）
- 引継ぎのための限定更新であり、検算結果・M24as結果・Pyodideの最終版は未反映。既存正式採用文書・政策本文の採否は変更しない。

## 1. 実成果・反映先

| 文書（MD/HTML各1） | 限定変更 |
|---|---|
| 施策比較 | 候補値の8表、定義、本線24ケース、未完走・検査FAIL、感度、実装差・未接続の明示。旧方針を保持し候補数値収載。 |
| SQ | 基準年、非労働成長率、29.584兆円の旧条件と固定発行枠なしの現候補の区別、M本線、S0定義、台帳制約。 |
| F | 広基化・損税・保険料・医療近似、50:50繰延の注記。政策本文の税率・制度設計維持。 |
| N3 | 法人税三方式・医療高額利用限度額・非課税、投資停止・未接続の注記。政策本文維持。 |
| 共通リスク | 平時NONEと旧BACKGROUNDの区別、復旧と経済回復、危機停止・再開の留保。 |
| README / index.html | Owner確認済みの配置、READ/COMPARE/SIMULATEを維持。候補状態・対象を更新し、公開先は準備中のまま。 |

N・C3（C3追加裁定反映済み原本）、5施策の概要図解、論考5件・個別提言2件は直前handoffの更新済み候補を実バイトのまま再利用。N/C3へM24arの数値を外挿しない。バナーは既存 `public/assets/SUZUME_Banner_Spring_C3.webp` の原本を仮配置。15文書×MD/HTML＝30原本＋バナー。本ノートは公開本文外の引継ぎ用である。

## 2. 数値出典と定義の対応

| 表・論点 | M24ar固定版から使用する原本・キー | 期間・単位・処理 |
|---|---|---|
| 4.1経済活動・家計・税・財政 | Data/RP024_Values.csv の condition=P、growth、scenario、policy、metric、sum_2027_2055、value_2055 | 本線24×28指標。flow累計は2027〜2055、2055年単年値は年次、stockは2055年末残高のみ。実質GDP・消費数量は固定価格兆円、その他は定義に従う。 |
| 年次と基準年 | Data/Public_Candidate_Annual.csv、Data/Base_Year_2026.csv | 本線720行（うち2026年24行・名目GDPのみ、2027〜2055年696行）。基準年台帳24行で名目GDP600、実質GDP580。未掲載指標の補間なし。 |
| 指標の意味 | Data/RP024_Definitions.csv | 発生所得・現金所得・未収（債権／清算残差）・回収・未収債権残高、給付予定、税収・保険料、債務・未払、企業元本延滞を区別。 |
| N3法人税感度 | Data/Corporate_Tax_Decomposition.csv | 平時2成長×3方式、本線との差、率・課税ベース要因を区別。本文の20%の定義は留保。 |
| F配分 | Data/F_Allocation_Summary.csv、Ledger/F_Allocation.csv、Report.md §6 | 予定、繰延、実払、追加償還を別集計。通常起債抑制は追加償還と同一視しない。通常起債抑制額の直接定量値は掲載せず、別照合が必要。 |
| 社会保険 | Data/SS_Readings.csv、Report.md §7 | M=P、S0固定、S1/S2改革オプション、S3/S5候補、S4補助。PS4 N3 STOP。表は−0.5%平時の2055年基金未払。旧M24apの数値混入なし。 |
| 損税 | Data/Noncreditable_Tax_Summary.csv | 控除不能仕入税額相当の事後推計・補塡額は未確定。モデル内の控除効果と区別。 |
| 接続・制約 | Data/Policy_Correspondence.csv、Data/Public_Conditions_Limits.csv、Config/Public_Candidate_Profile.json、Report.md | 施策本文と比較設定を明確に区別。F20、N50、N50CAP、T40等はモデル切替。共通の SPE_SS_INSTITUTION=S1 はS1改革感度のケース名と混同しない。 |
| 危機比較・検査 | Data/Crisis_Recovery.csv、Results/Iteration_Counts.csv、Results/Checks.csv、Report.md | 平時差、回復時期、C13/C13Y、C18、STOPを区別。 |

表示は小数第1位丸め、原本CSVの精度は固定版に保持。0.0は丸め表示を含む。固定候補CSV全77完走候補（回帰3本は除外）と全実行81本（80完走＋STOP1本）を混同しない。

## 3. 先行裁定との対応

| 固定裁定 | 反映 |
|---|---|
| M24al `1fc3657c65f02a860edc0bb2676630945800b13a` | 主要機構の接続、未接続説明、非労働成長率0%/−0.5%併記、F繰延、危機停止・再開の原則と数値閾値留保。 |
| M24am `610e945bbde7ea9659b039b5b40181abeabae177` ／ `5378ca542520fcc7104c2bd68cfd11d6c47382d3` | 発行枠なし＋市場制約、6.57%/10.39%感度保持、F通常起債抑制と追加償還の区別、S0〜S5。S0の最新定義はM24apを優先。 |
| M24ao `890970790f2a51695b064677da8fba402c26c02c` ／ `ff75120ae452eaa412c83244b1a4920bb82dbd8d` | V1限定補完・V2感度、F介護広基化、土地・中古建物、免税点、N3相続贈与40%・法人16%留保、非課税、法人税20%比較保持、債務超過とSTOPの区別。 |
| M24ap `3ae7017f8139fb7ae0aa3c0899f7f9c08545d876` | M、S0固定、S1/S2改革候補、S3/S5候補、S4補助、50:50繰延、家計所得定義。 |
| M24aq `cd26b8e74c86a367a5201983998e3180b59f03e4` | 元本返済・記帳順序、反復限定改善・FAIL維持、窓口50%と55%限度額算出基準の区別、S0〜S5最終条件再計算。 |

M24alの改訂候補資料（`e0fa45d810f13e246221bb3110fbb785eb738a80`、RP024_Policy_Revision_Handoff.md）も回収。F法定起算月・暦年／年度、医療高額療養費や法人税換算の厳密定義、危機の重要性閾値、官民復旧負担割合などは追加の確定なし。F固有労働経路、N3年金移行の就業反応、被災労働係数等は未接続・未確認の留保を維持。

## 4. 残存箇所・Owner裁定待ち

| 項目 | 未確定内容・次の処理 |
|---|---|
| M24as | −0.5% N3の投資停止・GDP急落の原因と解釈・公開扱い、約0.9GB生出力原本の保全・確認。原因仮説で本文を確定しない。 |
| 独立検算 | 報告・指標定義・計算整合の検算結果を受領し、必要箇所のみ修正。現候補は自己検査のみ。 |
| C13/C13Y・STOP・C18 | 従来9FAIL（本線2）、年実反復3超過、本線24以内。指標改定はOwner未裁定。S4 N3 STOP・F予算段階確保C18 FAILは欠損補間／FAIL抹消なし。 |
| N3医療 | 55%高額利用限度額算出基準の式、対象・入力、最低保障、窓口50%近似／20.4%感度の扱い。収束後制度設計。 |
| N3法人税 | 課税所得分母、換算・国地方配分・税収差の確認、20%の正式定義をOwner裁定。 |
| F | 50:50の対象増収・繰延と再開条件、通常起債抑制額の定義・定量照合、超過分基金との重複防止、土地等未接続、政策窓口3割／F20の差。 |
| 社会保険 | S1/S2正式採用留保、S3/S5の一時不足と構造的不足、S4資産形態・貸付返済等、法定改定方式との差。 |
| その他 | 医療・介護損税補塡額、改革オプション採否、基準年配分入力の妥当性、金融候補・未接続政策機構、危機時停止再開の具体閾値。 |

## 5. 公開先の差替え箇所（未接続）

- README.mdの「初夢版の利用案内」COMPARE・SIMULATE、及び public/index.html の entry-card（準備中）を同時に差し替える。READは既存アンカーと施策リンクを維持。
- COMPARE：固定M24ar/UI/Comparison_M24ar.html は閲覧候補原本。原因調査・独立検算・最終裁定を反映した固定閲覧型UIの原本と配置先を確定するまで公開リンク化しない。
- SIMULATE中級：Plus Workの最終実計算版、標準設定と公開比較本線P、入力説明、動作確認・通信量等を照合してリンク。上級は原本利用型案内・実行環境と固定参照版が確定後に接続。
- 施策比較の4.1/4.2節、各文書の未検算・未採用表示を最終確定後に差替え。Version 1.0表記、公開日、4AI査読用の同一固定候補の形成は後続。
- 今回バナーは既存素材の仮配置。公開先と最終素材承認は別途。

## 6. 今回の確認と限界

- 固定M24ar集計原本を転記確認。主要CSV本線24×28指標672件の2055年値と年次CSVが一致。flow累計を年次から合計した転記差は最大3.77e-7兆円（原CSV浮動小数点差）。これは独立検算、原計算再実行、現実妥当性検証ではない。
- 新規数値表8/8のMarkdown/HTMLセル一致、全5施策概要図解部分の既存バイト一致。15文書対とバナーのローカル相対リンク先の存在確認。既存配置は維持。
- 今回の実行環境ではWebKitとChromiumの実行ファイルが未配置で、新たなブラウザ表示試験は未実施。先行版のWebKit 21/21はその固定版の検証として維持し、新候補へ流用してPASSとはしない。
- RP-024 PENDING。RP-023／旧M19–25 HOLD。main、正式Acceptance、Finding Close、DecisionLog更新、Freeze、Canonical化、HOLD解除、公開承認なし。

## 7. 取得したM24ar原本の実バイト照合

取得経路：GitHub connector固定Commit `f3bdfe37b500424b39c769cb84410a768531dd45`、base64復号、Git Blob SHA一致。CSVは原本参照であり公開候補へ複製しない。

| ファイル | サイズ（bytes） | SHA-256 |
|---|---:|---|
| Config/Public_Candidate_Profile.json | 4170 | `98643e3c23ba3cb2ccf3ade3f139b93251c3ace663a1b4ecef31e6300a3c08ed` |
| Data/Base_Year_2026.csv | 129695 | `8555c6ee1fa4518922d293677a38a22473041b4af22a98b7001fab4b04535319` |
| Data/Corporate_Tax_Decomposition.csv | 1550 | `8d4f7c53585a480be29b79620b3e30d03fcf55c367c96f947090ebd36901fbbb` |
| Data/Crisis_Recovery.csv | 3288 | `11f0fec95211b1c202cd5dd8ded9d7914363b205e9abe526d0c2b8d0a49f1bac` |
| Data/F_Allocation_Summary.csv | 834 | `8896692b455aa86274471891099b3bf4aaecbcfe1eb11b33fa43364e332ced63` |
| Data/Noncreditable_Tax_Summary.csv | 16960 | `f86a700e0d83e3a5c84efe9d6b5cfe0f867eaa6295eb0f2f220d90e578b7a525` |
| Data/Policy_Correspondence.csv | 3593 | `4d98bc0f101624b2719c72238030377b6f501b35b083142e846ef73cf5337c81` |
| Data/Public_Candidate_Annual.csv | 736183 | `6c820edd5dbd161fbc13796f32f88ab618eea9940d93bcb9a4a621d2269f5b15` |
| Data/Public_Conditions_Limits.csv | 2028 | `c0f81f287dc90fd75e8b475a3627c7e3c87d4218e26b1f5ec7c9946ad84560b3` |
| Data/RP024_Definitions.csv | 2663 | `33681864857442bb93d938d6f6d8f5f9c3d305868dabb8b3007f3e9005c20f21` |
| Data/RP024_Values.csv | 449609 | `be61c78a6ec6caab4a50fea3cbd1ce8a80b66199cf6b459a857cee6b008a9cc8` |
| Data/SS_Readings.csv | 8256 | `bf4d27e7339524a92c120c710b0a12b0844af8d5a1bdf6b8812cda65bd125656` |
| Data/Sensitivity.csv | 5447 | `a05454948c0931b7c6a564b716312d38b2221eda4d0e298f6802359686583080` |
| Handoff_RP024.md | 1294 | `a560c6045b164bb6a1c5749cba0afdb0dac17d8d4e70f6729dbbe20dcbb4db6d` |
| Ledger/F_Allocation.csv | 94300 | `015103e2b33f4084d155dcce4ad687d94607b145c29adea4a945a09b75b27f83` |
| Report.md | 12671 | `19dbc1a39ff3fb4c506a3af8a2db3aeeb7a50fadc8fae41c680eacd55722d706` |
| Reproduce.md | 2039 | `fdde9895b38102b61668557e4eed63d01849c22ab33d5c0da0584313784dc5ab` |
| Results/Checks.csv | 4647 | `d49f52ef13f3159c70b07d8926ac4ef486a7ef467568db4bef7f65b3087b46e2` |
| Results/Iteration_Counts.csv | 1118 | `1beed7d0518b6f8dce121d84f8f6d7ee2328900670909cc30b8ea9d8d8b9a6e0` |
| UI/Comparison_M24ar.html | 551168 | `18c015c0f2c5f43e872212a54dc84e9bfd11eed2e0ce4381ec324bcd0edcd9ec` |
