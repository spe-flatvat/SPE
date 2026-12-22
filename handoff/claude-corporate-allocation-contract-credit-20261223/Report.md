# SPE 共通企業資金配分・契約履行・信用審査の構造改善及び限定実装 — Claude 報告

Status: LIMITED ANALYSIS AND IMPLEMENTATION（正式採用ではない）。依頼書固定Commit `e37e5002c25f6e357f9acd3dabf64e28d70fba7a`、最新Work固定 `75a59408ed58b0b492ee4b2b83de52afb68eec96`、前段Claude固定 `8a1cc21850d76c5e114eb4a0c9ead1ff16f25712`。単位は兆円。**native は本納品で起動していない**（固定Work出力からの静的診断と、純関数による構造実装）。

## 1. 結論（要点）
1. **契約元本の約定は再構成できた**：各コホートは年20%線形（年齢0は0、5年で完済）。14開局面の期首コホートから再構成した返済期日額は、Workの `due` と全件一致（最大差 1.42e-14）。N3_1 2041 は独立コードでも 59.85094984482404。
2. **返済の充当順は「古いコホート優先」**：N3_REPEAT/N3_KIND/SQ_OFF/SQ_DIAG の2041→2042で、コホート別支払増分（計 45.769 / 3.567 / 0 / 5.117）を古い順に充当した再現が全28コホート行で一致（最大差 3.6e-15）。
3. **同一資金に対する元本返済と投資の競合は、nativeでは一意に定まらない「一次元の族」**：2041年N3三枝（principal 43.461/42.828/45.769）は同一プール（約137.98）の元本/投資配分違いで、銀行承認は3枝で同一（最大差 8.3e-11）＝銀行審査は企業配分から独立。契約優先（CONTRACT_SENIOR）なら配分は一意（元本59.851・投資78.136）。2か年累計は観測と同一（元本107.3056・投資92.2173）で、**時点のずれにとどまる**。
4. **観測の充当は単一規則では再現されない**：ROWなし2041（N3）は中間（滞留14.1を抱えて投資）、in-kind 2041（N3_KIND）は元本3.567/期日69.154でほぼ投資優先（滞留拡大）、2042・2044の一部は資金不足で契約優先と一致（差0）。したがって契約優先は「再現」ではなく契約上の基準（候補A）として扱う。
5. **ヤコビアン冗長性**：rank27/28の点は、元本返済式と銀行対外枠（external_bank_room）の左零ベクトルで結ばれ（2042 SQ：credit_repay_nfc 0.894, external_bank_room 0.447）、零方向は家計消費（0.69, 2041 N3）にも載る＝企業現金・銀行枠・家計消費の同年内循環（利得1）。**整合な冗長性**は残差射影 ≤1e-9（整合24行。ほか完全rank 6行）で整合しており、解の存在と矛盾しないが、**SQ 2042の停滞点だけ左零残差 1.0117e-4（TOLの約1万倍）で不整合**（SQ_DIAG/EXPECT/FACE/SAME_OPEN の10行すべて >1e-4）。解の非存在は主張しない。
6. **差分幅依存**：rank27点の最小特異値×h は一定（1.2〜2.1e-13）で指数 0.98〜1.03＝有限差分ノイズ（≈ε/h）で真のゼロ特異値と整合。2042 N3_REPEAT は 0.2277 で幅に依らず非特異。SQ_DIAG 2041 は h=1e-3でrank27、1e-5でrank28（閾値依存の見かけ）。片側傾き差 1.16〜1.24 は credit_repay_nfc／household_consumption と domestic_delivery_wedge の非平滑境界に局在。

## 2. 契約・資金・審査の決定順序と競合（Dependency_Map）
期首契約（元本・満期・滞留）→運転資金・維持/拡張→期待営業現金（期首情報のみ）→信用申請→銀行審査（流動性・ポートフォリオ制約：2041 N3は承認 52.117 で拘束 `portfolio`）→実行→**確定現金での契約履行**→期末滞留・残高。競合：①同一資金への元本返済と投資（native：同時決定、独立式が不足）、②外部銀行枠と元本返済式の冗長、③家計消費ループ。二重使用：期待現金は決済に使わない（試験 s8）。履行：未払元本は債権・債務として残し（journal_principal）、帳消し・架空資金なし。利息・延滞利息、銀行引当ルールの式、native外部枠式、stepperクリップ内部は **未同定（None）**。

## 3. 実装（alloc.py、既定OFF、純関数）
`contract_due` / `pay_oldest_first` / `allocate(rule)`（CONTRACT_SENIOR・PRO_RATA_ALL・INVEST_FIRST）/ `journal_principal` / `roll_two_years` / `compatibility`・`classify_redundancy` / `opening_plan` / `execute_credit` / `staged_year`（期首計画→外部承認→確定現金決済）。投資下限・返済猶予・追加信用は置かない。nativeは改変せず、OFFは既存結果と同一（入力は固定Commit原本と一致）。

## 4. 候補評価（Candidate_Evaluation：いずれも未採用）
A 契約優先の段階決済（契約基準・限定、反証：native 2041受理点との差が影子区間外／2か年累計が変わる）／B・C 診断のみ／D 外部銀行枠を企業決済後の導出量にする（式が未同定のため限定STOP）。

## 5. 数値比較（概要、因果主張なし）
2041 影子（資金プール固定）：契約優先は元本 59.851（観測−契約優先 = +14.08〜+17.02 の元本増）、N3_KIND は期日69.154に対し観測3.567。固定経路7ケース×30年：due = principal + unpaid が全ケースで 3.6e-15 以内で成立。総期日/元本/期末未払(兆円)：WC_BOTH 414.5/237.5/177.0、WC_F 167.5/110.8/56.6、WC_N3 195.7/173.6/22.1、WC_ROW_BOTH 343.9/309.6/34.3、WC_ROW_F 167.4/167.4/0、WC_ROW_N3 224.8/218.1/6.7、WC_ROW_SQ 230.2/228.1/2.0。**SQ 2042 は未確定の試行値のみ**（Allocation_Rules_Frozen_Pool に phase=stalled として併記）。資金プール固定の診断であり内生GDP効果ではない。

## 6. 検証件数
生成・自己検証：hand-vector 792（既存714＋新規78）全PASS。Checks.csv：PASS18／INFO2／FAIL0（独立再計算：C05・C06・C07、再実行バイト同一：C04、固定入力58/58一致：C01）。静的診断：Redundancy_Evidence・Candidate_Evaluation。未達：native再実行・SQ2042原式比較・30年候補run・4政策比較（次Work条件はInterface.md）。初期失敗は `Logs/Checker_initial_notes.log` に開示（事前の試験値修正4件、checks期待件数の数え違い2件ほか）。

## 7. 限定STOPと残る制約
外部銀行枠のnative式・stepperクリップ内部・利息項・引当則が固定Workに無く、候補Dは実装不能（UNIDENTIFIED維持）。M21 COMPLETED、RP-023/M19–25 HOLD、RP-024 PENDING、B12-7保留、既存Finding・S4b/J2b・C3・C4/CF4・ON-1/2は未変更。許容1e-8は緩和していない。採用・Acceptance・Close・DecisionLog・Freeze・main反映は行っていない。
