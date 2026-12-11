# 家計所得への GDP フィードバック強度の診断(DRAFT・非正式・2026-12-11)

Owner の問い:3施策で世帯所得が同じに推移しており、SQ と F の差がほとんど出ないのは、家計所得連動のモデルが貧弱だからではないか。
固定入力・固定コード・固定結果は変更していない(統合ランナー `9b687e8c`、検算成果 `affe0c8a`/`51e3475b`)。M20、M19/RP-023 HOLD、RP-024 PENDING、R4保留は不変。Acceptance・Finding Close・DecisionLog・採用は行っていない。

## 1. 前回説明の訂正
前回の回答「GDPが変わっても賃金・所得にはほとんど戻らない」は不正確だった。コード上は次の3つに分かれる。
- 消費への戻り:`feedback = income_feedback × gap × coreD`(gap = 前年の Y−coreY)。pinned 値 `income_feedback`=0.08。消費目標 Ctarget に `generic_mpc`(0.72)を掛けて入る(Runtime `Resolved_Common_Runtime_BASE_SQ_REPLAY.py.txt` l.241,247、パラメータは `Common_Trace_BASE_SQ_REPLAY.json`)。
- 賃金代理への戻り:`wage_gap_elasticity`=0.3。
- 戻らないもの:家計セル所得の指数。C4.1 の `factor = (SQ基準の coreY/労働)^α`(α=0.5、COMMON_05)を3施策で共有(C4.1 `Run.py` l.86-88)。施策の GDP には反応しない。出力の `income_total_trn` が3施策でほぼ同じなのはこのため。

## 2. 診断(コード・固定入力は不変)
`income_feedback` のみを 0.08(現状)/0.30/0.60 に変えて統合ランナーの候補設定を再実行。0.60 は `household_income_share`(0.6)と同じ比例の戻り。変更は一時作業コピーの `Household.py` の上書き表に 2キー(`fb`、`wgap`)を足すだけで、`Code/Diag_IncomeFeedback.py` に収めた。
- 条件:BACKGROUND、(C,NEGATIVE_M05)、(A,NEGATIVE_M05)、(C,BASE_1PCT)。各3施策×30年。
- 検査:0.08 の結果は納品済みの Metrics_Annual の候補と最大差 5.0e-8(CSV の有効桁の範囲)で一致。全ケース収束。

2055年 実質GDP(兆円)
| 経路 | fb | SQ | F | N3 | F−SQ | N3−SQ |
|---|---|---|---|---|---|---|
| C NEG | 0.08 | 441.47 | 449.55 | 404.69 | +8.08 | −36.79 |
| C NEG | 0.30 | 442.34 | 449.55 | 399.89 | +7.21 | −42.45 |
| C NEG | 0.60 | 444.04 | 449.55 | 390.30 | +5.52 | −53.74 |
| A NEG | 0.08 | 378.16 | 382.84 | 350.39 | +4.68 | −27.76 |
| A NEG | 0.30 | 378.16 | 382.84 | 347.09 | +4.68 | −31.07 |
| A NEG | 0.60 | 378.16 | 382.84 | 340.37 | +4.68 | −37.79 |
| C BASE | 0.08 | 633.45 | 648.78 | 590.87 | +15.33 | −42.58 |
| C BASE | 0.60 | 617.49 | 638.37 | 555.41 | +20.88 | −62.07 |
(C BASE の 0.30 は未実施。2035年を含む全年は `Results/Annual_Diag.csv`。)

## 3. 読み
- 戻りを比例の強さまで上げても、F−SQ は一方向には広がらない(C NEG は縮小、A NEG は不変、C BASE は拡大)。SQ と F の差の小ささの主因を、家計所得連動の弱さとは言えない。
- F の GDP は戻りの強さに依らず一定のケースが多い。F は供給上限が拘束する年が多く(C NEG 21年)、GDP が需要ではなく供給で決まるため。
- N3−SQ は戻りが強いほど広がる(現金が大きく減り、ギャップが負のため)。
- SQ と F の差が小さい理由は、過去の監査(12-03)の結論と整合的:施策本文の成長率加算は未接続(STRUCTURAL_ONLY)で、施策依存の TFP・制度改革経路はなく、差は現金増減と投資の経路に限られる。本診断では直接検証していない。

## 4. 未検証・限界
- 家計セルの所得指数を施策別の GDP に連動させる版は未実施。N3 の税基盤(税収が名目GDPの約4割)への影響は仮説。
- BACKGROUND のみ。危機ケース、`wage_gap_elasticity` の単独感度、C BASE の 0.30 は未実施。
- 診断は感度であり、`income_feedback` の適正値の推定ではない。

## 5. 再現
`python3 -B Code/Diag_IncomeFeedback.py RUN_PY REPO SCRATCH OUT_JSON CONDITION PATH BACKGROUND FB [WGAP]`(RUN_PY は `9b687e8c` の `Run.py` を無改変で、REPO は固定 Commit を含む checkout)。1ケース約1〜2分。`Logs/` に実行ログ。
