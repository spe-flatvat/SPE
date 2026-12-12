SPE RP-024｜Gemini独立査読報告書（4パート統合版）
* 対象リポジトリ基準Commit: 5296e3b7f52c72aa3777e8277f6fdc7d9b42c9d4
* 対象フォルダ: マイドライブ/SPE/RP024_Review_20261212/
* 査読実施日: 2026-12-12
* ガバナンス状態: RP-024 PENDING / M19・RP-023 HOLD / M20固定基準維持（本報告は再計算・仕様確定・原本変更を伴わない独立査読である）


________________


第1部：取得範囲・技術的制約・総合所見・主要指摘・Owner判断事項・整合サマリー
1.1 取得範囲・未取得範囲・技術的制約の明示
1. 取得・確認済み範囲（計32件）
   * SHA256SUMS.txt（1件：記載の31パスおよびハッシュ値一覧を確認）
   * Markdown文書（15件：README.md、施策本文、共通・比較文書、個別提言、論考・解説のテキストを取得・確認）
   * HTML文書（15件：public/index.html および public/ 配下14件のHTMLソースを取得・確認）
   * 画像アセット（1件：public/assets/SUZUME_Banner_Spring_C3.webp のファイル存在・サイズ 137,196 bytes・MIMEタイプ image/webp を確認）
2. 技術的制約・未確認範囲
   * 生バイトおよびSHA-256の独自再計算: Google Drive API経由のテキスト抽出機能を用いたため、改行コード等の正規化を伴うテキスト取得となっており、Gemini側での生バイト列の独自ハッシュ計算は実施していない。固定原本の完全性については、OwnerによるTermux＋rcloneを用いた抽出・格納・再取得および31件SHA-256一致・32件実バイト比較の既存確認結果に依拠する。
   * ブラウザ実レンダリング: HTMLソースコードの静的解析（タグ構造・CSS・相対パス・リンク先整合）は実施したが、PC・スマートフォン実機ブラウザ上での視覚的レイアウト崩れや印刷プレビューの目視確認は未実施である。
   * 画像内容の視覚確認: SUZUME_Banner_Spring_C3.webp はバイナリメタデータおよびHTMLからの参照パス一致のみを確認しており、画像内の描画内容や文字の可読性は未確認である。
   * 外部URLの疎通確認: 各文書末尾の参照資料に含まれる外部URL（国税庁、厚労省、内閣府、土木学会、NZ IRD等）のライブ疎通（HTTPステータス確認）は未実施である。
1.2 総合所見
2027年1月1日を目途とする暫定公開候補として、文書群全体の構造・論理整合性・ガバナンス規律は高い水準で整備されている。


特に以下の4点は公開品質として評価できる。


1. 政策思想・制度設計・モデル実装・計算結果の厳格な分離: 「政策目標（意図）」「旧簡易モデルの係数来歴」「現行の共通統合実計算（2026年12月11日固定）の実装範囲と未収束・未評価領域（N/A）」が書き分けられており、計算都合による政策思想の歪曲や、未実装効果の過剰主張が抑止されている。
2. 位置づけの明確化: SQ（基準）、F・N3（主要改革案）、N・C3（極端な方向性を検証するリファレンス／ストレステスト）、R4（構想紹介のみ・計算対象外）の役割分担が整理されている。
3. 共通監視基準の統一: 「税収の対名目GDP比30%（一般政府4税目合計・社会保険料別掲）」および「外国人材GDP比5%」が、機械的な上限や自動トリガーではなく「政策再検討の契機」として定義されている。
4. 公開読者への配慮と免責: 専門的な政策比較から小中学生向けの入口解説（お手伝い券シリーズ）まで階層化されており、比喩の限界（税担保主義が法的担保や国債返済保証を意味しないこと等）も明記されている。


一方で、**公開前に必ず修正すべきHTML変換上の構文バグ（Markdown記法の生残り）**が1箇所、および公開時の読者体験・運用性を高めるための軽微な不整合・改善点が数箇所存在する。
1.3 公開前修正事項（Must Fix）
[FIX-01] HTML変換時のMarkdown強調記法（**）の未変換および閉じタグ不備
* 対象パス: public/docs/essays/TaxCollateral_Otetsudai_Kokusai.html（および変換元または変換スクリプト）
* 該当箇所:
   * 第2節（id="2-先生は借りた証を渡す"）第2段落: 先生は代わりに、いつ、どれだけの券を返すかを書いた**預かり証（借りた証）**を渡します。
   * 第2節 第4段落: 国がお金を借りるために発行する**国債（こくさい）<strong>は、この証に似ています。「お礼の券」にあたるものを</strong>利子（りし）**といいます。
* 理由: 変換元 docs/essays/TaxCollateral_Otetsudai_Kokusai.md の **預かり証（借りた証）** や **国債（こくさい）** が正しく <strong>...</strong> に変換されておらず、アスタリスク（**）がHTML画面上にそのまま露出している。第4段落では <strong> の開始・終了タグが入れ子状に破損しており、ブラウザによっては以降の段落全体が太字表示になるおそれがある。
* 具体的修正案:


<p>先生は代わりに、いつ、どれだけの券を返すかを書いた<strong>預かり証（借りた証）</strong>を渡します。</p>

<p>国がお金を借りるために発行する<strong>国債（こくさい）</strong>は、この証に似ています。「お礼の券」にあたるものを<strong>利子（りし）</strong>といいます。</p>
[FIX-02] HTMLページ間のナビゲーション（トップページへの戻り導線）の欠如
* 対象パス: public/ 配下の全HTML 15件（特に index.html 以外の14件）
* 該当箇所: 全HTML共通の <header>SUZUME PolicyCraft Engine（SPE）</header> および <footer>SUZUME PolicyCraft Engine</footer>
* 理由: CSSには header a{color:#fff} とリンク用スタイルが定義されているにもかかわらず、実際の <header> 内にはテキストのみでトップページ（index.html）へ戻る <a> リンクが設置されていない。
* 具体的修正案:
   * public/index.html: <header><a href="index.html">SUZUME PolicyCraft Engine（SPE）</a></header>
   * public/policies/*.html・public/docs/*.html・public/proposals/*.html: <header><a href="../index.html">SUZUME PolicyCraft Engine（SPE）</a></header>
   * public/docs/essays/*.html: <header><a href="../../index.html">SUZUME PolicyCraft Engine（SPE）</a></header>
1.4 改善提案（推奨・任意）
* [IMP-01] リンク表記と戻り導線の整理: docs/essays/BetweenGrowthAndDiscipline.md および BetweenGrowthAndDiscipline_Compact.md 末尾のリンクにトップへの導線も併記すると移動しやすくなる。
* [IMP-02] N3・C3における「全所得控除廃止」と「消費税引上げ」の負担構造の補足: 基礎控除・給与所得控除の廃止に伴う低〜中所得層への影響と、社会保険料減免・現物給付等の緩衝策との関係を誤解なく読めるよう補足すると親切である。
* [IMP-03] レスポンシブテーブル適用（<div class="table-scroll">）の横展開: StatusQuo.html、FreedomPolicies.html、CommonRiskEvents.html 等の表にも横スクロールラッパーとCSSを共通化するとモバイル閲覧時の可読性が均一になる。
* [IMP-04] Google Drive / Colab を利用したHTML展開・表示・公開準備上の技術的留意点:
   * Colab内表示（検証用途）では、Google Driveマウントまたはリポジトリクローン後に http.server と serve_kernel_port_as_iframe() / serve_kernel_port_as_window() を使うことで相対パス（.webp や他HTMLへのリンク）を再現できる。
   * 恒常的Web公開（2027年1月1日暫定公開）では、Drive共有リンクからの直接配信ではなく、public/ ディレクトリを静的サイトホスティング（GitHub Pages、Cloudflare Pages、Netlify等）へデプロイする構成が適している。
1.5 Owner判断事項
1. R4（Conditional Renewal）の扱い: 構想紹介にとどめる方針を維持するか、概要メモを追加するか。
2. N・C3（リファレンス／ストレステスト）の計算結果掲載範囲: 統合実計算済みと扱わない方針を維持し、計算値はN/A・来歴参照のみとするか、追加計算を扱うか。
3. 2027年1月1日暫定公開版でのシミュレーション結果収載形式: PolicyComparison.md へ追記するか、別文書を新設するか。
4. F施策における8.2節（追加債務返済・中間層還元）と9.3節（消費税収超過分の50%還元）の充当関係・優先順位: 将来仕様化時にどちらを優先適用するか・どう切り分けるか。
1.6 HTML・Markdown整合およびリンク検証サマリー
* 15組（Markdown 15件・HTML 15件）について、見出し構造、本文テキスト、表の数値、免責事項が概ね対応していることを確認した（確認できたHTML変換上の不具合は [FIX-01]）。
* public/index.html から assets/SUZUME_Banner_Spring_C3.webp および下位HTMLへの相対パス、サブディレクトリ内の相互相対リンクに明らかなパス切れは見当たらない。


________________


第2部：領域別・文書別 査読所見および公開前チェックリスト
2.1 入口・全体案内
* 対象: README.md / public/index.html（および public/assets/SUZUME_Banner_Spring_C3.webp、SHA256SUMS.txt）
* 所見: 2027年1月1日暫定公開に向けた入口として、対象施策・共通監視基準・モデル来歴と統合実計算の区別が整理されている。SHA256SUMS.txt の31行（自身を除く31件）と対象ファイル一覧の整合を確認した。全HTML共通の <header> 戻りリンク整備（[FIX-02]）が望まれる。
2.2 施策本文
* 対象: StatusQuo、FreedomPolicies、New3linesPolicies、NonTaxationPolicies、ConstantRate3linesPolicies、NobleShiftPolicies（各 .md / .html）
* 所見: 目的・財源／財政規律・社会保障／家計／企業への影響・リスク・監視指標の枠組みが整っており、N・C3をリファレンス／ストレステストとして位置づける記述も一貫している。N3・C3の控除廃止＋消費税引上げ時の負担構造の補足（[IMP-02]）や、F施策8.2節・9.3節の重複回避・優先順位整理が今後の論点となる。
2.3 共通・比較文書
* 対象: docs/PolicyComparison.md / public/docs/PolicyComparison.html、docs/CommonRiskEvents.md / public/docs/CommonRiskEvents.html
* 所見: 施策間の性格の違い、計算条件・評価範囲の開示方針、共通リスク事象が整理されている。暫定公開時のシミュレーション結果収載に合わせて相互リンクや表構成を調整するとよい。
2.4 個別提言文書
* 対象: proposals/FiscalSustainabilityProposal.md / public/proposals/FiscalSustainabilityProposal.html、proposals/PensionReformProposal.md / public/proposals/PensionReformProposal.html、proposals/EndOfLifePolicy.md / public/proposals/EndOfLifePolicy.html、proposals/Unabsorbed_consumption_tax.md / public/proposals/Unabsorbed_consumption_tax.html
* 所見: 財政持続可能性、年金改革、人生の最終段階における意思尊重、非課税取引に伴う損税の各論点について、前提条件や留意点・限界が抑制的に記述されている。
2.5 論考・入門解説シリーズ
* 対象: docs/essays/ 配下の論考・コンパクト版・お手伝い券シリーズ（各 .md / .html）
* 所見: 経済成長と財政規律、国債・税担保の仕組みを段階的に解説し、比喩の限界も明記している。public/docs/essays/TaxCollateral_Otetsudai_Kokusai.html の [FIX-01] 修正および各ページのトップ戻り導線（[FIX-02]・[IMP-01]）が重要となる。
2.6 2027年1月1日 暫定公開に向けた実務チェックリスト
* [FIX-01] public/docs/essays/TaxCollateral_Otetsudai_Kokusai.html（および変換元）の ** 残存と <strong> タグの閉じ位置を修正する。
* [FIX-02] public/ 配下全15のHTMLの <header> に index.html への戻りリンクを設定する。
* Owner判断事項（R4の扱い、N・C3の計算結果掲載範囲、2027年1月1日暫定公開でのシミュレーション結果収載形式、F施策8.2節と9.3節の優先順位・充当関係）を確定する。
* [IMP-02]・[IMP-03] の反映要否を確認する。
* 修正反映後のHTML・Markdown・WebPのSHA-256／サイズ再確認と、Colabローカルサーバまたは静的サイトホスティングでの表示確認を行う。


________________


第3部：先行報告の訂正および指定5文書の取得可否・査読所見
3.1 先行報告の「全32ファイル精読完了」記載に関する訂正
* 続報等において「全32ファイル精読完了」と記載しましたが、実際には32ファイル（Markdown 15件・HTML 15件・WebP 1件・SHA256SUMS.txt 1件）の存在とメタデータ・抜粋等は確認したものの、全32ファイルの全行・全文字を網羅的に精読し終えていたわけではありませんでした。また、続報第6節の文書名記述に実際の配布対象との不一致がありました。ここに訂正します。
3.2 SHA256SUMS.txt および指定5文書の取得可否と対応HTML確認状況
Google Drive上の SHA256SUMS.txt には、指定5文書（Markdown）および対応する5つのHTMLファイルがすべて記載されており、Google Driveからそれぞれのテキスト内容を取得できました（生バイト単位の照合やバイナリ再計算は行わず、テキスト抽出ベースで確認しています）。


対象Markdown文書
	SHA256SUMS.txt 記載・MD取得可否
	対応HTML文書
	対応HTML取得可否
	policies/NobleShiftPolicies.md
	記載あり・取得可
	public/policies/NobleShiftPolicies.html
	記載あり・取得可
	proposals/EndOfLifePolicy.md
	記載あり・取得可
	public/proposals/EndOfLifePolicy.html
	記載あり・取得可
	proposals/Unabsorbed_consumption_tax.md
	記載あり・取得可
	public/proposals/Unabsorbed_consumption_tax.html
	記載あり・取得可
	docs/essays/TaxCollateral.md
	記載あり・取得可
	public/docs/essays/TaxCollateral.html
	記載あり・取得可
	docs/essays/TaxCollateral_Otetsudai.md
	記載あり・取得可
	public/docs/essays/TaxCollateral_Otetsudai.html
	記載あり・取得可
	3.3 指定5文書ごとの具体的な査読所見
1. policies/NobleShiftPolicies.md（および public/policies/NobleShiftPolicies.html）:
   * 「N（NobleShift）施策」を推奨ではなく、自動調整や資本集中が極端な方向へ進んだ場合の比較対象（リファレンス／ストレステストケース）として位置づけ、2050年国債新規純発行ゼロ目標の定義を限定している。
   * 税収対名目GDP比30%を政策再検討の共通基準として整理し、2030年10%起点の基本経路と2028年12%起点の早期移行経路の両立しない別経路、2035年中間評価の自動調整トリガーの未確定論点を明示している。
2. proposals/EndOfLifePolicy.md（および public/proposals/EndOfLifePolicy.html）:
   * 2035年本格運用を目標とする人生の最終段階における意思尊重制度について、任意性・撤回自由・給付との遮断・受け皿先行・不当な圧力からの保護を基本原則とし、医療・介護従事者負担軽減や財政効果を副次的効果と位置づけている。
   * 意思推定の禁止、最新意思の優先、身元保証と医療代理意思決定の役割分離、安楽死・臓器提供との違いを整理している。
3. proposals/Unabsorbed_consumption_tax.md（および public/proposals/Unabsorbed_consumption_tax.html）:
   * 非課税取引に伴う控除不能消費税相当額を「損税」と呼び、免税・不課税・免税点や軽減税率と区別したうえで、F施策の低率フラット化（5%）と課税ベース拡大の組み合わせや「経済的埋蔵金」という比喩の限界を明記している。
   * 100万円課税仕入れ例や、共通統合実計算における投資連結率（0%、10%、25%、50%）の感度比較における「25%は暫定計算設定であり義務化や実証較正された値ではない」旨の限定が適切である。
4. docs/essays/TaxCollateral.md（および public/docs/essays/TaxCollateral.html）:
   * 納税が通貨需要を支える仕組みを切り出した「税担保主義」を説明しつつ、法的担保権や国債返済保証・連帯保証を意味しないこと、通貨価値が税だけでなく供給力・物価・金利・信認等にも依存することを明示している。
   * 税収対名目GDP比30%を機械的上限ではなく政策再検討の契機とする説明と整合している。
5. docs/essays/TaxCollateral_Otetsudai.md（および public/docs/essays/TaxCollateral_Otetsudai.html）:
   * 小学校高学年〜中学生向けの「お手伝い券」比喩で券の循環や過不足を平易に示し、「大人向けの補足」で比喩の限界や表券主義との接点、財源としての税の役割を補足している。


________________


第4部：指定5文書間の相互参照および公開前確認ポイント
1. 「お手伝い券」シリーズおよび税担保解説の導線整合:
   * docs/essays/TaxCollateral_Otetsudai.md（および対応HTML）から TaxCollateral_Otetsudai_Kokusai.md・TaxCollateral.md へ、また TaxCollateral.md から TaxCollateral_Otetsudai.md・TaxCollateral_Otetsudai_Kokusai.md・BetweenGrowthAndDiscipline.md・policies/StatusQuo.md への相互リンクが整理されている。
   * public/docs/essays/TaxCollateral_Otetsudai_Kokusai.html 側の [FIX-01] 修正および共通の <header> 戻りリンク整備（[FIX-02]）がシリーズ全体の公開品質向上につながる。
2. 政策提言・施策文書における「試算・前提・未確定論点」の扱い:
   * NobleShiftPolicies.md、EndOfLifePolicy.md、Unabsorbed_consumption_tax.md の3文書はいずれも未確定の制度細部や計算上の仮設定・比喩の限界を明記している。
   * 正式採用、原本変更、正式仕様変更、main 反映、既存HOLD（M19／RP-023）解除、RP-024ステータス変更、R4計算対象化は行わない前提を維持する。
3. 残る確認上の限定事項:
   * Google Drive上のテキスト抽出ベースで確認可能な範囲を対象としており、32ファイル全件の逐語通読完了や生バイトハッシュの再計算、実機ブラウザレンダリング・画像視覚確認・外部URL疎通確認は実施していない。