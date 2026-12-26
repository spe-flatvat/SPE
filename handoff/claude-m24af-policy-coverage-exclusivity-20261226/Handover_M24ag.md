# M24ag（累積統合・30年実計算・比較UI更新）への引継ぎ

## 切替一覧（すべて既定OFF・未採用）
| 区分 | 切替 | 適用政策 | 依存・排他 |
|---|---|---|---|
| 診断本線候補 | SPE_SUPPLY_BASIS=VOLUME | 全政策 | SPE_IMPORT_TAX=SEPARATE が必要 |
| 修正候補A | SPE_COMMON_BASE_CSV＋ALLOW_CANDIDATE=ON＋MODE=HOLD | 全政策同一表 | SPE_F_BASE_CSVと併用不可。policy OFF不可 |
| 修正候補B | SPE_F_BROADEN_COMMON=EDU,RENT＋SPE_F_BROADEN_CREDIT=ON | Fのみ | Aが必要。SQ/N3はエラー |
| 修正候補C | 個人税列 BOTH（SPE_PERSONAL_TAX） | N3のみ | 法人税診断 COMMON が必要。SQ/Fはエラー。HALFは感度 |
| F固有 | SPE_F_PREMIUM_RELIEF=T40＋FUND=STATE、SPE_SS_COPAY=F20、SPE_F_MED_DIAGNOSTIC | Fのみ | 診断値 |
| N3固有 | SPE_N3_PENSION_AGE=75_2038、SPE_N3_PREMIUM_RELIEF=T40、SPE_SS_COPAY=N55 | N3のみ | 診断値 |

修正併用の実行条件は `Config/Jobs.txt` の AF_CQ（SQ）、AF_CF（F）、AF_CNI（N3）。

## 正式施策と診断条件の区別
- 正式本文で確定：税率経路、控除全廃、75歳原則、軽減の対象層、広基化の対象と完了年。
- 診断条件（Owner裁定）：窓口負担の実効F20%・N3 55%、N3軽減率はFと同率。
- 作業仮定：N3審査閾値、所得課税の置換・移行・対象割合、医療広基化の進捗と控除比、非課税分のシェア。

## 未接続・未識別・無効
- 未接続：N3法人20%、相続贈与、各政策の労働経路、F還元・50:50・トリガー、支援金、半官営制度、現物給付。
- 未識別：土地、医療自費、介護、混合所得・配当。
- 無効：M24y の13ケース（再利用しない）。
- 残存：過去のFAIL・限定STOP、M24ad取得率の分子未確認。

## UI更新時の注意
- 修正前の結果と修正後の結果を同じ系列名で混ぜない。N3の旧結果は「所得課税なし」と表示する。
- 政府債務は総額。N3修正では政府預金が大きく、純額と併記する。
- ROW未払と家計預金の推移も併記する。
