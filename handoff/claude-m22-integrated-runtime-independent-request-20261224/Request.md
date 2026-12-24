# SPE M22｜共通経済主体モデル統合実行基盤の独立起動・代表30年再現確認（Claude）

Status: OWNER-AUTHORIZED / LIMITED INDEPENDENT EXECUTION（Ownerの発出をもって発効）
基準日：2026-12-24 JST
Repository：spe-flatvat/SPE
納品先：work/claude-handoff

## 1. 固定入力と目的
- M22 Work固定実行パッケージ：9a96881749a195dc739e938c9da17b8ba026c015 / handoff/chatgpt-m22-integrated-runtime-20261224/
- M22 Work依頼書：daf30ddfa71ebf968debb996a0bf6f7e5e45bb57 / handoff/chatgpt-m22-integrated-runtime-request-20261224/Request.md
- 共通金融市場統合の固定Work原本：a04c73f507183dc091c28ef7dfd5ecc1ff6d5de7 / handoff/chatgpt-common-financial-market-native-20261223/
- M21固定main収納：2d168a8bc17e6879d3fa1614e0159568514729c6（固定依存の参照）。
目的は、約64段の差分再適用や先行Workのローカル環境を必要とせず、ClaudeがGitHub固定版から共通経済主体モデルを直接起動・実計算・再現確認できることを検証すること。Work側の完了申告をClaude自身のPASSには代用しない。

## 2. 独立実行
1. 固定実行パッケージを新規の空作業領域へ取得し、SHA256SUMS、Pins.txt、Fixed_Dependencies.csv、requirements.txt、Reproduce.mdに従い原本・依存を照合する。過去Work環境・ローカルキャッシュ・64段の差分再適用には依存しない。既存成果を再利用し、欠落だけを補完する。固定原本の不一致やアクセス制約を迂回せず、具体的に記録する。
2. Reproduce.mdの直接実行手順（Setup.sh、Run.sh、Compare.py）を使用する。環境（Python・依存版等）、取得・セットアップ経路、所要時間、起動・実計算の終了状態を記録する。代表SQ・ROW債なし、家計資産選択ON・共通金融市場ON、候補A・S1・既存固定条件により2026–2055年の30年を実計算する。
3. 自身が生成した生CSVの集合・SHA-256を固定Workの代表ONの期待値85件と照合する。サイズ期待値が存在する原本はサイズも直接照合し、存在しないものは未確認と区別する。2055年実質GDP418.423兆円（2026年価格）は補助確認値であり、それだけでPASSとしない。未実行・不一致・限定STOPは明示する。既存試験の全面再実行、全政策再計算、F現金15の再試行は不要。
4. 起動上の移植制約がある場合に限り、既存固定版を上書きせず、原因と最小限の起動・依存解決上の補完案を報告する。モデル式・政策条件・許容1e-8・反復上限1800・枝選択規則を変更しない。必要な補完を行った場合は固定版そのままと補完版の結果を区別する。クレジット等の削減は測定なしに達成扱いしない。

## 3. 成果引渡しと開示境界
work/claude-handoff の handoff/claude-m22-integrated-runtime-independent-20261224/ に、Claude自身の独立実行・照合の結果を示す開示可能な個別原本を格納する。Report.md、実行手順・環境・成功/失敗・所要時間・照合件数/不一致件数・限定STOPを記載した検証記録、必要な非機密の起動補完差分、納品ManifestとSHA256SUMSを対象とする。納品した範囲は固定Commitから事後取得し、集合・サイズ・実バイトSHA-256を照合する。ZIP禁止。
Business Workで生成された未納品CSVやログの移送・再格納・転送代行は対象外。Business側の受領・保全は限定STOPのまま保持する。独立実計算で生成した生CSVや内部取引・財務データも今回の外部格納対象とせず、ローカルで照合し結果の件数・判定のみを報告する。認証情報、機密、内部データ本文を開示しない。外部格納が制限・拒否された場合はその操作を停止し、迂回せず許容された範囲の結果と未達を報告する。実行・検証・成果格納・保全を区別する。

## 4. 管制
本依頼はM22の既定の独立実行確認であり、追加開始承認不要。M22全体の完了はOwner裁定事項。Business側未納品の解消やCUSTODY PASSを代替宣言しない。
M21 COMPLETED、M18 SUSPENDED、RP-023／M19・旧M19–25 HOLD、RP-024 PENDING、B12-7 DEFERRED、R4保留を維持する。M23・モデル構造変更・UI更新・正式Acceptance・Finding Close・DecisionLog・Freeze・Canonical化・main反映・HOLD解除は対象外。
