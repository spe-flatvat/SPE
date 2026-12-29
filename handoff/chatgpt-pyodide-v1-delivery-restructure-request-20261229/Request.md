# SPE｜Version 1.0 Pyodide公開実行資産の必要構成見直し・軽量配信実装

Status: REQUEST / OWNER AUTHORIZATION REQUIRED FOR LIMITED IMPLEMENTATION AND EXECUTION
発行日: 2026-12-29 JST
Repository: spe-flatvat/SPE
成果格納Branch: work/chatgpt-handoff
実行環境: Ownerが使用量に応じPersonal Work又はBusiness Workの一方を指定する。重複実行しない。

## 1. 目的・Owner方針
大容量bundleのOwner手動運搬に依存せず、通常の許可済みGitHub書込み経路で更新・引渡し可能な公開実行基盤を生成する。138,178,902バイトの既存bundleのGitHub回収は打切りとし、現在の保存先で維持する。今回限りの救済も要求しない。分割bundle、ZIP、OwnerによるTermux push、手動大容量転送を代替義務にしない。既存成果を再利用し、調査・計画のみで完了としない。

## 2. 固定参照
- 正式main: 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1 / engine/m24_v1/
- main格納レシート: d6b0cc7936650a52d194111d7bb78ad9581e69e1
- 最終統合計算: 21882d6961c67abf0a6af2b65a1ef1c31611d02d / handoff/chatgpt-post-m24-final-integration-20261229/
- 生CSV原本: b89f42059660db3952b0901e191f758e4749a551
- 原本保全報告: f1520fc5b5185c7c0daf0a30d9ddcc26b72e6d38
- 最終公開候補依頼: 790ad74fb9b90144ef0954a8ab4e320544b9602b / handoff/chatgpt-pyodide-v1-final-publication-request-20261229/Request.md
- 先行公開準備: 49739c1d075405a65f0dbc1920d8ab88b7b78c08 / handoff/chatgpt-pyodide-release-preparation-20261227/
- Personal Work生成コミット（GitHub未格納）: 66467888ff2cad04cc0b1b6ea14f9bab033e10a3
- 既存bundle: SPE_V1_Pyodide_Publication_Candidate.bundle / 138178902 bytes / SHA-256 1521de0c8fd41bb652b69f47dde641ac6543ebbd1db794e07642fd2d8a19a14f
- Business Work回収依頼: 4e6af1ba0f7f809bcb6d0b3f7628d191d87bf448
- Business Work部分納品: ecd4a9378161547ecffb02cc91c7c6ed11fc9e2e / handoff/business-work-pyodide-v1-recovery-20261229/
Business Work報告ではbundle SHA一致、3,924ファイル検査、台帳記載3,923件一致、Report.md一致、報告・照合台帳のみGitHub事後照合済み。残る3,923件は未格納。Git直接書込み認証STOP、接続経由で必須SciPyファイルが転送上限超過。既存照合を再実施すること自体を目的としない。送出側報告と自己検証を区別する。利用可能な既存ローカル・固定GitHub成果・台帳から自己回収し、旧bundleの再添付を必須にしない。

## 3. 実装要求
既存3,924ファイルの台帳を利用し、公開実行必須・固定共通・構築時のみ・検証証拠・一時資産を分類し、容量と依存関係を把握する。原本未取得の項目は未確認と明記する。配信単位と開発納品単位を分離する。
Pyodide/NumPy/pandas/SciPy等は必要な固定版を特定し、公式CDN又は正規配布元等からの取得を候補として実際に検証する。採用は固定版・整合性検証・ライセンス・CORS・配信継続性・ブラウザ互換性・通信量・障害時STOPを確認した場合に限る。未固定latest、無断バージョン変更、検証不能な代替資産は禁止。外部取得が成立しない場合は許可済みの別経路を検討し、成立しない部分を限定STOPとする。転送制限の回避を目的とする無意味な分割や権限制限の迂回は禁止。
正式mainエンジンと固定入力を再利用し、必要なブラウザ用資産のみを構築する。公開時の相対パスとGitHub Pages相当のHTTP配信で動作させる。ブラウザから秘密情報・認証トークンを要求しない。不要な検証CSV・ログ・キャッシュを公開資産に混入させない。ただし既存原本は削除しない。必要な実行資産の取得・構築手順を自動化し、通常更新時に固定資産の再納品を要求しない。外部資産を含む総通信量とGitHub新規格納量を区別して実測する。
先行UI、既存4可変入力、公開採用値・復元・差分、各入力1～3行の説明、NEGATIVE_M05の正確な説明と単一選択肢の固定表示、利用案内、進捗・取消・再実行・CSV保存・資源解放を維持する。既存未達機能は未達と明示し、見かけだけの実装をしない。重量資産は実行開始時に取得する。公開結果や近似で実計算を代用しない。

## 4. 実計算・同等性境界
正式Version 1.0の計算構造・政策条件を変更しない。本線24条件・限定感度6条件を比較基準とし、B0は公開本線と区別する。既存Workの標準SQ/F/N3・改変F/N3完走、SQ Linux WebKit完走、生CSV105件ブラウザ間・再実行一致報告を維持するが、公開値・ネイティブとの数値許容差超過及び反復・台帳行数差は未達のまま扱う。
再構成した配信経路で少なくとも代表標準1件及び代表改変1件の30年実計算を実施し、公開値又は同一実効設定のネイティブと比較する。既存ブラウザ原本が取得可能なら同一設定で再構成前後も比較する。取得不能ならその比較未実施を明示する。資産変更の影響に応じ必要な追加代表ケースを実行する。全30条件の一律再実行は不要。既存差異の原因情報を維持し、配信構成変更による新規差異と区別する。差異が環境・設定・アダプタに起因し、計算構造変更なしで限定修正可能なら根拠を示して修正・再計算する。許容差緩和でPASS化しない。UI表示と実計算、再現性と数値・構造同等性を分離する。
Chromium、可能なWebKit、HTTP相対パス、初回取得、再実行、取消・エラー、資源解放を確認する。実機未確認を明示する。転送量、取得/初期化/計算時間、メモリ指標を記録する。公開可否はOwner判断であり、中級未達によってREAD・COMPARE・上級を停止しない。

## 5. 成果格納・終了条件
公開候補共通格納先: handoff/rp024-v1-publication-candidates-20261227/
中級入口: handoff/rp024-v1-publication-candidates-20261227/public/simulate/index.html
検証・再現資料: handoff/chatgpt-pyodide-v1-delivery-restructure-20261229/
既存RP-024並行成果を保持し、README・トップindex.htmlは担当外。既存候補の変更は中級対象に限定し、競合時は対象限定STOP。force push禁止。
実際に起動可能な公開候補、固定依存台帳、構築手順、資産分類・容量比較、代表実計算結果、比較証拠、Report.mdを必要範囲で個別原本として納品する。GitHub接続等の許可済み通常書込み経路で実資産を格納し、固定Commitから事後取得して実バイトSHA-256・サイズを照合する。外部取得資産は固定取得先・期待ハッシュ・取得検証結果を別記し、GitHub格納済みと混同しない。固定納品Commit、入口HTML、起動方法、未格納・未検証・未達範囲を報告する。CUSTODY PASSは指定格納対象の実バイト照合成立時のみ。報告だけの格納を成果完了としない。書込み不能時は具体的制約を報告し、Owner手動運搬を要求せず可能な成果を保持する。
追加クレジット購入、main書込み、正式公開、計算構造変更、正式Acceptance、Finding Close、DecisionLog更新、Freeze、Canonical化、HOLD解除は禁止。RP-024 PENDING、RP-023／旧M19–25 HOLD維持。Ownerの実行指示で開始し、追加の開始承認は不要。
