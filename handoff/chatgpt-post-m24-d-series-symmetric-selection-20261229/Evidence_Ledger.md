# 根拠台帳

## B0への立証要求

複合・非労働成長−0.5%、金額は兆円。固定B0生CSVの `enterprise_profit` NFC行、`Corporate_Funding_Plan`、`F_Rebate_Annual` を読み、`B0_Fixed_Causal_Events.csv` の特定日と合わせた。

| 政策 | 2055年期首→期末NFC預金／当年配当実払 | 2055年運転資金床 | 2055年信用申請→承認／流動性・借り手能力 | 2055年輸出未収 |
|---|---|---:|---|---:|
| SQ | 44.17→37.56／40.60 | 152.59 | 149.46→42.73／42.73・397.04 | 749.27 |
| F | 29.12→22.45／39.73 | 147.02 | 141.49→24.15／24.15・350.91 | 821.79 |
| N3 | 2.55→2.54／12.51 | 126.17 | 135.52→0.00／1,236.58・0.00 | 1,138.00 |

預金減・宣言正は2027～2055年度の各政策で21／22／22年。2055年は実払も同額。利益・期首ストックによる配当は合理的な可能性があるが、継続する現金減と床未達の下での規模について実証根拠不足。配当停止もこの事実からは導けない。C1/C3で確認した前年預金変化の加算、未充足更新控除、清算側の符号非対称は候補固有の追加論点。C3複合N3の無配9年、運転資金床135.24～143.58、床だけ除いた同状態の上限17.97～135.19は機構感度。C3下限なし実行にも信用側の床は残る。元の床とC1の追加利用の双方に勤労・仕入支払月数等による較正が必要。

負成長4危機のSQ/F計8ケースで流動性による信用削減初年と政府未払10兆円超初年が一致。複合SQは2048、Fは2047。会計・因果の方向はC2/EOH介入と整合するが、介入は民間審査と国債引受を同時に変える。B3CBPの複合FはB3比で政府未払5.03→865.43、累計GDPはB0比+106.44。C3P複合SQはC3比で政府未払5.22→664.97、民間信用累計1,633.53→1,827.02。両対照とも間接効果は残る。B3の1%・13.16%・26.3%は結果を大きく変え、B0自身も26.3%感度で悪化する。決済準備の有限性を尊重しつつ、準備預金だけを審査余力に用いる妥当性も保留する。

複合N3は2047年借り手上限、2053年投資ゼロ。平時N3は2049年と2054年。ここで使った事象はB0固定原本の制約別集計。 `B0_C2_Events.csv` の一般信用削減・別出力の投資閾値の列とは区別する。企業現金収支・担保・借り手規律の方向に整合するが、上限の水準と非線形応答は未較正。危機の2031年の落ち込みと後年の内生制約も区別する。

複合Fの50:50予定は累計で還元・返済各28.929。実払は各0、2055年繰延は57.858。Dの重点Fでも繰延54.766～59.312、実払0。共通現金制約を帳簿が反映する一方、想定した還元・返済の実効性は確認できない。

## 対外・銀行構造の一次根拠

D固定コードの `Runtime/bank_cb/AgentYear.py` は受理済み家計需要を次期に保存。`NativeROWFunding.py` の `prepare`（123行以降、157行で前年需要参照）は既存入札と現金制約後の上限付き需要を比較し、差額をEO/ELの全体枠に加える。`finish`（211行以降）を既存独立検査の決済・資産債務対応に照合。E2は既存枠内の配分変更。B0で既存の対外取得枠は稼働するが、追加の家計内生需要経路には接続されない。ROWの全未払と輸出未収 `External_Finance_Annual.closing_export_claim` は別指標。財務省の2024年末対外貿易信用・前払14.202兆円は歴史的規模の参照値。前払・対象貿易の範囲と将来シナリオに差があり直接の許容上限には使えない。単年の投信取得超11.5066兆円を約600兆円で割ると約1.92%、前年約4.5兆円なら約0.75%。これは感度レンジの出所であり、家計の総取得の上限でも、円建てROW債の日本向け支払割合でもない。 [財務省対外資産負債残高](https://www.mof.go.jp/policy/international_policy/reference/iip/data/2024.htm) · [大和総研の集計・図表6](https://www.dir.co.jp/report/research/capital-mkt/securities/20250213_024915.pdf)

C2/EOHの期首国債算入方向は、適格・無担保の政府債を含める制度と整合する。LCRには30日ストレス純流出、適格性、運用可能性が必要。手許準備・売却・担保調達の時間順序、担保拘束・掛目、資本、金利リスクを区分する。C3Rの4年・1%ポイント・資本20%はその一部の感度。B0のモデル閾値を法定準備率やLCRと解釈できない。 [金融庁流動性告示](https://www.fsa.go.jp/policy/basel_ii/ginkou1-04.pdf) · [BIS LCR30](https://www.bis.org/committees/bcbs/basel-framework/standard/lcr/30/inforce/2019-12-15/published/2019-12-15) · [日銀WP 配当政策](https://www.boj.or.jp/research/wps_rev/wps_2005/data/wp05j06.pdf)

## 固定参照と追跡箇所

| 固定Commit | 確認対象 |
|---|---|
| [4794710](https://github.com/spe-flatvat/SPE/commit/479471009c4b9983a5c1bdad141dc728fc7592f7) | 依頼書、対称評価と保全条件 |
| [41c9527](https://github.com/spe-flatvat/SPE/commit/41c9527c85c7afd6355f8e0b524db9d84d7c0643)／[3cf64c3](https://github.com/spe-flatvat/SPE/commit/3cf64c318632a7579b18cc1d939341cd75e2b24f) | B0固定基準とM24裁定 |
| [9266075](https://github.com/spe-flatvat/SPE/commit/9266075115c45552bc2f370f5f7e429e30007606) | B0固定生CSV、`handoff/claude-m24at-final-credit-closure-20261227/Raw/GM_CP_P_{SQ,F,N3}` |
| [e82196b](https://github.com/spe-flatvat/SPE/commit/e82196b1b5090fc305cba56c11797c3f647e49c1) | B独立検算 Report、Dividend_Rebuild、Case_Ledger、B3/B3CBP/閾値感度 |
| [d67fc2e](https://github.com/spe-flatvat/SPE/commit/d67fc2ee35f78cb3551b3b415899b5f6b5f13043) | C独立検算 Report、Owner_Decision、Matched_Annual、Portfolio_Choice、Solver_Gates、Clearing_Property_Recipients |
| [6d2253a](https://github.com/spe-flatvat/SPE/commit/6d2253af10a713874624885e3d1b739a45c0f130) | D候補コード、Config、固定原本 |
| [8892545](https://github.com/spe-flatvat/SPE/commit/8892545cd0246f7dc75c1efac8f4881a4e8ad48c) | D独立検算 Report、D_Policy_Gaps、D_Annual_Audit、B0_Fixed_Causal_Events、D_F50_Cash、D_Label_Controls、D_Solver_Annual、D_Raw_Hashes |
| [29df15f](https://github.com/spe-flatvat/SPE/commit/29df15f6e9e364e4a87a8f9dc58ca5e7066092e2) | 先行の固定版受領照合 |
