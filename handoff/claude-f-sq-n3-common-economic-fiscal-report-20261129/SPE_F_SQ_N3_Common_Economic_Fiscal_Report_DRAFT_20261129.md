# SPE｜F・SQ・N3 共通経済財政基盤 比較レポート（DRAFT 2026-11-29）

**区分**: 開発実務上の現在地確認用レポート。予測・因果・政策推奨・採用値ではない。Acceptance・Canonical化・政策変更なし。RP-023／M19–25 HOLD、RP-024 PENDING 維持。
**出所**: 統合比較ランナー最終固定 Commit `235d6e78e4c57d5335a26d8abe0da9429b3462a8` の CSV（Claude 独立検算 PASS_WITH_LIMITATIONS、732項目 FAIL 0。Commit `120e8232…`）。数値はすべて CSV 由来。
**基準**: SQ＝共通ON・共通財政基盤、F＝医療参照再接続後、N3＝BASE_REPLAY・追加G/I OFF。主ケースは条件C（リスクC/P2）。財政は国・地方・社会保障基金の**条件付き**勘定（実際の発行・現金は N/A）。

## 1. 2055年の概観（条件C・一般政府）
| 指標(2055年・条件C・一般政府) | F | SQ | N3 | F−SQ | N3−SQ |
|---|---|---|---|---|---|
| 実質GDP(兆円) | 686.428 | 672.548 | 627.804 | 13.880 | -44.744 |
| 名目GDP(兆円) | 1,322.8 | 1,296.1 | 1,209.9 | 26.7 | -86.2 |
| 所得税 | 77.48 | 76.20 | 166.17 | 1.28 | 89.97 |
| 消費税 | 42.23 | 72.19 | 130.98 | -29.97 | 58.79 |
| 法人税 | 81.90 | 80.33 | 60.09 | 1.57 | -20.25 |
| 社会保険料 | 128.77 | 127.88 | 114.60 | 0.89 | -13.28 |
| 年金 | 124.03 | 124.27 | 90.85 | -0.24 | -33.42 |
| 医療 | 50.75 | 51.67 | 47.72 | -0.92 | -3.95 |
| 一次収支 PB | -58.902 | -21.832 | 146.287 | -37.069 | 168.119 |
| 財政収支 | -59.543 | -22.473 | 145.645 | -37.069 | 168.119 |
| 純利払 | 0.641 | 0.641 | 0.641 | 0.000 | 0.000 |
| 条件付き債務 | 2,110.841 | 1,825.353 | 1,348.664 | 285.488 | -476.689 |
| 条件付き資産 | 754.395 | 754.395 | 754.395 | 0.000 | 0.000 |
| 財源残余(uncovered) | 43.405 | 29.343 | 5.136 | 14.061 | -24.207 |

- F は SQ より実質GDPが高く、PB は低い（損税解消に伴う VAT 減収が主因）。N3 は実質GDPが低く、PB が大幅に高い（税増収・給付抑制）。
- N3 の政策直接の所得課税増収 +108.870 兆円は SQ 所得税の約143%、VAT 増収 +67.554 兆円は SQ VAT の約94%（N3 のマクロ基盤縮小による減収を含めた税収差は所得税 +90.0、VAT +58.8 兆円）。合成世帯による代理推計で、**全国税収として確認されていない**（独立検算で NOT_VERIFIED）。

## 2. 条件別の実質GDPとPB（2055年）
| 2055年(一般政府) | F | SQ | N3 |
|---|---|---|---|
| 実質GDP 条件A | 540.275 | 528.962 | 483.991 |
| 実質GDP 条件C | 686.428 | 672.548 | 627.804 |
| 実質GDP 条件D | 684.711 | 670.867 | 626.112 |
| PB 条件A | -84.024 | -54.967 | 102.066 |
| PB 条件C | -58.902 | -21.832 | 146.287 |
| PB 条件D | -59.193 | -22.218 | 145.786 |

## 3. 主要年の推移（条件C・一般政府、兆円）
| 指標 / 政策 | 2026 | 2030 | 2035 | 2040 | 2045 | 2050 | 2055 |
|---|---|---|---|---|---|---|---|
| 実質GDP F | 580.0 | 586.7 | 614.1 | 637.9 | 654.9 | 658.6 | 686.4 |
| 実質GDP SQ | 580.0 | 581.1 | 604.6 | 625.9 | 642.2 | 645.6 | 672.5 |
| 実質GDP N3 | 580.0 | 573.5 | 565.5 | 579.0 | 592.4 | 598.5 | 627.8 |
| PB F | -11.7 | -24.9 | -41.9 | -46.6 | -52.9 | -59.6 | -58.9 |
| PB SQ | -11.7 | -15.1 | -15.6 | -19.7 | -22.8 | -27.2 | -21.8 |
| PB N3 | -11.7 | 9.7 | 74.8 | 110.0 | 124.0 | 128.6 | 146.3 |
| 財政収支 F | -12.1 | -30.6 | -45.1 | -48.5 | -54.1 | -60.4 | -59.5 |
| 財政収支 SQ | -12.1 | -20.8 | -18.8 | -21.6 | -24.0 | -28.1 | -22.5 |
| 財政収支 N3 | -12.1 | 4.1 | 71.5 | 108.0 | 122.8 | 127.7 | 145.6 |
| 条件付き債務 F | 1,258 | 1,371 | 1,519 | 1,667 | 1,815 | 1,963 | 2,111 |
| 条件付き債務 SQ | 1,258 | 1,364 | 1,486 | 1,587 | 1,678 | 1,760 | 1,825 |
| 条件付き債務 N3 | 1,258 | 1,349 | 1,349 | 1,349 | 1,349 | 1,349 | 1,349 |

## 4. 累計と回復年（条件C・一般政府）
| 累計(2026-55年・条件C・一般政府) | F | SQ | N3 |
|---|---|---|---|
| 実質GDP累計のSQ差 | 298.2 | 0.0 | -1,103.0 |
| PB累計 | -1,295.0 | -598.4 | 2,643.9 |
| PB累計のSQ差 | -696.6 | 0.0 | 3,242.4 |
| 財政収支累計 | -1,363.0 | -666.4 | 2,575.9 |
| 純利払累計 | 68.0 | 68.0 | 68.0 |
| 実質GDP回復年(初出) | 2030 | 2030 | 2039 |
| 実質GDPがSQを上回る初年 | 2027 | N/A | N/A |
| PB黒字化(初年) | N/A | N/A | 2030 |

## 5. PB差の分解（2055年・条件C）
| PB分解(2055年・C・一般政府) | 経済効果(経路差) | 政策直接効果 | 交互作用 | SQ差の合計 |
|---|---|---|---|---|
| F | 5.371 | -42.439 | -0.001 | -37.069 |
| N3 | -28.052 | 196.171 | 0.000 | 168.119 |

定義: 経済効果＝政策マクロ経路のみ−SQ、政策直接効果＝SQ経路に固定した政策フロー−SQ、合計＝政策−SQ。
## 6. 感度
| 感度(2055年・C・一般政府) | real GDP | PB | 条件付き債務 | uncovered |
|---|---|---|---|---|
| F F_HH_FIXED − 主系列 | -0.204 | 0.271 | -0.004 | -0.181 |
| N3 R100_I_FIXED − 主系列 | 18.856 | 2.886 | 421.238 | 0.173 |

- 共通4感度（税弾性1.5、給付賃金連動、FY2023利率、新規信用なし）で、PB・収支の順位が厳密に逆転した組み合わせは 0 件。財源残余（uncovered）では一部の年で逆転（N3 の 2033〜34年、F の 2046〜55年 等）。
- R100_I は償還再配分を投資に仮想充当する感度で、主系列には含まれない。
## 7. 比較可能性（Work 定義）
| 指標 | 状態 | 制約 |
|---|---|---|
| real_gdp | CONDITIONAL | F with existing shared medical reference; current SQ_COMMON_ON; native |
| nominal_gdp | CONDITIONAL | F with existing shared medical reference; current SQ_COMMON_ON; native |
| implicit_gdp_deflator | CONDITIONAL | F with existing shared medical reference; current SQ_COMMON_ON; native |
| population | CONDITIONAL | F with existing shared medical reference; current SQ_COMMON_ON; native |
| effective_labor | CONDITIONAL | F with existing shared medical reference; current SQ_COMMON_ON; native |
| real_gdp_growth | CONDITIONAL | F with existing shared medical reference; current SQ_COMMON_ON; native |
| real_gdp_per_capita | CONDITIONAL | F with existing shared medical reference; current SQ_COMMON_ON; native |
| nominal_gdp_per_capita | CONDITIONAL | F with existing shared medical reference; current SQ_COMMON_ON; native |
| input_inflation | COMPARABLE | Shared model input only; 2026 initialization has no macro transition a |
| applied_real_risk | COMPARABLE | Shared model input only; 2026 initialization has no macro transition a |
| employment_headcount | NOT COMPARABLE | F employment proxy and effective labor differ. N3 common core retains  |
| national_tax | NOT COMPARABLE | SQ diagnostic, F partial tax bridge and N3 scoped tax bases. A calibra |
| national_wages_income | NOT COMPARABLE | F wage transmission, SQ modeled wage proxy and N3 gross tax base use d |
| national_household_cash | NOT COMPARABLE | F macro cash DI and N3 resource DI differ, with in-kind services outsi |
| household_purchasing_power | N/A | F fixed basket and synthetic groups are available. A shared household  |
| national_gini | N/A | F synthetic equivalized Gini and N3 KPI or diagnostic tax cells do not |
| national_government_balance_pb | NOT COMPARABLE | F partial public accounts and N3 conditional central/local closure hav |
| national_bond_issue_interest_debt | N/A | F program subledgers and N3 scenario closure cannot supply common nati |
| policy_fiscal_cost | NOT COMPARABLE | Program-specific payer and transfer boundaries differ. Common classifi |
| investment | NOT COMPARABLE | F policy investment state excludes the comparable replacement-investme |
| household_consumption | NOT COMPARABLE | SQ and F computed household consumption proxies and N3 realized model  |
| fund_stock | NOT COMPARABLE | F insurance relief funding and N3 pension fund have distinct stock bou |
| common_GFS_PB_balance_net_interest | COMPARABLE_NON_ADOPTED | Same model fiscal boundary, distinct from original partial fiscal acco |
| common_GFS_pension_medical_care | COMPARABLE_NON_ADOPTED | Booked fiscal flows only. Household incidence and service outcomes req |
| education | N/A | Comparable common education spending total requires baseline education |
| matched_cash_tax_benefit_purchasing_power | N/A | Common household weights, tax/benefit incidence and fixed basket requi |
| education_and_medical_outcomes | N/A | Common coverage, service volumes, quality and payer boundaries require |
| conditional_stock | CONDITIONAL | Model financial stocks; inter-sector counterpart matrix incomplete |
| actual_cash_and_financing | N/A | Cash/accrual bridge and actual financial transactions required |
| combined_fiscal_sensitivities | N/A | Only four standalone common alternatives were run upstream |

## 8. 読み方の注意
1. 差は各施策の実装範囲・接続・未較正前提の違いを含み、因果順位ではない。
2. N3 の PB 優位と債務減は所得課税・VAT 増収の規模に強く依存し、その全国妥当性は未確認。
3. 条件付き債務・資産・財源残余は閉鎖された会計上の仮定で、実際の国債発行額ではない。
4. 3者とも初期580を下回る年が多い等のマクロ診断は、本レポートでは行っていない。
5. 検算の不一致は0件。表示・定義上の指摘（D1〜D6）は検算報告 Discrepancies.md 参照。
