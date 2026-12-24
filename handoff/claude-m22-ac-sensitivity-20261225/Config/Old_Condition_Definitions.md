# 旧A/C条件・非労働成長4経路の定義（旧固定成果から自己回収した内容）

出典: 旧感度 Report.md §1（固定 5092714f）、C5_Config.json（固定 6948ae06 ツリー）。経路・条件の名称だけで同一性を仮定せず、数値入力は固定原本から取得した。

| 項目 | 旧M20動学段（旧C5の24ケース） |
| --- | --- |
| 条件A | `nonlabor_factor *= 1 + g[i] − risk`（リスク恒久控除、元デフレータ維持） |
| 条件C | `nonlabor_factor = CUM_g[i] × イベント回復係数[i]`、物価は固定P2 |
| 経路 | BASE_1PCT: +1.0%定数（=M20）／ DECLINE_1_06_03: 1.0%(2027–34)→0.6%(2035–44)→0.3%(2045–55) ／ STAGNATION_0: 0% ／ NEGATIVE_M05: −0.5%定数 |
| 適用箇所 | `Runtime_Sens.py` の `adapt()` のみ。労働・人口、リスクイベント、政策パラメータは不変。SQ・F・N3に同一の g[i]を適用 |
| 基準年・期間 | 2026–2055（30年）、実質GDP基準2026年=580兆円 |
| 固定ソース | M20 `6ffd83bb2ce4944ea59690b63e93aca1f6826c40`、動的段 `586cceb2a86c66265237a3616b92dc78f506c786` |
| 件数 | 3施策×2条件×4経路=24ケース、720行 |

## 最新M22基盤での継承状態（本件で確認）
- M22の起動は、M21 B11/B12系の経路選択（`Run_Full.py` の `ROUTES`）を継承する。経路は `A_NEGATIVE_M05`、`C_NEGATIVE_M05`、`C_BASE_1PCT` の3つだけで、技術成長 `b10_technology_growth` の表も `NEGATIVE_M05`(−0.005)と`BASE_1PCT`(+0.01)の2値だけ。更新投資スケジュール `b6.renewal` のキーも `A|NEGATIVE_M05`、`C|NEGATIVE_M05`、`C|BASE_1PCT` の3つ。
- 旧M20のA/C式（nonlabor_factorの扱い）そのものはM22に存在しない。M22のA/Cは、M21で定義された別の入力束（更新投資スケジュール、`legacy_core_state`、金利列 `b3_rates`、家計残差 `household.fixed_residual`）で、旧定義と同一とは確認できない。
- DECLINE_1_06_03 と STAGNATION_0 は、M21/M22の固定原本に技術成長値・更新投資スケジュール・起点ファイルが存在しない。数値を創作できないため限定STOP。
