# SPE｜金融主体の資金再生産・金融仲介構造の限定ネイティブ統合・30年内生実計算

Status: OWNER AUTHORIZATION REQUIRED（Ownerの発出文面による承認後に実行）
対象: Plus Work
Repository: spe-flatvat/SPE
納品Branch: work/chatgpt-handoff
日付: 2026-12-22

## 1. 固定入力
- 最新Work: f75c60480cac516965efca5d70b1e4f4d2217be0
- Claude: 514dffd2b7ae310b378c1a5dd9cec28baea759e1
- Claude納品先: handoff/claude-financial-reproduction-intermediation-20261222/
- 接続仕様: https://github.com/spe-flatvat/SPE/blob/514dffd2b7ae310b378c1a5dd9cec28baea759e1/handoff/claude-financial-reproduction-intermediation-20261222/Interface.md

固定原本・依存物は自己回収し、必要な実バイト照合を実施する。既存成果を再利用する。

## 2. 実装・実行
1. Code/fin_reproduction.py の純関数と年次trial/commit/discardをネイティブ経路に接続。既定OFF、年一回確定、重複・不連続・非均衡拒否。既存928候補・240系列年の再現とClaude50試験を確認する。
2. bank_cash_flowの実際の取引相手・発生/現金・準備代理/預金/資本への影響を実装コードと台帳から追跡し、識別済み成分と未同定残を分離する。残差を資金供給に転用しない。
3. 既存貸出・債券利息、預金利息、費用、引当、配当、留保を重複なく銀行利益・自己資本形成へ接続できる範囲で実装する。net_interest_newが全期間ゼロである原因を確認し、既存利息との重複を排除する。利益を準備増加と同一視しない。FIN全体を銀行とみなさない。
4. 貸出実行・元本返済・債券購入/償還・決済による流動性変化を区別し、翌期の貸出/引受判断に接続する。返済による準備の自動増加は禁止。候補順位HH→NFC→GOV→ROW、既存収益性スクリーン、制約係数を維持する。
5. 保険・年金の保険料・給付・満期償還は主体・相手方・現金額・重複排除が確認できた部分のみ接続する。公的社保資金を混入させない。未同定はNone/空欄を維持し、外生補充を行わない。
6. 既存の企業投資・家計消費・政府資金調達の経路に接続し、同一年の収束と翌年への繰越を検証する。根拠のある改善を実装できる場合は観測のみで終えない。接続不能な項目は限定し、可能な項目の実装・計算を続ける。

## 3. 限定比較
C−0.5%平時、2026–2055年、SQ/F/N3共通個人税/N3置換100%のS3a・BS対照の8系列を基本とする。2026名目600/実質580を維持。既存59系列は再利用し、全系列再計算は禁止。固定OFF対照と新規ONを比較する。8系列成立時は計67系列2010行。成立しない枝は明示し、架空結果を追加しない。
実質・名目GDP、消費、投資、資本形成、所得、税収、PB、債務、未充足資金需要、貸出要求/承認/実現、国債引受、準備代理、預金、資本、利益・留保、保険プールの年次差・累積差・2055差を表示。2044–48年のSQ分岐とN3 2044年の競合を追跡する。GDP差ゼロも有効な結果だが、再現と新規機能を区別する。債務減少を財政改善と自動評価しない。

## 4. 境界
BOJ自動引受0、新規準備供給0、引受能力緩和なし、制度枠・政策条件不変、BOP自動補填なし。地方余剰・政府預金・社保積立の自由利用なし。C3未採用、C4/CF4 HOLD、B12-7保留、M21 COMPLETED、RP-023/M19–25 HOLD、RP-024 PENDING、名目アンカーHOLD維持。正式採用・Acceptance・Finding Close・DecisionLog・Freeze・main変更禁止。観測比率による残差埋めや未承認較正禁止。

## 5. 検証・納品
固定OFF回帰、Claude試験、年次対向・資金保存・期首期末連続性、代表ON再実行、HTML/CSV一致を検証。初回失敗・修正・許容差・未確認事項を開示する。実ブラウザが利用不能なら代替検証と限界を明記。
Report.md、実装コード、試験・ログ、Annual.csv、金融主体・候補・資金循環・GDP伝達の年次比較CSV、Comparison_Standalone.html、Manifest、SHA256SUMS、Custody.csvを個別原本として納品。ZIP不要。
work/chatgpt-handoff の新規納品ディレクトリ handoff/chatgpt-financial-reproduction-native-integration-20261222/ に格納し、固定Commitから空bare repoへ事後取得、集合・サイズ・実バイトSHA-256を照合する。固定Commit・リンク・所要時間・新規実装と未達を報告する。
Owner発出後は追加開始承認を待たず、実装・実計算・引渡し・保全まで進める。計画や再現だけで改善完了としない。
