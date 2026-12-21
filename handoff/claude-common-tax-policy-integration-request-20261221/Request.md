# SPE｜共通税源形成・F/N3政策接続の限定実装依頼
Status: OWNER-AUTHORIZED / LIMITED IMPLEMENTATION AND DIAGNOSTIC EXECUTION
対象: Claude
Repository: spe-flatvat/SPE

## 固定入力
- 最新Work: 9f8fc7fefc258e79d6c65655498ced1e7eadf495
  handoff/chatgpt-performance-accrual-policy-comparison-20261220/Report.md および同梱コード・年次結果
- 履行接続診断: 9c587c8e9b64ace6c312cbe813858dfff112bb8e
- 一次統計: 6d68061c02e6774647d1feda4aee35e91d0ce673
- 政策正式本文: ed36668086af97f1b7cb43f86f694adab86c3b32
- 既存比較基盤: 2812582f56f0e9e2cf564cf3c00732934c14c6db
- M21保全: 2d168a8bc17e6879d3fa1614e0159568514729c6

## 目的
最新SQの履行・発生台帳を維持し、同一経済主体・行動規則でSQ/F/N3を比較するための税源形成と政策ルールの実行可能な純関数を作る。旧政策別GDPを入力しない。

## 実務
1. 最新コードと正式政策本文を確認し、製品税・輸入税・その他生産税を識別する。企業売上・中間投入・付加価値、輸入、最終需要、税抜/税込価格を整合させる。識別不能な税源は別掲し、恣意的な残差配賦をしない。
2. 現金履行と有限信用履行のみを該当する発生税源へ接続し、未履行・旧債回収の二重課税を拒否する。発生・納付・未払・旧債決済を分離し、主体間の対向記帳を示す。条件未同定繰延は別掲し、履行を捏造しない。
3. Fの税率・広基化・仕入控除・還元を正式本文と既存実装から照合し、年次ルールとして実装する。還元の財源・受取主体・時点を区別し、二重還元を拒否する。N3の増税前判定は確定済み過年度の実質家計現金所得等に接続し、当年の未確定値や将来情報を使わない。延期・緩和・持越しを正式条件に従わせる。本文と実装の差は明示し、政策変更を独断で行わない。
4. SQ共通税源、F、N3について固定入力で診断実計算し、税源別発生・納付・還元・家計/企業/政府への対向フローを年次CSVにする。政策差は静的診断と明記。観測値と仮定を区別する。税率やGDPを望ましい結果へ調整しない。
5. 実装前に手計算ベクトルを固定し、税率切替、控除、広基化、還元、N3判定境界、信用履行、未履行、旧債、輸入、二重計上拒否、OFF回帰を検証する。初回失敗と修正を開示する。
6. Work向けInterface.mdに状態・入力・出力・置換箇所・年内順序・trial/commit/discard・収束条件・S1〜S5回帰・SQ/F/N3限定30年比較の最小条件を記載する。ネイティブ統合と比較HTMLは次回Workに委ねる。未同定項目を理由に実行可能な範囲まで停止しない。

## 引渡し
Report.md、Interface.md、実行可能コード、試験・固定ベクトル、診断CSV、ログ、入力照合記録、Manifest、SHA256SUMSを個別原本として work/claude-handoff の新規 handoff/claude-common-tax-policy-integration-20261221/ に格納。ZIP禁止。固定納品Commitを空のbareリポジトリから事後取得し、集合・サイズ・実バイトSHA-256を照合して報告する。未達は明記。追加開始承認不要。

## 境界
M21 COMPLETED、RP-023/M19–25 HOLD、RP-024 PENDING、M20固定基準・名目アンカーHOLD、B12-7 deferred、BOJ T15等既存Finding維持。main変更、正式Acceptance、Finding Close、DecisionLog更新、Freeze、HOLD解除、政策採用・順位付けは禁止。既存成果を上書きしない。
