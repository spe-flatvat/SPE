# 01 経済成長(実質・名目GDP、消費・投資、賃金)

**状態**: DRAFT / 独立検算に基づく比較レポート。正式採用・Acceptance・Finding Close ではない。
**対象**: `9b687e8c56206df5f28eb7eb9b06651f74f46204`(`handoff/chatgpt-common-integrated-runner-20261211/`、Stage_B)。**候補設定**=C4.3 AC01_AC07 / F VAT25%暫定 / REGIME / R2 / 乗数1 / ITERATE / 余剰OFF / 金利0(Settings.json・Run.py L114・Stage_B出力で確認)。
**キー**: `condition / path / risk_case / policy / year`。本分冊の主表は `risk_case=BACKGROUND`(危機なし)。危機の損失は分冊05。
**数値の出所**: `Results/Metrics_Annual.csv`(Stage_B Annual/C5を独立再集計、Aggregate.py)。表は `Code/Report_Tables.py` が生成。

## 1. 要点

- 3つの経路(C NEGATIVE_M05 / C BASE_1PCT / A NEGATIVE_M05)のすべてで、2055年の実質GDPは **F > SQ > N3** の順。この順序は M20 正式固定成果(A、C/P2、D/P2)と一致する(分冊08)。
- 差の大きさは経路で変わる。F−SQ は +4.7〜+15.3兆円(+1.2〜+2.4%)、N3−SQ は −27.8〜−42.6兆円(−6.7〜−8.3%)(下表)。
- 経路そのもの(NEGATIVE_M05 か BASE_1PCT か)による水準差のほうが、政策間の差よりずっと大きい。2055年のSQ実質GDPは C BASE_1PCT 633兆円、C NEGATIVE_M05 441兆円、A NEGATIVE_M05 378兆円。政策比較は同じ経路の中でのみ読む。
- Fの上振れは、C NEGATIVE_M05 と A NEGATIVE_M05 では供給側の上限(潜在GDP)に当たる年がある(Fは21年・22年の供給拘束、累積未充足需要 42.6兆円・202.1兆円。分冊03)。需要増がそのまま実質GDPになっているわけではない。C BASE_1PCT では供給拘束 0。
- N3 は実質GDPが低く、消費の対GDP比も低い(2055年 C NEGATIVE_M05: 56.2% 対 SQ 60.5%)。一方で総投資の対GDP比は高い(15.2% 対 13.5%)。分母(GDP)が小さいことの影響を含む。

## 2. 実質・名目GDPの水準(BACKGROUND、候補設定)

{{T_growth_levels}}

単位: 兆円(実質は実質、名目は名目)。F−SQ(%)・N3−SQ(%)は同年SQ比。

![F01](../Figures/F01_real_gdp_background.svg)

![F02](../Figures/F02_policy_diff_vs_sq_2055.svg)

## 3. 2026–2055 平均成長率

{{T_growth_cagr}}

CAGR=(2055値/2026値)^(1/29)−1。2026年の実質GDPは3政策で同値(580兆円、M20とも一致)。NEGATIVE_M05 経路は上表のとおり実質CAGRがマイナスの経路であり、政策差はその縮小速度の差として現れる。

## 4. 2055年の構成と賃金(BACKGROUND)

{{T_growth_2055_components}}

- 総投資は **比較可能な定義**に揃えた値。Fの `investment_real_trn` はStage_B出力ではSQ比の増分(C5 `demand_I` と厳密一致)であり、N3は総額である。そのためFの総投資は「SQ総投資+F列」で再構成した(Verify V06d、元値は `investment_real_trn_raw`)。この定義差を揃えずに F−SQ の投資を読むと誤る。
- 実質賃金proxyは出力の `real_wage_proxy_man`。賃金中央値・賃金分布ではない(出力になし、N/A)。
- 「累計実質GDP差」は2026–2055の各年差の単純合計(実質、割引なし)。

## 5. 読み方の注意

- 2055年の水準比較は経路依存。危機の影響を含めた損失は分冊05、財政の裏づけは分冊04。
- Fの成長はモデル上、(a) VAT連動の投資増(候補はVAT25%暫定)、(b) 減税・保険料等による家計現金増、(c) 供給制約での頭打ち、の合成として出る。VATの投資への連結率は **較正されていない暫定値**(0%/10%/25%/50%で2055年F実質GDPが 448.26/448.78/449.55/450.84 兆円、分冊03・07)。政策本文に根拠のある数値ではない。
- N3の低成長は、モデル内では家計現金の大幅な減少と消費の低下と整合している(分冊02)。ただし「どの機構がどれだけ寄与したか」の寄与分解はこの出力からは作れない(分解して主張しない)。
- 未収束系列(A NEGATIVE_M05 の F の南海・複合)は危機系列のみ。**BACKGROUND系列は全て収束**。本分冊の数値に未収束値は含まれない。

## 6. 未確認・N/A

- 人口、労働力、就業者数の出力はない(世帯数のみ)。一人当たりGDPは本出力から算出できない。
- 政策本文が示す成長・TFP・制度改革の効果は、F側で未連結(Claude F伝達監査 addec5990)。本出力のFの成長はそれらを含まない。
