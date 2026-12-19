# SPE RP-024｜B12-9 独立検算・投資判断構造精査依頼
2026-12-19 JST
Status: OWNER AUTHORIZATION REQUIRED VIA ISSUANCE / INDEPENDENT CHECK
Repository: spe-flatvat/SPE

## 固定対象
- B12-9成果: 72500ce72e7f2040d281feadce5809655da0dc7d / handoff/rp024-b12-9-maintenance-persistent-demand-20261219/
- B12-9依頼書: ff9de81466646fca69fe040e780de0fe09bd8f00 / handoff/rp024-b12-9-maintenance-persistent-demand-request-20261219/Request.md
- B12-8成果: 025521d3fd21630717533081f995aac663acce4b
- Claude B12-8独立検算: fcae2b75a7f885a96c123fb3abbbac178b6be140 / handoff/claude-rp024-b12-8-independent-check-20261219/
- B12-6成果: 6da3e3ebb48829176623df70527a0471a795ae3c

## 目的・実行
固定38原本を自己取得し実バイトSHA-256・サイズを照合する。固定ランナー無改変で統合ONのSQ/F/N3各30年次とOFFを再現し、必須内部BASE/VAT_OFFを別計上する。既存PASSを再利用し、不要な反復を避ける。再現と自作式による独立検算を区別する。
- A（前年非需要拘束時の前年減耗を参照した中立希望引上げ）とB（直前2年の供給限界下未充足需要）のラグ、境界、独立スイッチ、最大値採用、既存係数・上限、共有資金枠、弱化控除、決裁・納入・更新優先・復旧競合・資本恒等式を独立確認する。初年、ゼロ、枠超過、需要拘束、供給余力、二重加算防止を含む。OFF復帰と内部VAT_OFFへの適用を確認する。
- 固定台帳のA単独/B単独/統合の静的算術を再構成し、動学効果とは区別する。新規個別動学ランは実施しない。
- SQ/Fの更新不足縮小とN3の累積不足174.1733→202.8241、需要拘束2035年以降21年、A不発、最低稼働率低下を独立再集計する。希望・枠・決裁・納入・全形成・減耗の差を年次分解し、資本残高差と不足累計の関係を確認する。需要拘束時A停止の寄与は静的算術と観測経路で説明し、因果未識別部分を明示する。
- 労働減少、資本深化、資本/GDP、稼働余力、希望需要超過を資本不足と同一視するリスクを精査する。受注実測なし、資金源未閉鎖、旧需要コア未識別を維持。GDP増加を採否基準にしない。
- GDP・消費・家計資源・PB・中央未充当等の報告値を再集計。FのVAT補助経由効果は分離不能なら明記。既存B12-5 C5、B12-6 F3-1所見は閉じない。
- 次工程候補として、需要拘束下でも合理的な維持更新を認識する方式、設備縮小・廃棄との区別、持続需要と資本/労働制約の識別を整理。既存枠内、強制更新なし、新規資金供給なし、恣意的係数変更なし。候補ごとに変更箇所、必要証拠、副作用、最小実計算案、Owner判断事項を示す。提案のみで実装しない。

## 成果引渡し
Report.md、Structural_Differences.md、Improvement_Candidates.md、必要な式対応表・独立検算コード・結果・ログ・Reproduce.md・Manifest.csv・SHA256SUMS.txtを個別原本で work/claude-handoff の handoff/claude-rp024-b12-9-independent-check-20261219/ に追加格納する。ZIP禁止、既存原本上書き禁止。固定Commitから別途取得し全原本の実バイトSHA-256とサイズを照合し、保存先・取得経路・件数・不一致・所要時間を報告する。再現、独立検算、内部評価の件数を分離し、FAIL/INFO/識別不能/未検証、検算側の誤りと修正、環境適応を開示する。許容値は事前設定し結果に合わせて緩めない。
追加承認待ちは不要（Owner発出後）。新規感度、全系列再計算、UI更新、正式採用、Acceptance、Finding Close、DecisionLog、Freeze、main/public反映、M21起票は禁止。RP-023/M19–25 HOLD、RP-024 PENDING、M20固定基準・名目アンカーHOLD、N/C3対象外、R4繰延、B12-7課税ベース改定留保を維持する。
