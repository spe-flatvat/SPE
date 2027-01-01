# R4要求とEngine v7.0の開発影響

固定基準は [R4本文](https://github.com/spe-flatvat/SPE/blob/bdb363baed96ac89460c617f09e8b5736f8c27fc/policies/Reboot4linesPolicies.md)、[v7.0コード](https://github.com/spe-flatvat/SPE/tree/d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74/engine/m24_v7_candidate)、[M-25a依頼](https://github.com/spe-flatvat/SPE/blob/fd65b7b1084c3059595086bd203d22d1a154e8c0/handoff/chatgpt-m25a-claude-request-20270101/Request.md)。表のコードパスは固定版の engine/m24_v7_candidate/ を起点とし、Pythonは特記以外 Runtime/bank_cb/ 配下。再利用可は候補となる対応機構を確認した意味で、R4での実行・較正は未検証。

| 政策要求と出典 | v7.0の対応・実装判定 | M-25影響と最小対応 |
| --- | --- | --- |
| §3第1柱・§7。2041年14%、2043年12%、2045年10%。最終年の広基化、金融のみ非課税、軽減税率廃止、損税実質解消 | **再利用可・要拡張**。tax_policy.py の rate_policy、N3_STEPS、rate_n3 と F の broaden_share_f に年次・品目別の先例。POLICIES はSQ/F/N3。ImportTax.py に輸入課税の経路、FBaseInput.py／FBroadening.py にFの入力・広基化機構。R4率・金融例外・損税効果は未接続。 | **今すぐ考慮**。共通税制に触れる際、年・品目・政策の次元を保持する。R4固有の分類・控除・移行率はv8の経路設計で接続。 |
| §3第1柱・§6。20/30/40%の税体系、所得連動軽減、配当性向60%以上と設備・人材投資を条件とする法人優遇、留保の活用 | **再利用可・要拡張**。n3_tax.py の所得分類、CorporateTax.py の effective_rate/profile、AgentYear.py の InvestmentResponse.target 接続。R4の対象、条件同時成立、実効16%のルールは未接続。 | **v7.5内で後続対応可能**。投資・配当・賃金・課税ベースを追跡できる形を維持。優遇の正式パラメータ設定はR4の政策確定後。 |
| §3第2柱。半官営加入選択、医療自己負担約4割、所得連動減免、現物、自治体共済、受給柔軟化 | **再利用可・要拡張**。NativeSSPolicy.py の設定・年齢、AgentYear.py のNativeSSFinance／NativeSSBasis／NativeSSCompare接続、NativePension.py、MedicalLink.py。R4の任意性、共済単位・給付契約は未接続。 | **v7.5内で後続対応可能**。共通の家計負担・制度間移転を追う改修が行われる場合、保険料・公費・自己負担・現物を分けて保持。R4設定はv8で接続。 |
| §2・§3第3/4柱・§4。所得・賃金中央値、ジニ、エンゲル係数、非正規率。教育、人材、就業、地域支援 | **要拡張・判断不能**。NativeHousehold.py の consumption/current_cash と HouseholdPrice.py に消費・購買力経路。可処分所得や消費の集計経路から、政策定義どおりの分布指標・地域効果まで得られることは確認できない。 | **v7.5内で後続対応可能／証拠不足**。家計行動を修正する工程で分布系列に必要な粒度と出典を判断。地域・人材施策の係数や代理指標をこの調査で設定しない。 |
| §3第1/3柱・§6。投資・労働支援による企業・家計の資金需要変化 | **再利用可**。AgentYear.py の credit_request_hh／credit_request_nfc は資金不足に基づき、NativeCredit.py evaluate が需要を信用評価に渡す。企業側には資金需要別の分岐がある。貸出承認・実行と区別できる観測点がある。R4の新規融資割当を求める条文は本文に確認できない。 | **M-25aへの直接影響なし**。SQ/F/N3のゼロの原因を当該経路で検証できる。**共通設計は今すぐ考慮**し、変更する場合も申請・承認・実行・借換・返済を識別可能に保つ。R4を理由とする需要・与信の強制は不要。 |
| §2・§5/6。財政持続性・税収/GDP・財源制約、歳出効率化 | **再利用可・要拡張**。NativeGov.py cap_issue/clear、NativeGovernmentFunds.py と AgentYear.py の国債・現金経路。R4の歳出効率化や財源確保の定量効果は未接続。 | **今すぐ考慮**。共通財政・決済を変更する際に、財源と未払・残高の連続性及び税収指標の分子・分母を識別する。R4歳出効果はv8で条件定義後。 |
| §4・§10。外部ショックを観測し、特例として発動を検討 | **再利用可・未接続**。NativeRisk.py settings/options と AgentYear.py の既存ショック・復興経路。NativeExternal.py settle、NativeTrade.py settle に対外・取引決済経路。R4固有の外貨・銀行制度の追加要求は本文で確認できない。 | **対外・銀行の共通機構への固有影響なし**。既存ショックの系列・時点を維持。審議特例の認定・承認はv8。現行v7.0の外貨有限残高が未較正などの既存制約は [Integration.md](https://github.com/spe-flatvat/SPE/blob/d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74/engine/m24_v7_candidate/Integration.md) を参照。 |
| §4/5/7。2040年審議、複数クラスター、出口・ヒステリシス、N3→R4→C3候補 | **未接続**。run.sh → config/Representative.txt はケース単位でSQ/F/N3を起動。tax_policy.pyのN3増税前確認は同政策内に限定。政策間分岐、議決記録、出口遷移、対等比較を一体で実行するR4配線は確認されない。 | **v8へ延期可能**。直近5年観測と承認・有効年を切り分け、分岐時にN3の残高・既発生ショックを継承する設計を確認する。現行v7.5で分岐オーケストレーターを先行実装する依存はなし。 |

## M-25aの接点

直接調査すべきコード上の接点は AgentYear.py の家計・企業の不足額から NativeCredit.py の評価に渡す箇所。最小対応は、既存の固定6ケースで経路と出力の意味を対応付けるというM-25aの現行依頼内に収まる。旧M19のfixture、R4指標・税率・発動裁定、RP-023発効は入力になっていない。後続で信用入力を改修する場合は、政策名に条件を固定すると将来の枝で同じメカニズムを使えなくなるため、当該需要や制約を表す入力に基づく実装を候補とする。調査は静的な対応付けであり、ゼロの原因や修正要否の判定はM-25aの実証範囲。
