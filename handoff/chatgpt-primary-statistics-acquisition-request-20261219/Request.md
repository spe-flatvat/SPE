# SPE｜一次統計原表取得・共通データ資産整備
Status: OWNER AUTHORIZATION VIA ISSUANCE / LIMITED DATA ACQUISITION
担当：ChatGPT Work
Repository：spe-flatvat/SPE

## 目的・固定参照
Claude統計接続成果 343e23fde7ec71acf157e0cbc84d5cbb108c9b7e（handoff/claude-economic-baseline-statistical-integration-20261219/）、主体基盤 b52d4dbf61f8f27f252443294d713f1b7e6f7164、Work接続基盤 4e62cdbd254dd449bde0784b5736996e09361c9c、M21 main 2d168a8bc17e6879d3fa1614e0159568514729c6 を参照し、未取得の一次統計原表を後続Claude実装に利用可能な共通データ資産として取得・保全する。既存Source_Ledger等を再利用し、既取得資料の重複調査を避ける。
Claudeでは官公庁HTTP403、WebFetchのxlsx読取不可、Owner通常チャットではDNS失敗・原本取得0件。Workの利用可能な別経路を試す。週間枠直近13%を考慮し最小限の取得・検証を優先。

## 1. 最初の取得試験
内閣府2024年度SNA（2020年基準）の家計所得支出勘定を1件取得する。
公式一覧 https://www.esri.cao.go.jp/jp/sna/data/data_list/kakuhou/files/2024/2024_kaku_top.html
候補直接URL https://www.esri.cao.go.jp/jp/sna/data/data_list/kakuhou/files/2024/tables/2024i5_jp.xlsx
公式一覧から実際のリンクを確認し、HTTP取得、利用可能なブラウザ経由、e-Stat等の公式代替経路を必要に応じて試す。URL候補を正しいと仮定しない。認証・アクセス制限を迂回しない。取得原本の形式、サイズ、SHA-256、シート名、対象年、単位、実際の数値セル（雇用者報酬、可処分所得、消費等）を確認する。HTMLエラーをxlsxとして扱わない。公式代替CSV等でも同等の原表数値・系列定義が取得できれば区別して成功とする。
成功時のみ追加承認なしで次節へ展開。失敗時は同一条件の反復を避け、独立した公式取得経路を限定試行し、取得できた実原本を保全する。取得不能なら具体的なエラー・経路・未取得範囲を報告しSTOP。Owner手動取得は最終代替候補に留める。

## 2. 優先取得範囲
A 最優先：SNA制度部門別所得支出勘定（家計、非金融法人、金融、一般政府、NPISH）、GDP所得面・支出面、資本・金融勘定、貸借対照表、海外勘定。社会保障基金の内訳が利用可能なら取得。混合所得、営業余剰、雇用者報酬、財産所得、税、保険料、現金/現物給付、消費、貯蓄、純貸出を識別できる原表を優先。
B 高：日銀資金循環 https://www.boj.or.jp/statistics/sj/sj.htm （部門別金融資産負債、取引、調整、家計・NFC・金融・政府・社保・海外、預金・貸出・国債等）。法人現預金368・借入592/392の曖昧値は原表で確認できる場合のみ確定する。
C 高：法人企業統計 https://www.mof.go.jp/pri/reference/ssc/results/nenpou.htm （資産負債、売上、利益、給与、内部留保、設備投資等）。社会保障給付費の現金/現物、公費・保険料・制度別準備資産の公式原表。
e-Stat候補 https://www.e-stat.go.jp/stat-search/database?statdisp_id=0004049810 は対象系列を確認して利用。
最新利用可能な共通観測年を優先し、必要な期首・期末・年間フローを識別する。無制限の全時系列取得、家計階層別統計・産業連関表の網羅取得は不要。取得可能な範囲で優先順に進め、部分成果を失わない。

## 3. 成果物・検証
公式原本を改変せず Data/Raw/ に個別保存（再配布条件に従う）。Data/Extracted/ に必要項目の機械可読CSV、Source_Ledger.csv に公式URL・取得日・公表版・対象年/年度/時点・単位・制度部門・系列/シート/セル・原本SHA-256・サイズ・利用条件・欠落を記録。原本と抽出値の対応を検算し、欠落をゼロ補完しない。公式原表、公式解説、二次資料、推計を区別。名目実質、ストック/フロー、暦年/年度、母集団の違いを明示。抽出コード、再取得手順、取得ログ、Report.md（成功/失敗、取得件数、後続利用可能範囲）、Manifest.csv、SHA256SUMS.txt を納品する。原表の実取得と読取を成果とし、URL一覧だけで取得完了としない。統計分析・2026較正・基準勘定再構築・モデル改修・ネイティブ計算は対象外。

## 4. 引渡し・保全
Owner発出により取得・抽出・検証・以下への追加commit/pushを承認。追加開始承認不要。
Branch: work/chatgpt-handoff
Directory: handoff/chatgpt-primary-statistics-acquisition-20261219/
個別原本、ZIP配布禁止（公式xlsx原形式は維持）。既存原本上書き禁止。固定納品Commitから別経路で事後取得し、全納品原本の実バイトSHA-256・サイズを照合。台帳自己参照除外規則を明示。再配布不可・容量制約・書込み不能は明示し、許される実原本の個別引渡しを優先。取得・読取・引渡し・保全・未達を区別し、所要時間を報告。利用枠実測がなければ推測しない。

## 5. 境界
M21 COMPLETED、RP-023/M19–25 HOLD、RP-024 PENDING、M20固定基準・名目600/実質580アンカーHOLD、B12-7留保、既存Finding非Closeを維持。main/public/タグ変更、正式採用、Acceptance、Finding Close、DecisionLog、Freeze、HOLD解除、次工程自動開始は禁止。正式採番はOwner判断に留保。
