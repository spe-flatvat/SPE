# SPE M24d｜Work実行継続指示・一次統計回収と実装用データ納品

Status: OWNER-AUTHORIZED / LIMITED RESEARCH AND DATA DELIVERY
Repository: spe-flatvat/SPE
担当: ChatGPT Plus Work相当実行環境
納品先: work/chatgpt-handoff

## 固定依頼と継続範囲
原依頼書固定Commit: 6d46d0ea9d2f25464610b40b3b3fbef75dcf5c06
原依頼書: https://github.com/spe-flatvat/SPE/blob/6d46d0ea9d2f25464610b40b3b3fbef75dcf5c06/handoff/chatgpt-m24d-taxbase-statistics-request-20261225/Request.md
Claude M24c固定納品: e2f7fa736087658951153087e0d8a5efe1452a7d

本書は原依頼の実行環境切替・継続指示であり、新規工程・再採番・追加承認ゲートではない。原依頼の実務範囲と成果条件を維持する。

## 先行到達点
先行ChatGPTは固定依頼書、Needed_Statistics_for_Handoff_M24c.csv、TaxBase_Ledger_Correspondence_M24c.csvの取得を報告した。内容確認までで終了し、統計取得・加工・納品は未実施。具体的取得エラーは未確認。既存確認を再利用し、必要な原本を自己回収する。先行AIの申告を自らの実バイト検証に代えない。

## Work実行指示
1. 原依頼書に従い、FBaseInput.pyと入力CSV仕様を確認し、N1–N3優先で官庁公式統計の実取得を直ちに開始する。N4–N6も可能な範囲で進める。依頼理解・計画・着手報告だけで応答を終了しない。
2. ブラウザ、公式ダウンロード、公開API、実行環境等の利用可能な経路で原表を取得し、実バイト・SHA256・サイズ・出典・表番号・対象範囲を記録。失敗時は具体的エラーを記録し、同一失敗を反復せず代替経路を試す。取得不能は対象別に限定STOPとする。
3. 原依頼に従い非課税対価と既課税取引を識別し、観測値・推計・上限・未識別を区別する。教育7.0073兆円、住宅残余30.69兆円、金融保険19.9173兆円を確定課税標準と扱わない。帰属家賃・資産残高・純購入・件数を現金総取引額と混同しない。
4. 実装用CSV、抽出換算コード、出典台帳、検算結果を実際に生成する。M24c仕様に適合しないデータは別表と接続要件を納品し、架空値・未確認按分を禁止。M24c既存3 FAILは未解決のまま保持する。エンジン改修・30年実計算はClaude担当。
5. 原依頼の納品物を個別原本でwork/chatgpt-handoffへ格納し、固定Commitから事後取得して実バイトSHA256・サイズを照合する。ZIPなし。転送不能なら取得可能な部分成果を引き渡し、未保全範囲と具体的制約を明記する。
6. 追加開始承認を待たず、利用可能な実行能力の範囲で実成果の生成・検証・引渡しまで継続する。全件取得不能でも部分成果を納品する。実行不能の場合は試行内容と技術的制約を報告し、管理文書のみで完了としない。

## 境界・最終報告
M23 CLOSED、M24継続、RP-023/旧M19–25 HOLD、RP-024 PENDING、R4保留。既存限定STOP・Owner裁定留保を維持。main変更・正式採用・Freeze・公開承認・DecisionLog更新なし。Business追加クレジットなし。
N1–N6別の取得・識別・加工・検証・引渡し・保全・STOP、固定納品Commit、Claude受領手順、残存制約、Owner裁定事項、所要時間を報告する。実バイト検証未了をARTIFACT READY/CUSTODY PASSとしない。
