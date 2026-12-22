# SPE｜共通実質GDP形成・財政構造依存性・N3固有伝達経路の限定原因解析（Claude）

作成 2026-12-22 JST。DRAFT／LIMITED ANALYSIS。依頼書 `8d5b2c62655a11ee837ae33e463bcb8c7295bb06`（固定）、最新Work `b51ac447e15cbb99a181ce21aaf71050e6af3873`、先行Claude `954b672014f19d3817e0ce90e3557cfd19d8fbae`。
**ネイティブ再実行0件・83系列の再計算0件・モデル本体変更0件・係数変更0件。** 固定出力（Annual／Fiscal_Annual／Effects_2055）と固定コードの読解・再集計のみ。Acceptance、Finding Close、DecisionLog、Freeze、main反映、HOLD解除、政策順位付け・採用はしていない。公開可否・政策採用はOwner判断。

## 1. 結論

1. **実質GDPの決定式（実コード）。** `capacity = 580 × 技術 × 攪乱 × ((K−損傷)/K0)^0.35 × 労働指数^0.65`（`Growth.py` l.38-40）。年内固定点の目標は `real_gdp = min(capacity, 潜在需要/デフレータ)`（`AgentYear.py` l.345 `target=[min(cap,latent/d),…]`）。資本は `K_close = K_open − 0.0779×K_open − 損傷 + 実現形成 + 修復`、実現形成は `(家計住宅投資+I_firm+I_gg+I_npish)/d`（同 l.380）。K0=2.8388×580、減耗率0.0779は固定 `Native_Entry.py`（B12-14）が実行時に`Growth.py`へパッチする値で、Work出力と1e-9以内で一致（C05〜C07）。
2. **FR・BI（R1/R2）計24系列は全30年が供給拘束。** `real_gdp=capacity`（最大差4.5×10⁻¹³、C03）。需要拘束の年は0。**ただし `desired_real`・`branch`・`supply_slack` は未記録のため、需要が供給をどれだけ上回るか（余裕）は識別不能（None）**（C15）。「需要が拘束しない」ことは `real_gdp=capacity` から確認できるが、余裕の大きさは出力から出せない。
3. **労働（人口×技能）はSQ・F・N3・N3_BOTHで完全に共通。** 供給能力から逆算した労働×技能の差は最大3.3×10⁻¹⁶（24系列、C08）。**N3の労働・年金移行は、このモデルの実質GDPには経路として存在しない。**
4. **SQ／F／N3の実質GDP差の100%は資本ストック項。** 対数差の資本項寄与率=1.000（他項は<2×10⁻¹⁵）。資本差は実現形成の差の累積で再構成でき（残差<10⁻⁹、C10）、形成差のうち企業投資分が主、残りは住宅・公共・NPISH投資。**財政変数が実質GDPに入る経路は「家計・企業の資金→企業投資（実現形成）→資本→供給能力」の一本のみ**。`Growth.py` 全体に財政語（tax/pb/debt/gg/uncovered/bond等）は0件（C13）。旧モデルの直接補正・政策固有のGDP補正・財政変数による条件分岐は、固定コード範囲で確認されない（`Results/Absence_Evidence.csv`、`Code_Trace.csv`の35行）。
5. **差の大きさ（同一固定条件・ANCHOR、2055年、対SQ）：** F **+0.94**、N3 **−1.81**、N3_BOTH **−3.84**兆円（SQ 443.95＝2026年580から対数−0.2673：技術−0.1454、労働−0.1405、資本+0.0186）。BS条件は F +0.69、N3 −1.81、N3_BOTH −4.10。0.1%超の乖離は2038〜2040年から現れ、差は2055年まで拡大（最大年=2053/2055）。年変化の最大でも0.05〜0.11%で、不連続・危機反転・需要拘束への切替はFR/BIの範囲に存在しない。
6. **Fの仮説検定：「Fは債務増加以外の悪影響を持たない」は反証された**（ANCHOR・BS両方）。債務は+123.8兆円（2055年）だが、債務増加の外側で家計現金消費 −4.85、家計可処分所得 −3.27、税収 −7.39、PB −4.61、未充足資金 +4.43兆円（いずれも名目、累計も同方向）。一方で企業投資 +1.37、資本 +10.6、実質GDP +0.94。**実質GDPは供給拘束のため、家計側の悪化を捕捉しない。** 税収・PBはFの減税側の直接効果で、債務増加と一体の部分が含まれる。家計消費・可処分所得の低下の原因は本件で追跡していない。
7. **N3は同じ軸で逆の符号が混在**（2055年 対SQ）：実質GDP −1.81、資本 −20.1、企業投資 −3.0に対し、PB +11.8、債務 −97.4、未充足資金 −9.5、税収 +17.6、家計現金消費 +10.3、可処分所得 +7.5兆円。**債務の減少を財政改善と読まない**：債務橋渡しの候補式の残差が最大4.4（N3）〜25.1（N3_BOTH）あり未識別（None扱い、埋めない）。N3_BOTHは家計可処分所得 −73.7、現金消費 −17.3、資本 −42.6と、家計・民間側の悪化が大きい。
8. **N3の「顕著な変動」はFR/BIにはなく、レガシー条件（N3_COEXIST、CF2）にある。** N3_COEXIST（比較系列N3_PERSONAL）は21年が需要拘束、最低稼働率0.8825（2048年）、2050年の対比較差 −31.7兆円のうち供給側 −5.3、需要側 −26.7、交互作用 +0.3（`Legacy_Demand_Constraint_Decomposition.csv`）。CF2_50は9年・0.971、CF2_75は14年・0.942。**旧条件と最新条件（ANCHOR/BS）は混ぜていない**（比較系列・条件が異なる）。この3系列でも労働比は1.0。需要拘束の発生原因は本件で追跡していない。
9. **R1/R2の差の混在（確認）。** Work自身が注記するとおり、R1・R2の対固定OFF差は「決済区分修正＋金利変更」の合算、R2対R1だけが決済区分同一。2055年SQ(ANCHOR)の実質GDP：R1−OFF −0.049、R2−R1 −0.154、R2−OFF −0.202。債務：R1−OFF +33.4、R2−R1 −26.4（符号が逆）。**決済区分のみの効果は出力から分離できない。** 次Workの最小案R0（金利据置・決済区分修正のみ）を§6に示す。
10. **構造改善の候補。** 実質GDP・係数を変える改善は提案しない（原因は欠陥ではなく仕様。係数変更の根拠なし）。**出力のみの追加**として、FR系列に `desired_real`／`branch`／`supply_slack` を記録することを提案（モデル本体・GDPは不変）。純関数 `demand_margin`・`binding_branch`（`Code/gdp_dep.py`）と41件の手計算試験を用意した。

## 2. 実コード逆追跡（`Results/Code_Trace.csv`、固定SHA付き）

| 要素 | 実装 | 場所 | 財政変数 |
|---|---|---|---|
| 供給能力 | 580×技術×攪乱×((K−損傷)/K0)^0.35×労働指数^0.65 | `Growth.py` l.38-40（`rp024-b10-3…`、Work b51ac447に含有） | なし（0語） |
| 技術 | 年率−0.5%の外生成長、全政策共通（`assert opts["b10_technology_growth"]==-.005`） | `Growth.py` l.29、`AgentYear.py` l.216 | なし |
| 労働 | `demo.loc[year,"L_used"]`（人口統計由来・政策非依存）。技能係数は弱需要の持続で最大0.5%減（`DemandProduction`） | `AgentYear.py` l.277、`Growth.py` l.88 | 技能係数のみ需給弱さ経由。出力では全政策同一 |
| 資本 | K_close=K−減耗−損傷+実現形成+修復 | `Growth.py` l.52、`AgentYear.py` l.380-386 | 実現形成が唯一の入口 |
| 実質需要・稼働率 | `target=[min(cap,latent/d),…]`、潜在需要=支出側GDP＋未実現分、減衰0.35の固定点（最大400回） | `AgentYear.py` l.345、l.371、l.371 | 需要は家計・企業・政府の支出経由 |
| 価格 | デフレータ`d`は年内固定点で整合（`price_identity_residual`）。実質値は`/d` | `AgentYear.py` l.360 | 価格→実質化のみ |
| 翌年状態 | `opening.close(caprow,…)` が資本・前年産出を更新。K_close[t]=K_open[t+1]（残差0） | `AgentYear.py` l.386、`Growth.py` l.61-62 | — |
| 投資価格 | `realised(nominal_formation, opening.capital, dep, investment_quote)` | `AgentYear.patch`（investment-price） | 名目→実質変換のみ |

存在しない経路（証拠）：(a) 財政変数→供給能力の直接項、(b) 政策固有のGDP補正、(c) 旧モデルのコア直接補正、(d) 財政条件による分岐。根拠：`Growth.py` 全体の財政語0件、供給能力式3行に0件、`AgentYear.py` の`cap`使用箇所は`min(cap,…)`と減耗計算のみ（`Code_Trace.csv`）。**範囲の限界：** 解析対象の`AgentYear.py`は固定Work内の`chatgpt-fiscal-agent-native-integration-20261220`版と`AgentYear.patch`群の読解で、Workが実行時に適用する全パッチの合成結果そのものではない。

## 3. 年次差の分解（`Pair_Decomposition_Annual.csv`、`Key_Years.csv`）
対数差＝0.35·Δln K＋0.65·Δln(労働×技能)＋需要項。労働項は全ペア全年で<3×10⁻¹⁶、その他（需要）項は<2×10⁻¹⁵。水準分解（供給／需要／交互作用）の需要・交互作用も0。**未説明残差：資本差の再構成誤差<10⁻⁹。** 資本寄与の符号：SQの2055年は+0.0186（資本はSQで2045年頃まで増加し、以後は減少に転じる）。B12-1（旧C条件、資本が縮小要因）とは符号が逆で、**旧条件と最新条件の差は混ぜていない**。

| 2055年・対SQ（ANCHOR） | ΔY | ΔK | 0.1%超の初年 | 最大|Δln Y|年 |
|---|---:|---:|---:|---:|
| F | +0.94 | +10.6 | 2038 | 2053 |
| N3 | −1.81 | −20.1 | 2039 | 2055 |
| N3_BOTH | −3.84 | −42.6 | 2040 | 2055 |
| N3_BOTH対N3 | −2.04 | −22.5 | 2047 | 2055 |

形成差の内訳（`Formation_Difference_Annual.csv`）：Fは2045年に形成差+3.83のうち企業投資+4.99、その他−1.17。N3_BOTHは企業投資が2045年+5.6と上振れする一方、その他（住宅・公共・NPISH）が−6.8で相殺し、形成差は負。**差の方向は企業投資と非企業投資で逆に動く年がある**（原因未追跡）。

## 4. 財政橋渡し・SQ/F評価（`Fiscal_Bridge_Annual.csv`、`Pair_Metric_Differences.csv`）
- 税基盤：`nominal_tax`のうち識別済み現金（`gov_identified_*_tax_cash`）との差を別列で保持。未払税は列が空のため**未識別（None）**、0扱いしない。
- 債務橋渡し：Δ債務 ≈ −PB − 未充足資金 + 支払利息 − 受取利息（候補式、**恒等式と主張しない**）。残差はSQ 最大3.2、F 2.7、N3 4.4、N3_BOTH 25.1（`Debt_Bridge_Memo.csv`）。**残差は埋めない。**
- 評価軸別の整理は `Policy_Evaluation_Basis.csv`（計算事実／政策評価上の示唆／モデル制約／状態）に出力。Fの差が小さいことは「無害・持続可能」を意味しない。Fの財政的成立・N3の優劣は前提にしていない。

| 軸（2055年、ANCHOR） | F対SQ | N3対SQ | N3_BOTH対SQ | 状態 |
|---|---|---|---|---|
| 成長（実質GDP） | +0.94 | −1.81 | −3.84 | 確認済み（同一固定条件、供給拘束） |
| 財政持続性（PB／債務／未充足） | −4.6／+123.8／+4.4 | +11.8／−97.4／−9.5 | +68.5／−417.5／−47.4 | 条件付き（債務橋渡し残差あり） |
| 生活水準（名目、可処分所得／現金消費） | −3.3／−4.9 | +7.5／+10.3 | −73.7／−17.3 | 条件付き（名目のみ、実質家計系列なし） |
| 民間経済（企業投資／資本） | +1.4／+10.6 | −3.0／−20.1 | −4.9／−42.6 | 確認済み |
| 危機耐性 | — | — | — | 未評価（FR/BIに危機系列なし） |
| 制度移行 | 労働共通 | 労働共通 | 労働共通 | モデル制約（GDPに現れない） |

## 5. 同一性・数値検証（`Results/Checks.csv`）
PASS 15／INFO 5／FAIL 0。主な検証：入力10/10が固定blobと実バイト一致、手計算試験41/41、real_gdp=capacity、資本遷移・連結・減耗の残差、労働共通、対数・水準分解、Effects_2055の96セル再現（差0）、`analyze.py`再実行のバイト同一。許容は事前宣言（1e-9／1e-12）、緩めていない。

## 6. 次Workへの最小提案（実行しない）
- **R0**：貸出・預金金利は固定OFFのまま、決済区分修正のみ。SQ・F・N3・N3_BOTH×ANCHOR＝4系列（BS条件は任意で+4）。R1−R0＝金利効果、R0−OFF＝決済区分効果。R0の結果で本件§1-9の混在を分離できる。固定出力同士の算術差は内生因果ではない。
- **出力追加のみ**：FR/BI系列で `desired_real`・`branch`・`supply_slack` を記録（GDPは不変）。これにより需要余裕が識別され、家計・企業側の悪化がどこで実質GDPに影響し得るかを後続で評価できる。
- GDP式・係数・技術成長・弾性の変更は提案しない。

## 7. 初期不合格・訂正の開示
1. 初期の資本パラメータを旧B10の `K0=3×580`、減耗5%と仮定したところ、Work出力の資本遷移が合わず（残差48.9）。実際の `Native_Entry.py` パッチ値（2.8388×580、0.0779）に訂正。結果として残差0。
2. 初期の債務橋渡しは受取利息・未充足資金を欠き残差が大きかった（最大119）。候補式を改め残差を開示（恒等式とは主張しない）。
3. 出力の`branch`が空であることを「需要が拘束しない」と読み替えない（`real_gdp=capacity`で別途確認）。

## 7b. 実施規模・所要時間
生成物33ファイル（Manifest・SHA256SUMS除く）、試験41（自己検証）、検証20（PASS 15／INFO 5／FAIL 0、いずれも自己検証。独立検算は未実施）、入力10/10一致。解析の実行約1秒、作業全体の所要は約11分（19:58〜20:09 JST）。取得経路：`git fetch --no-tags https://github.com/spe-flatvat/SPE <固定SHA>`。

## 8. 未実施・限界
旧条件系列の再実行、実バイト以外の依存の完全な再現、N3労働・年金の内部機構の個別検証（モデル上GDPに入らないことのみ確認）、家計消費低下の原因追跡、需要拘束の発生原因（COEXIST/CF2）、危機系列の比較、実質家計系列の作成は未実施。実験HTMLの実ブラウザ検証も本件の対象外。

## 9. 成果物
`Code/`（common、gdp_dep、analyze、checks、tests、check_inputs）、`Data/Input_Sources.csv`、`Results/`（GDP_Dependency_Annual、Pair_Decomposition_Annual、Formation_Difference_Annual、Fiscal_Bridge_Annual、Fiscal_Levels_FR、Pair_Metric_Differences、F_Hypothesis_Test、F_Hypothesis_Verdict、Policy_Evaluation_Basis、R1_R2_Confounding_2055、Effects_Consistency、Key_Years、Identities、Labor_Common_Check、Demand_Margin_Ledger、Debt_Bridge_Memo、Legacy_Condition_Series_Summary、Legacy_Demand_Constraint_Decomposition、Code_Trace、Absence_Evidence、Checks）、`Logs/`、`Interface.md`、`Reproduce.md`、`Manifest.csv`、`SHA256SUMS.txt`。ZIPなし。
