# 補完調査｜N3の約45兆円差の発生箇所・教育ストックH・供給側経路の対応・需要／供給効果の分離（DRAFT／非正式）

作成: Claude（独立検証者）／2026-12-03／依頼: ChatGPT 経由の補完調査 4項目（Owner 承認の範囲）
位置づけ: 前回の共通非労働成長感度（固定 Commit `5092714f…`）の補完。M20固定基準は変更せず、診断用の限定計算だけを別実行した。Acceptance・Finding Close・DecisionLog・Freeze・Canonical化・政策変更・補正実装は行っていない。M19–25／RP-023 HOLD、RP-024 PENDING、既存の留保を維持。特定施策に有利な結果や v5 への数値接近は目的にしていない。財政・債務・償還の再計算は行っていない（要求外）。

## 0. 結論

1. **N3の約45兆円差は、ほぼ全部が「家計消費の需要チャネル」（`GDP_C_difference`、2055年 −48.3）で、発生源は政策税差分（名目 2030年 28→2032年 86→2055年 108 trn）と年金ブロックが家計資源を減らす経路**。供給・コア・労働の差は 0（240行すべて）。
2. **「定額」に見える理由は、税基盤が実質所得の水準に連動しないため**。合成世帯の課税所得は `調査所得 × 物価指数 × income_scale(1.04) × 世帯数` で組まれ（`N3_Components.py` l.36）、SQの実質GDPや生産性が下がっても動かない。診断実行で基盤を SQ の実質水準に連動させると、2055年の対SQ差は −8.5%（基準）→ −9.0%（−0.5%経路）と**ほぼ一定**になり、定額性が消える（絶対額は −44.97 → −30.83）。
3. **教育ストックHは F・N3 とも全年 0**（F統合版で教育予算・奨学金のマクロ入力を 0 に上書きしているため）。既存式のまま F の純追加教育支出を H に入れる診断では、2055年の F 実質GDPは +0.38（半分）〜+0.76（全額）trn にとどまる。**既存実装で接続しても効果は小さく、構造的な効きは `capacity_absorption=0.5` と小さい収率で限定される**。
4. **供給側経路は、施策依存の TFP／制度改革が全施策で未実装**。F は「教育訓練→有効労働」と「投資→資本→供給項」が部分実装、N3 は企業投資のみ部分実装。本文にある「教育効果GDP+0.3%・賃金+0.2%」「消費刺激／投資促進 +0.3〜0.7%／年」の数値は、実装上は成長率加算として接続されていない（モード OFF）。
5. **供給上限は `slack=2%` の余裕のため拘束しない**。F では `slack` が約1.5%を下回ると拘束し始め（1.0%で21年拘束、2055年GDP −1.8）、N3 は `slack=0` でも実質的に拘束しない。需要側効果と供給側効果を区別して評価するには、**既存列だけで作れる分解（§5）と、小さな入力追加（§4 の C1〜C5）で足りる**。

## 1. N3の対SQ GDP差の発生箇所（項目1）

**構成（2055年、基準）** `Results/N3_Gap_Anatomy.csv`: 差 −44.97 ＝ 消費 −48.30 ＋ 投資 +2.07 ＋ 供給吸収 +1.24 ＋ その他 +0.01（コア・労働・G・未充足 0）。

**年次推移（条件A、基準経路）**: 差は2030年 −7.6、2031年 −18.2、2032年 −30.6、2035年 −39.0、2040年 −47.0、2043年 −50.0（最大）、2045年 −49.9、2050年 −47.4、2055年 −45.0。2030〜32年の急拡大は、家計課税の段階導入（`phase = (y−2030+1)/3`）と、消費の部分調整（λ_C=0.6）。2040年以降の水準は、政策税差分の実質額が人口減で縮む一方、75歳年金ブロックの消費減が積み上がって相殺する。

**政策税差分と経済規模** : 政策税差分（名目）は 2030年 28.1（SQ名目GDPの4.3%）、2032年 86.4（13.1%）、2055年 108.3（10.6%）。実質（SQデフレーター除し）では 2032年 70.4 → 2055年 56.0。消費差／実質税差分は 0.32（2030年）→0.86（2055年）と上昇する。発生源の詳細（11/23 の既存帰属調査、再利用）: 2055年の消費差の中間経路は、給与・事業税 −30.7、金融税 −1.4、公的年金給付差 −10.2、基金運用益の振替 −1.6、所得還流 −2.1、法人改革の配当 +1.1。2×2対照では、家計課税ブロックの寄与 −34.1、年金ブロック −12.1、相互作用 +0.3（2055年）。

**計算箇所**:
- 税基盤: `handoff/chatgpt-n3-model-expansion-20261121/N3_Components.py` l.36 `income = x['income_yen']*idx*uplift`（`idx`＝物価比、`uplift`＝`income_scale` 1.04）、続く数行で `target30=income*labourshare*.30`、`target20=income*finshare*.20`、既存税額（`oldtax`、同じく `idx` のみで指数化）との差を `hhph`（段階導入）で適用。
- 動的基盤: `handoff/chatgpt-n3-f-parity-implementation-20261122/Components.py` l.21 `cfg['income_scale']=before.get('income_scale',1.04)*wage`。`wage` は N3 名目賃金／SQ名目賃金の**比**で、水準の変化を打ち消す。
- 賃金: `handoff/chatgpt-n3-gdp-gap-causal-attribution-20261123/Resolved_Instrumented_Runtime.py.txt` l.64 `wage = wage0*(d/coreD0)*shock*(1+ε·gap/coreY)`。**賃金は物価と産出ギャップだけに連動し、非労働成長（生産性）には連動しない**。
- 需要への変換: 同ファイル Ctarget 式（`domestic_share/d × [MPC×(現金＋所得還流−…)…]`）。税差分が家計現金を減らし、消費状態 `C=(1−λ_C)C_prev+λ_C·Ctarget` に入る。

**診断実行（限定計算、`Results/N3_Income_Index_Diagnostic.csv`）**: `income_scale` に `IDX[i] = SQ coreY(経路)[i] / SQ coreY(BASE)[i]` を掛ける（BASE では IDX=1 で M20 と同一、検証済み）。

| 条件 | 経路 | 現行：差(trn)／対SQ% | 実質所得連動：差(trn)／対SQ% | 政策税差分 2055 現行→連動 |
|---|---|---|---|---|
| A | 基準 | −44.97／−8.50 | −44.97／−8.50 | 108.3→108.3 |
| A | 逓減 | −44.88／−9.54 | −40.62／−8.63 | 109.1→95.1 |
| A | 0% | −44.77／−11.32 | −34.91／−8.83 | 110.1→78.1 |
| A | −0.5% | −44.62／−13.06 | −30.83／−9.03 | 110.7→66.0 |
| C | 基準 | −44.74／−6.65 | −44.74／−6.65 | 105.4→105.4 |
| C | −0.5% | −45.00／−10.33 | −31.02／−7.12 | 109.2→64.4 |

読み: **対SQ比で見た N3 の差は、基盤を実質所得に連動させるとほぼ経路に依存しない**。これは「定額性が基盤の固定による」という因果の診断で、N3 政策の妥当な大きさを示すものではない（合成世帯の課税基盤は全国較正未了のまま。既存報告の留保を維持）。M20 の基準値は、基盤を生産性（1人当たり）に連動させる場合は変わる。

## 2. 教育ストックHの構造（項目2）

**式**（`Resolved_Common_Runtime_BASE_REPLAY.py.txt`）:
- 投入 l.229: `education_nom = eduflow + scholarship + firm['human']`。`eduflow = edubase×phase(y,education_start)×multiplier`（l.222-223、`edubase = education_program_budget` または `education_flow_share×coreN`）、`scholarship = scholarship_spend×phase`、`firm['human'] = release×governance_allocation['human']`（l.101-102）。
- 蓄積 l.274: `H = (1−education_decay)·H + education_nom/coreD`（減耗 3%、初期 0）。ラグは無い（投入の翌期から効く）。
- 供給 l.253: `supply = capital_yield·(1−depreciation)·K + education_yield·(1−education_decay)·H`（収率 0.06）。
- 需要・上限 l.260-261: `desired` に `capacity_absorption(0.5)×supply`、`capacity` に `supply` の全額。

**投入が 0 である理由**: F統合版は、教育を別モジュール（`f-education-20261121/Model.py`）で扱うため、`education_program_budget=0, education_flow_share=0, scholarship_spend=0, training_credit_rate=0`、`governance_allocation['human']=0`、`growth_hypothesis_mode='STRUCTURAL_ONLY'` に上書きする（同 Model.py l.136 付近のパッチ）。教育モジュールの出力は、(a) 有効労働（`education_effective_labor_added`→`effective_productive_workers`、l.137）、(b) 施設投資（`education_facility_domestic_nominal_trn`→`invest_nom`、l.138）、(c) 需要（`education_service_domestic_nominal_trn`→`desired`、l.143）、(d) 奨学金の現金・消費（l.139-142）の4経路で入り、**Hには入らない**。N3 も `education_nom=0`、`governance_allocation['human']=0`。

**限定計算（`Results/H_Share_Diagnostic.csv`）**: H式の l.274 に `+share×z['net_additional_education_spend_trn']/coreD` を足す診断（既定 share=0 で M20 と同一、検証済み）。

| 条件 | 経路 | share | F実質GDP 2055 | share0比 | F−SQ | supply項 |
|---|---|---|---|---|---|---|
| A | 基準 | 0／0.5／1.0 | 540.27／540.66／541.04 | 0／+0.38／+0.76 | 11.31／11.69／12.08 | 1.85／2.58／3.31 |
| A | −0.5% | 0／0.5／1.0 | 349.45／349.83／350.21 | 0／+0.38／+0.76 | 7.95／8.33／8.71 | 1.61／2.33／3.06 |
| C | 基準 | 0／0.5／1.0 | 686.43／686.81／687.19 | 0／+0.38／+0.76 | 13.88／14.26／14.64 | 2.04／2.77／3.50 |

読み: 全額投入でも supply 項は +1.46 trn（GDPの0.3%）、実質GDPは +0.76（= 0.5×供給増）。**既存式でHを接続しても、収率 0.06・減耗 3%・吸収率 0.5 の組では、F−SQ を 7%程度しか動かさない**。経路を足すかより先に、(i) 教育の効果をどの経路（有効労働／H／水準効果）で数えるか、(ii) 二重計上を避ける排他規則、が要る（§4 C1・C2）。

**参考（桁の対応）**: 本文の「教育効果GDP+0.3%」に対し、有効労働経路は 2055年に労働の+0.31%（約17万人）×労働弾性0.65＝GDP約+0.2%を出す。つまり本文の水準効果の約3分の2はすでに労働経路で入っている（要確認）。H接続を追加すると二重計上になりうる。

## 3. 施策本文と実装の対応（項目3）

`Results/Policy_Text_Implementation_Map.csv`（19行、引用はすべて固定 Commit `cd7034983` の `policies/*.md` と一致、検証済み）。要約:

| 経路 | F | N3 | SQ |
|---|---|---|---|
| 投資→資本蓄積→供給項 | **部分**（政策K 2055年 19.8、supply 1.85＝GDPの0.34%。設備投資税制と内部留保放出が起点） | **部分**（政策K 8.1、supply 0.75。企業の追加投資 +1.35、企業内の未投資 −19.6 が積み上がる） | 未接続（K=0。本文の条件概要に「投資促進+0.3-0.5%/年」の記載があるが実装なし。意味は Owner 判断） |
| 教育→H→供給 | **未接続**（H=0） | 未接続 | 本文・実装とも支出なし（整合） |
| 人的資本→生産性 | **部分**（訓練・就学の熟練→有効労働 +0.31%、TFPではなく労働量換算、ラグあり） | 未接続 | — |
| 教育の水準効果（+0.3%・賃金+0.2%） | 未接続（`EDUCATION_LEVEL` モード OFF。代替の労働経路が約+0.2%） | — | — |
| 成長率加算（消費刺激・投資促進） | 未接続（`FINITE_FLOW_HYPOTHESIS` OFF。資源フローへ読み替え済み） | 未接続（`finite=0`） | — |
| 生産性（TFP）・技術 | **なし**（`nonlabor_factor` は全施策共通） | なし | なし |
| 制度改革 | なし（デジタル化・簡素化の生産性効果なし） | なし（スマート・シュリンクも未実装） | 本文は「制度改革パッケージではない」（整合） |
| 雇用・外国人材の労働 | 別系統（外国人材は別調査） | 未接続（`n3_effective_labor_delta` は計算されるが労働に入らない。外国人5%は数量効果なし） | — |
| 医療→健康労働 | F の医療モジュールが有効労働に加算（有効） | 未接続（`medical_health_labor_new_core_connection=False`） | — |

留意: 「未接続」は M20 の動的段／BASE_REPLAY の実装での判定で、政策の効果が 0 という意味ではない。F の損税の再投入は別モジュールで、M20 動的段の供給項に入る経路を確認できなかった（診断列の範囲）。

## 4. 最小限の改善候補（項目4：具体的なコード箇所・変数・式・入力）

すべて**既定値で M20 とバイト同一**になる設計（入力が 0／1／未設定のとき）。実装はしていない（診断実行のみ）。「Resolved」＝`handoff/chatgpt-statusquo-common-macro-limited-diagnostic-20261123/Resolved_Common_Runtime_BASE_REPLAY.py.txt`。

| # | 区分 | 箇所 | 変更（式） | 必要な入力 | 備考・二重計上 |
|---|---|---|---|---|---|
| C1 | 前提変更（既存モード活用） | Resolved l.254, 277（`growth_hypothesis_mode='EDUCATION_LEVEL'`） | `education_level = e_t·coreY·phase`、`e_t = max(0, 0.003 − 0.65·education_effective_labor_added_t/labor_t)`（本文の+0.3%から、すでに労働経路が出している分を引いた残差） | `education_level_effect`（時系列）、`education_wage_level_effect=0.002` | 教育効果を水準で数える場合の排他規則。`education_level` は `desired` と `capacity` の両方に入る（l.260-261） |
| C2 | 実装追加（小） | Resolved l.274（H更新）、Fの教育取り込み（`f-education-20261121/Model.py` l.136-144 のパッチ） | `H=(1−dec)·H + education_nom/coreD + h_share·z['net_additional_education_spend_trn']/coreD` | `h_share`（0〜1、既定0）、`education_yield`・`education_decay` の較正 | 診断済み（§2）。`h_share>0` のとき `education_effective_labor_added` を同じ割合だけ減らす等の排他が要る |
| C3 | 実装追加（中） | Resolved l.198 `nonlabor_factor*=1+p['base_growth']-risk` | `…+p['policy_tfp_pp'][i]`（施策別時系列、既定0） | `policy_tfp_pp`（F: 投資促進・教育、N3: 投資促進 等）。本文の幅（+0.3〜0.5%/年等）は**数値の出所と実装解釈の区別が要る**（Owner 判断。AIが採用しない） | 設定値は「本文の効果 − 既にモデルが出している分」の残差とし、合計が本文幅を超えない規則を置く。本文の +0.3〜0.5%/年を28年累積すると水準で +9〜15%、現行の資本経路は +0.34%（約1/25〜1/40）で、乖離の大きさを先に確認する |
| C4 | 実装追加（小・N3） | `N3_Components.py` l.36（`income=…*uplift`）と `Resolved_Instrumented_Runtime.py.txt` l.64（賃金） | `income = x['income_yen']*idx*uplift*real_index[i]`、`wage = wage0*(d/coreD0)*real_index[i]*…` | `real_index[i]`（既定1.0）。M20 を不変にするには `SQ coreY(経路)/SQ coreY(M20基準)`。1人当たり生産性への連動は M20 の値を変える（別判断） | 診断実行で確認（§1）。`Config/Config.json` に指数の値 |
| C5 | 実装追加（出力のみ） | Resolved l.288 付近の `r.update(...)` | 列追加: `supply_side_core=coreY−coreY_SQ`、`supply_absorbed=capacity_absorption·(supply−supply_SQ)`、`headroom=capacity−desired`、`potential=coreY(1+slack)+supply+education_level`、`demand_C=C−C_SQ`、`demand_I=I−I_SQ`、`demand_other=残差` | なし | 既存の出力列から再構成できることを確認（§5、`Supply_Demand_Decomposition.csv`） |
| C6 | 較正（既存パラメータ） | l.253, 260-261 | `capacity_absorption`（0.5）、`capital_yield`（0.10）、`education_yield`（0.06）、`education_decay`（0.03）、`slack`（0.02）の感度掃引 | 出典のある値、または Owner 承認の感度幅 | `slack` は §5。吸収率 1.0 にすると F の supply 効果は +0.92 trn（2055年、解析値）増える |
| C7 | 実装追加（診断） | l.260-261 | 「供給拘束ストレス」ケース: `slack` を引き下げる／`capacity_absorption=1` と併用 | `slack` の掃引値 | 拘束するときだけ供給側効果が顕在化する。§5 に結果 |

優先度の提案（Work の実装順の目安）: ①C5（出力、リスク最小）→ C4（N3の基盤の連動、診断で効果確認済み）→ C1／C2（排他規則を決めて教育経路を1つに）→ C3（Owner の解釈判断後）。C6・C7 は並走の感度として。

## 5. 需要側効果と供給側効果の分離（`Results/Supply_Demand_Decomposition.csv`、`Slack_Diagnostic.csv`）

**既存列だけで分離できる**。F−SQ（2055年）＝供給側（コア労働経路 `coreY−coreY_SQ`＋吸収後の供給項 `0.5×Δsupply`）＋需要側（`ΔC`＋`ΔI`）＋その他。

| 条件・経路 | F−SQ | 供給側 コア労働 | 供給吸収 | 需要 C | 需要 I | その他 |
|---|---|---|---|---|---|---|
| A 基準 | 11.31 | 2.35 | 0.92 | 6.10 | 1.32 | 0.62 |
| A −0.5% | 7.95 | 1.52 | 0.80 | 3.97 | 1.05 | 0.61 |
| C 基準 | 13.88 | 2.99 | 1.02 | 7.74 | 1.52 | 0.62 |
| C −0.5% | 9.68 | 1.94 | 0.88 | 5.05 | 1.19 | 0.62 |

F の効果の約 3 割（A基準で 29%）が供給側、約 7 割が需要側。**供給側のうち労働経路（コア）は経済規模に比例して縮み、需要の C・I も縮む**。N3 は供給側（コア）が 0、供給吸収 +0.9〜1.5、需要 C が −47〜−49。N3 の「供給側」は事実上なく、需要側の差だけが見える。

**供給上限が効く条件（`slack` 掃引、基準経路）**:

| 施策 | slack | 拘束年数 A／C | 未充足需要合計 A／C | 2055年GDP（slack0.02比）A／C |
|---|---|---|---|---|
| F | 0.02 | 0／0 | 0／0 | 0／0 |
| F | 0.01 | 21／21 | 47.5／51.6 | −1.80／−2.10 |
| F | 0.005 | 27／27 | 110.6／125.2 | −4.46／−5.48 |
| F | 0.0 | 29／29 | 182.7／209.1 | −7.12／−8.86 |
| N3 | 0.02〜0.005 | 0／0 | 0／0 | 0／0 |
| N3 | 0.0 | 3／3（未充足の最大 1.1e-4 trn、実質0） | 0.0003／0.0003 | 0／0 |

F の最小余裕は 0.45%（2038年頃）なので、**`slack` が約1.5%を下回ると拘束が現れる**。拘束すると、供給側（吸収後の供給項）が需要側の超過を受け止められず、F の効果は縮む（供給側の効果が顕在化する局面）。N3 は需要が SQ より約45 trn 低いため `slack=0` でも拘束しない。現行の `slack=2%` は、需要側の政策効果を切り詰めない設定で、供給側の評価能力を隠している。評価能力を上げる最小の手当ては、C5（分解出力）と C7（`slack` 掃引ケースの並走）である。

## 6. 検証・限界

- 検証（`Verification.json`、22項目 PASS／`Policy_Map_Quote_Checks.json`、19引用 PASS）: N3差の恒等式（240行、残差<1e-9）、N3 コア差0、診断の既定値が前回結果と一致（所得連動 AS_IS 8/8 経路、BASE で指数1と同一 2/2、H share=0 の再現 4/4、slack=0.02 の再現 4/4）、F分解の残差、政策本文の引用の逐語一致。
- 限定計算はすべて診断で、M20固定基準の値は変更していない。診断で動かした入力は `Config/Config.json`。
- 再利用した既存の検証・調査: 11/23 の N3 GDP差の帰属調査（`chatgpt-n3-gdp-gap-causal-attribution-20261123`、中間経路と2×2対照）、前回の感度結果。M20 全体の再検証は行っていない。
- 未検証: 所得連動診断で、`wage`（賃金）を同時に連動させた場合の挙動、C3 の設定値の妥当性、教育効果を水準・労働・Hのどれで数えるか、N3 以外の施策（N・F3・R4）、財政・債務・償還（要求外）。
- 「未接続」は M20 動的段／BASE_REPLAY の実装での判定。全国較正（課税基盤・所得源泉・MPC）は未了で、N3 の消費差の大きさを政策そのものの確定損失とは読まない。

## 7. 成果物

`Report.md`／`Code/`（`Runtime_Sens.py`・`Sens_Run.py`・`N3_Income_Index_Diag.py`・`H_Share_Diag.py`・`Slack_Diag.py`・`Audit_Analyze.py`・`Policy_Map.py`）／`Config/Config.json`／`Results/`（`N3_Gap_Anatomy.csv`、`N3_Income_Index_Diagnostic.csv`、`H_Share_Diagnostic.csv`、`Slack_Diagnostic.csv`、`Supply_Demand_Decomposition.csv`、`Policy_Text_Implementation_Map.csv`、`Policy_Map_Quote_Checks.json`）／`Verification.json`／`Manifest.json`。再実行は `Code/` 先頭の usage を参照（`Runtime_Sens.py` は `Sens_Run.py` と同じフォルダに置く）。
