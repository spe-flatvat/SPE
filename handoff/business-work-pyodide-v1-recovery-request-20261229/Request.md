# SPE｜Version 1.0 Pyodide公開候補 Business Work限定回収・GitHub保全

Status: REQUEST / OWNER AUTHORIZATION REQUIRED FOR LIMITED RECOVERY
発行日: 2026-12-29 JST
Repository: spe-flatvat/SPE
成果格納Branch: work/chatgpt-handoff

## 1. 目的
Personal Workが生成済みの公開候補をBusiness Workで回収し、GitHubへ格納して固定版から事後照合する。新規実装・再計算・数値差修正は対象外。Ownerの実行指示をもって限定回収・handoff書込みを開始する。

## 2. 固定参照・回収対象
- 元依頼書: 790ad74fb9b90144ef0954a8ab4e320544b9602b / handoff/chatgpt-pyodide-v1-final-publication-request-20261229/Request.md
- 正式main: 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1 / engine/m24_v1/
- Personal Work生成コミット: 66467888ff2cad04cc0b1b6ea14f9bab033e10a3
- 回収原本: SPE_V1_Pyodide_Publication_Candidate.bundle、Report.md
- Personal Work報告: Chromium標準SQ/F/N3及び改変F/N3の30年実計算完走、SQ Linux WebKit完走、ブラウザ間・再実行間生CSV105件一致。公開固定値・同一設定ネイティブとの数値許容差超過及び反復・台帳行数差あり。同等性未達。GitHub push認証STOP。別Gitリポジトリへのbundle取込み後3,924ファイルのサイズ・SHA-256一致報告。
上記は送出側報告でありBusiness Work自身の検証ではない。

## 3. 原本取得・検証
利用可能な添付・Library・接続済み環境等から原本を自己回収する。Personal/Business間の共有を仮定しない。取得不能の場合は試した経路と制約を示し、Ownerに必要な原本の添付のみ依頼する。bundleを取得したら実バイトSHA-256・サイズ・取得経路を記録し、送出側期待値があれば照合する。git bundle verify、隔離リポジトリへの取込み、指定コミットの存在・整合性を確認する。既存Manifest/照合台帳を回収し、3,924件の対象集合・サイズ・SHA-256を独立照合する。期待値が取得できない場合は自己算出値と送出側照合未確認を区別し、同一性を過大宣言しない。Report.mdと既存検証証拠を維持する。bundleは既存回収媒体として扱い、新規ZIPを作成しない。

## 4. GitHub回収
公開候補入口: handoff/rp024-v1-publication-candidates-20261227/public/simulate/index.html
検証資料: handoff/chatgpt-pyodide-v1-final-publication-20261229/
原本の実際のツリー・パスを確認し、既存RP-024並行成果を保持する。現行work/chatgpt-handoffを取得し、対象コミットの祖先関係・差分・競合・容量・認証を確認する。安全なfast-forwardが可能なら原コミットを保持してpushする。分岐している場合は現行ブランチを基準に対象成果のみを安全に統合し、原コミットと新納品コミットの対応を記録する。force push、履歴改変、無関係ファイル上書き・削除、README・トップindex編集は禁止。GitHub app等の許可された代替書込み経路も検討する。容量制約・認証拒否を迂回して権限制限を破らない。競合・制約は対象限定STOPとし、可能な原本回収・保全を継続する。新規計算・モデル変更・UI変更は行わない。

## 5. 事後照合・報告
GitHub固定納品コミットから別の取得環境へ対象原本を再取得し、原本集合・実バイトSHA-256・サイズを照合する。全対象一致かつ指定保存先格納確認時のみCUSTODY PASS。部分格納・本文照合のみ・ローカルbundle照合のみでは宣言しない。原コミット、納品コミット、固定URL、入口HTML、Report.md、対象件数、取得経路、照合結果、未格納原本・具体的制約を報告する。回収記録は handoff/business-work-pyodide-v1-recovery-20261229/Recovery_Report.md に格納可能な場合に格納する。報告文書だけで成果引渡し完了としない。
数値・構造同等性未達を維持し、公開可能・正式Acceptanceと扱わない。RP-024 PENDING、RP-023／旧M19–25 HOLD維持。main書込み、正式公開、Freeze、Canonical化、Finding Close、DecisionLog更新、HOLD解除、追加クレジット購入は禁止。
