# Pyodide別管制への引継ぎ

| 項目 | 固定参照 |
|---|---|
| M24atモデル・ジョブ・入力 | 9266075115c45552bc2f370f5f7e429e30007606 の handoff/claude-m24at-final-credit-closure-20261227/ |
| 候補プロファイル | Config/Public_Candidate_Profile.json の M24AT_FINAL_CANDIDATE_P。ジョブの原本は Config/Jobs.txt |
| M22実行基盤 | 9a96881749a195dc739e938c9da17b8ba026c015 の handoff/chatgpt-m22-integrated-runtime-20261224/ |
| 独立基準環境 | Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0 |
| 公開基準値候補 | Public_Baseline_Annual.csv と Case_Ledger.csv |
| オフライン閲覧型UI | Comparison_M24at.html。共通シナリオ、独立したGDP・比較指標セレクター、欠損やSTOPの明示 |

SPE_CREDIT_BASE=PRIOR。2026年のNFC企業台帳から175.775421213兆円を算出し、初回以降は前年の受理済み発生収益を使用する。倍率は6。新しい外部入力は不要。比較では基準環境の年次値、C13Y、収束・現金・貸借、欠損、ケースIDを対応づける。別実装の許容差や採用判定は別管制。閲覧HTMLはモデル実行を内蔵しておらず、Pyodide上の実計算は今回の対象外。
