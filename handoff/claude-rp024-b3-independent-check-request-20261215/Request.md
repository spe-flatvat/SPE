# SPE｜系列B3 統合成果のClaude独立検算依頼
発出日：2026-12-15 JST
Repository：spe-flatvat/SPE
Status：REQUEST / Owner発出により実行開始

## 1. 目的
B3統合候補の計算・実装・比較UIの独立検算を行い、系列C拡張と初期公開範囲判断に利用できる証拠を提出する。正式採用や公開承認ではない。既存PASSを再利用し、変更箇所に集中する。

## 2. 固定対象
主対象：a2a1e5956041482a1c015b6623b063c78bd98061
handoff/rp024-b3-integration-20261215/
依頼書：622fa8b553b13329c247583f02ccba40bfc44290 / handoff/rp024-b3-integration-request-20261215/Request.md
比較基準：
- B1 7b74465a4e6989ef6d1b29700f4bc13d69a399b2 / handoff/rp024-policy-connection-completion-20261214/
- B2 b64b935878f3641fb32491a106bfde7a2e202f7f / handoff/rp024-risk-deterioration-analysis-20261214/
- B2-2 4594ba177cf0b8335c0fee905181fadd7b008a9a / handoff/rp024-f-crisis-gdp-cause-analysis-20261215/
- B2-3 a913eda56263460b40940c3c0ee5445117642218 / handoff/rp024-supply-capacity-transmission-20261215/
- B2-4 aed2efb782cec396f2554efbd5286508449e2f1f / handoff/rp024-common-supply-feedback-20261215/
- 改訂政策候補 afa4cfd7c39bb146fc405811a3d964af48404054 / handoff/rp024-model-integration-recalculation-20261214/
- Claude既存独立検算 5fc2ccdac6328feb5511e0ce3bc8528c6f64ade0 / handoff/claude-rp024-recalculation-check-20261214/
- 正式政策 ed36668086af97f1b7cb43f86f694adab86c3b32
固定原本・依存を自己回収。B3のManifest/SHA256SUMSに従い対象原本の実バイトSHA-256・サイズを独立照合し、自己参照除外等の対象範囲を明記。Workの31/31報告を自己検証と混同しない。取得不能範囲は限定して記録し、検算可能部分を継続。既存Claude検算の同一固定版・同一条件PASSは再利用し、旧版全体の再査読は不要。

## 3. 独立検算
BASE36系列1080年次、FACILITY F12系列360年次、FEEDBACK36系列1080年次、計84系列2520年次。新規本計算48系列1440年次。FACILITYのSQ/N3はBASE参照であり独立計算ではない。
全固定出力についてキー・欠落重複、2026基準、BASEとB1 Integrated_Annual等の同一性、参照同一性、C5/GFS、供給上限・希望需要・未充足・余力、資本・財政残高、家計、復旧資金室、非収束表示を独立集計・照合。符号付き累積危機差、損失のみ、損失率、規模効果・感応度、モデル差の差を元年次から独立算出し、比較表・UIデータと照合。会計分解と因果推定を区別。
FACILITY：一般Kの施設タグ控除、前年末専用国内施設サービスへの置換、既存費用・技能・減耗、二重計上防止を確認。A条件の教育価格列と一般Iコア価格の異なる実質化経路は既存由来か、比較上の影響・留保を確認。
FEEDBACK：前年符号付き需給差5%、前年GDP1%上限、消費・設備同額振替、通常更新代理予算、差分資本減耗・翌年サービス、先読みなし、資金相殺、物理復旧維持を確認。係数は実証未較正、消費振替は条件付き仮定。正式採用・実証妥当性を認定しない。
B1 N3暫定VAT列固定、F50/50ゼロ条件、BASE既定、排他的モデル選択、旧リスク移植・CAPOFF・供給上限加算なしを確認。N3のB2-4旧版との違いを誤差扱いしない。
代表C/NEGATIVE_M05複合の累積危機差（実質兆円）：BASE SQ−404.633/F−526.365/N3−221.073、FACILITY F−526.346、FEEDBACK SQ−395.646/F−512.973/N3−212.667。丸め前の元データで検算。F2055条件付き中央債務2941.064/2941.046/2940.097名目兆円。実債務とは区別。
既存A/NEGATIVE_M05 F南海・複合の3モデル未収束参考値を維持し、新規未収束なしとの報告を確認。未収束をPASSにしない。

## 4. 実再計算
固定ランナーを改変せず、代表C/NEGATIVE_M05平時・複合のBASE6、FACILITY F2、FEEDBACK6をネイティブ再実行し、固定出力と比較。A条件の施設実質化・既存未収束は固定出力とコードを重点確認し、必要時のみ追加実行。環境・コマンド・依存・差分・許容誤差と根拠を記録。全48新規系列の再実行は資源が許し有益な場合に限り、必須化しない。全固定出力の独立数値検算と実再計算範囲を区別。同一ランナー再現を独立実装と称さない。差異があれば対象を限定し、他の検算を継続。修正実装は対象外。

## 5. UI
固定静的HTMLを実ブラウザ320px/1280pxで確認。BASE既定、3モデル・政策・経路・危機切替、FACILITY参照、N/A・未収束、試験係数・基準版・条件付き債務の留保、数値と固定CSV一致、表示崩れ・コンソールエラーを確認。実機未確認なら明記。ブラウザ内再計算や公開操作は対象外。

## 6. 報告・保全
work/claude-handoff の handoff/claude-rp024-b3-independent-check-20261215/ に Report.md、独立検算コード・結果CSV、実再計算差分・ログ、UI確認証跡、再現手順、Manifest.csv、SHA256SUMS.txtを個別原本で格納（ZIP禁止）。固定Commitから事後取得し実バイトSHA-256・サイズ照合。自己参照除外と対象数を明記し固定URLを報告。重大な差異・軽微な注意・未確認範囲を区別し、既存PASSと新規PASSを分離。問題があれば再現条件・影響範囲・根拠を提示。保全不能時も実成果を引き渡し未保全と明記。
Owner発出後追加開始承認不要。M20固定、RP-023/M19 HOLD、RP-024 PENDING、R4保留維持。main・公開・政策本文・B3原本の変更、正式採用、Acceptance、Finding Close、DecisionLog更新、Freeze、HOLD解除は禁止。新規監査ゲート、実証較正、Pyodide統合、モデル修正は対象外。
