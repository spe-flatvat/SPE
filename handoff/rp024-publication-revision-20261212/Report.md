# SPE RP-024｜4AI独立査読反映・暫定公開候補修正報告

- Date: 2026-12-12
- Status: REVISION CANDIDATE / NON-CANONICAL / NO FORMAL ADOPTION
- Repository: spe-flatvat/SPE / Branch: work/chatgpt-handoff
- RP-024 PENDING、M19／RP-023 HOLD、M20固定基準維持。R4保留。
- 対象：2027年1月1日を目途とする暫定公開候補。公開承認・正式採用・正式仕様変更・main反映ではない。

## 1. 実施結果・成果引渡し

固定依頼書に従い、4AIの回答を統合して指摘対応を実施した。旧候補を上書きせず、同じ15文書構成でMarkdownを修正し、15 HTMLを再生成した。画像は旧候補と同じ実バイトを維持した。必要な生成スクリプトを追加した。政策内容の選択を要する事項は§4に分離し、既存の数値・構想の変更を行わず留保を明示した。再査読・再計算・新規Finding・Acceptance・Freeze・公開操作は行っていない。

- [固定依頼書](https://github.com/spe-flatvat/SPE/blob/7b25fb8cc5daa381d462aa4b07ca51358bf3d6e3/handoff/rp024-publication-revision-request-20261212/Request.md)
- [旧候補固定版](https://github.com/spe-flatvat/SPE/tree/5296e3b7f52c72aa3777e8277f6fdc7d9b42c9d4/handoff/rp024-publication-draft-20261212)
- [修正候補固定版（本文・HTML・画像・生成スクリプト）](https://github.com/spe-flatvat/SPE/tree/44537564c551f603b3bd66bbd317de264c99b2dd/handoff/rp024-publication-revision-20261212)
- 成果格納先：`handoff/rp024-publication-revision-20261212/`
- 公開候補入口： [README.md](README.md)、[public/index.html](public/index.html)
- [生成スクリプト](generate_public.py)：Python 3 + Pandoc（実施版3.1.11.1）。`python generate_public.py` でMarkdown15文書からHTML15文書を再生成。公開用は `public/` 一式。Report.mdとスクリプトは公開文書ではない。

## 2. 固定入力と取得範囲

[第二次Milestone宣言](https://github.com/spe-flatvat/SPE/blob/76ae73efbbb821f40b25dd639f7aa8ca12f76cc1/handoff/SPE_Second_Milestone_Declaration_20261114.md)および[共通査読依頼書](https://github.com/spe-flatvat/SPE/blob/67249963d0d1aef3304594224ba3b42bb81ad1da/handoff/rp024-independent-review-request-20261212/Request.md)を参照した。4回答は固定CommitのGitHub connectorから全文取得。入力査読に新たなSHAゲートを設けない。査読者の取得限界をそのまま維持し、他AIのSHA申告を当方の検証結果に代えない。

| 回答（固定原本） | 査読時の限界 |
|---|---|
| [ChatGPT IR-01～18](https://github.com/spe-flatvat/SPE/blob/98a69d4edeeca654b93bb1221b958493079fabc7/handoff/rp024-independent-review-responses-20261212/RP024_ChatGPT_Integrated_Review_20261212.md) | 全15組の厳密本文一致、画像実体及びブラウザ実表示は未確認。簡易正規化不一致は文書差異と認定していない。 |
| [Claude P/I/D](https://github.com/spe-flatvat/SPE/blob/b8dce33558a8dc27e91e8aaed70bf8f569fcbc2a/handoff/claude-rp024-independent-review-20261212/Report.md) | 静的確認中心、バナー視覚確認、実ブラウザ未実施。P-04/P-05の一次資料照合は未了。 |
| [Grok](https://github.com/spe-flatvat/SPE/blob/3d5821b3b18df8fe6a8a4a5574766b425966b9d6/handoff/rp024-independent-review-responses-20261212/SPE_RP-024_Independent_Review_Report_Grok_20261212.md) | 主要本文・HTML、WebP存在確認。SHA・実ブラウザ表示未実施。 |
| [Gemini統合版](https://github.com/spe-flatvat/SPE/blob/2fa183fc90e6a398730f4e8ac26f361e57ff3f10/handoff/gemini-rp024-review-20261212/SPE_RP024_Gemini_Review_Report_Combined_20261212.md) | 第3部訂正を優先。32件存在等（配布用SHA256SUMS.txt込み）と抜粋等の確認であって全件逐語精読ではない。独自実バイトSHA・実表示・画像視覚確認は未実施。存在しないNonTaxationPolicies、FiscalSustainabilityProposal、PensionReformProposalは対象外。 |

当方は旧候補31件（MD15、HTML15、画像1）を固定Commitからbase64で取得し、ローカルに残っていた原本と全件バイト一致を確認した。修正はこの原本に対して実施した。

## 3. 差分と統合指摘への対応

基本方針：新規規範を追加せず、事実・政策仮説・固定計算・未実装・N/Aの区別を明確にする。SQが共通条件の参照元。F/N3が主要改革案、N/C3は参考・ストレステスト、R4は構想のみ。EITC等の新規導入見送りはSPEの設計選択として維持し、現行制度を再現するSQと区別する。

| 統合論点（元指摘） | 対応・対象 |
|---|---|
| 30%監視基準（Claude P-01/I-02/D-01、Grok 3.4/3.5、Gemini共通監視） | SQ §7を中心に、正式本文上限と候補の未採用改訂案を区別。税収は一般政府の所得課税・法人課税・消費課税・その他税の合計、社会保険料は別掲。同じ年度・条件の名目GDPを分母とする候補上の比較定義を維持。各施策、README、比較、関連論考に参照を統一し、自動税率調整・切捨てを意味しないことを明示。正式変更は留保。 |
| N3/C3医療・年金・制度負担（ChatGPT IR-01/02/04/10、Gemini IMP-02） | N3 §5・7・8、C3 §5・8に、医療限度額の方向・破綻時最終責任・年金75歳移行時の保障・増税調整の未確定点を明示。控除廃止・消費税増率だけでなく保険料、給付・現物給付を含む純負担を評価。C3のN3共通制度、固有+5%調整の単位・対象・上限は未裁定。 |
| 外国人材GDP比5%（ChatGPT IR-03/18） | F §6、N3 §6の分子・範囲・価格基準等の未確定を明示。人口比・代理指標を正式適合判定に使用しない。Fの審査・就業準義務化は義務主体、例外、許可・異議申立ての論点を整理。 |
| F実施経路・移行財政（ChatGPT IR-06/07/12/13/18、Grok 3.3、Claude D-05、Gemini F優先順位） | §4・6～9：2038年到達の標準経路と2035年頃の代替案を分離、月次記録・リアルタイム捕捉の移行及び印紙税の対象と電子提出を区別。移行支援不足の可能性、追加国債120兆円・1.7倍の旧試算性、増収50/50と消費税超過分50%の財源重複・配分順序、保険料30～40%・追加5～10%の定義を明記。制度条件は未採用。 |
| 損税（ChatGPT IR-05、Grok 3.2） | F §4、個別提言：当初概算1.70～2.55兆円を確定財源・全国確定推計と読まない注記、100万円仕入の既存例に売上・利用者価格・控除・簡易税収・粗差額の比較を追加。価格据置と転嫁を区別。全国効果の新規計算は行わない。 |
| Nの経路／トリガー（ChatGPT IR-08、Claude I-06） | N §4・6～8：2030年10%起点と2028年12%早期経路を分離。凍結・加速・非常時停止・2050年純発行ゼロの優先順位・再開条件は未裁定。ストレスケースの厳しさを変更しない。 |
| 終末期の負担と意思尊重（ChatGPT IR-09、Claude P-02/D-02、Grok 任意） | N §5及びEndOfLifePolicy：Nの7割負担と経済的圧力の可能性を双方に明記。登録・本人選択を理由に給付・負担差を設けない原則を維持。組合せ採否・調整は未裁定。共通提言は独立の横断的制度構想。 |
| 死亡数・世帯推計、災害被害の一次資料（Claude P-04/P-05、ChatGPT IR-14） | CommonRiskEvents §4/7/8、EndOfLifePolicy参照資料を限定照合し、数値の出典・範囲・期間を補足。§5参照。 |
| 税担保・お手伝い券・国債の比喩（Claude P-03/I-03、ChatGPT IR-15） | TaxCollateralの題を「税が円への需要を支える一面」とし、他文書の参照表現も整合。税は法的義務、券の任意利用と異なること、預かり証は保管ではなく借用証書の比喩であること、借入・資金調達と貨幣創造を区別。国債返済保証・無制約な通貨発行を意味しない。 |
| 成熟度・計算と結果（ChatGPT IR-16、Claude I-04/I-05、Grok 3.1/3.4/3.5及び任意、Gemini IMP-02） | README、PolicyComparison、通常／Compact論考と施策本文：政策目標は強制出力でない。Fの期待効果は仮説表現、N3/N/C3は骨格段階、結果の有無と成熟度を分離。比較表に実装範囲を整理し、結果未準備なら政策設計先行公開の位置づけを明示。SQ/F/N3統合計算、N/C3未比較はN/A、R4構想のまま。今回結果数値は収載しない。 |
| バナー（Claude I-07/D-04） | READMEにイメージ図／R4の描画は計算対象化を意味しない旨を追記。既存画像の実バイト維持。権利・利用条件について未確認、Owner判断。 |
| 強調記法（ChatGPT IR-11、Gemini FIX-01） | 国債解説に加え損税解説でも残存を解消。原本のCJK隣接強調記法を調整し、変換後本文にリテラルの二重アスタリスクが残れば生成失敗とする。 |
| ナビ・表（ChatGPT IR-17、Claude I-01、Gemini FIX-02/IMP-01/03、Grok 任意） | 全HTMLヘッダにトップ・比較・SQへの相対リンク。全14下位MDにトップへの戻りリンク。全42表は横スクロール可能なコンテナ、4列以上を広幅、キーボードフォーカス設定。READMEに通常版・Compactの関係を説明。実ブラウザでの表示不良を確認したとの認定ではない。 |
| 運用提案（Gemini IMP-04） | public/ を独立した静的HTML一式として扱える構成を維持。生成スクリプト引渡し。Colab・静的ホスティング利用方法は運用上の選択肢であり、今回はデプロイせず。 |

重複査読指摘を上記の原文修正・留保へ統合した。指摘ごとの追加Finding、独立レビュー、新たな承認ゲートは作成しない。

### Markdown差分の規模・一式のパス

旧固定候補に対する行追加／削除（置換は両方に数える）。HTMLは全件生成し直し、本文と対応する同名ファイルを `public/` 以下に置く（READMEのみindex.html）。

| Markdown | HTML | 行差分 + / − |
|---|---|---:|
| [README.md](README.md) | [public/index.html](public/index.html) | +5 / −3 |
| [docs/CommonRiskEvents.md](docs/CommonRiskEvents.md) | [public/docs/CommonRiskEvents.html](public/docs/CommonRiskEvents.html) | +15 / −12 |
| [docs/PolicyComparison.md](docs/PolicyComparison.md) | [public/docs/PolicyComparison.html](public/docs/PolicyComparison.html) | +14 / −6 |
| [docs/essays/BetweenGrowthAndDiscipline.md](docs/essays/BetweenGrowthAndDiscipline.md) | [public/docs/essays/BetweenGrowthAndDiscipline.html](public/docs/essays/BetweenGrowthAndDiscipline.html) | +5 / −3 |
| [docs/essays/BetweenGrowthAndDiscipline_Compact.md](docs/essays/BetweenGrowthAndDiscipline_Compact.md) | [public/docs/essays/BetweenGrowthAndDiscipline_Compact.html](public/docs/essays/BetweenGrowthAndDiscipline_Compact.html) | +7 / −5 |
| [docs/essays/TaxCollateral.md](docs/essays/TaxCollateral.md) | [public/docs/essays/TaxCollateral.html](public/docs/essays/TaxCollateral.html) | +5 / −3 |
| [docs/essays/TaxCollateral_Otetsudai.md](docs/essays/TaxCollateral_Otetsudai.md) | [public/docs/essays/TaxCollateral_Otetsudai.html](public/docs/essays/TaxCollateral_Otetsudai.html) | +5 / −1 |
| [docs/essays/TaxCollateral_Otetsudai_Kokusai.md](docs/essays/TaxCollateral_Otetsudai_Kokusai.md) | [public/docs/essays/TaxCollateral_Otetsudai_Kokusai.html](public/docs/essays/TaxCollateral_Otetsudai_Kokusai.html) | +13 / −9 |
| [policies/ConstantRate3linesPolicies.md](policies/ConstantRate3linesPolicies.md) | [public/policies/ConstantRate3linesPolicies.html](public/policies/ConstantRate3linesPolicies.html) | +9 / −5 |
| [policies/FreedomPolicies.md](policies/FreedomPolicies.md) | [public/policies/FreedomPolicies.html](public/policies/FreedomPolicies.html) | +19 / −17 |
| [policies/New3linesPolicies.md](policies/New3linesPolicies.md) | [public/policies/New3linesPolicies.html](public/policies/New3linesPolicies.html) | +12 / −8 |
| [policies/NobleShiftPolicies.md](policies/NobleShiftPolicies.md) | [public/policies/NobleShiftPolicies.html](public/policies/NobleShiftPolicies.html) | +12 / −8 |
| [policies/StatusQuo.md](policies/StatusQuo.md) | [public/policies/StatusQuo.html](public/policies/StatusQuo.html) | +7 / −3 |
| [proposals/EndOfLifePolicy.md](proposals/EndOfLifePolicy.md) | [public/proposals/EndOfLifePolicy.html](public/proposals/EndOfLifePolicy.html) | +9 / −7 |
| [proposals/Unabsorbed_consumption_tax.md](proposals/Unabsorbed_consumption_tax.md) | [public/proposals/Unabsorbed_consumption_tax.html](public/proposals/Unabsorbed_consumption_tax.html) | +18 / −3 |

## 4. Owner留保（既存裁定の再利用と残る選択）

ここで示す選択肢は正式仕様・今回の採用判断ではない。現時点の修正候補は既存内容を維持し、未確定部分を限定して明示した状態である。

| 留保 | 選択肢と影響／今回の扱い |
|---|---|
| 税収/GDP30% | (A) 再検討トリガー案を正式採用し定義・適用範囲・実装接続を別途整える（超過を直ちに制約違反としない）、(B) 現行正式上限を維持、(C) 改訂を見送る。候補はOwnerの先行記載案を維持。ただし未採用と明記、正式本文・旧モデル・固定成果の変更なし。N3の既存統合出力の基準超過は、結果収載時に現行上限と候補基準の違いを明示して扱う。 |
| 外国人材GDP比5% | 付加価値／労働費／制度費用など候補は異なる指標であり、対象者・分子・分母・基準年・価格等の定義により判定が変わる。M20固定基準・DL-013の確認範囲から正式な分子定義の確定は確認できなかったため再定義せず、F/N3で自動受入停止や人口比としない。現行の5%値を維持。 |
| N3/C3高額療養費・保険・年金 | 自己負担上限縮小なら保護拡大、給付上限縮小なら負担増大し得る。半官営強制加入の最低保障・破綻時最終責任（公費補填／加入者・事業者負担等）、75歳移行期の年金保障を決める必要。C3との共有制度を維持し方向は未決。 |
| N3の増税調整 | 2035年以前の予定税率変更をどの時点で評価するか、悪化時の停止・延期／段階変更・例外・再開の条件が必要。税制目的に対する影響と家計負担・財政への影響が異なる。既存スケジュールを維持。 |
| F増収配分・移行財政・保険料・手続 | 2039年以降の50/50と消費税超過50%について対象財源を非重複に分ける／優先順位を定める、危機例外・返済終了後を判断。減税と課税ベース拡大の時間差、支援期間と調達枠を決定。120兆円・1.7倍は旧概算であって確定財源・上限ではない。30～40%・追加5～10%の分母・率／ポイント、対象境界、給付・就業例外・許可審査も制度具体化時の論点。数値は変えない。 |
| F代替経路・損税概算・成熟度 | 2038年標準経路のみを公開する／標準と比較案を区別して併記する（今回後者の既存構成を維持）。1.70～2.55兆円規模を留保付きで残す／表を縮める。N3/N/C3をF同等に詳細化する／骨格のまま公開する。未承認の制度設計を補作しない。 |
| Nの競合トリガー | 凍結・加速・非常時停止・純発行ゼロの優先順位を選ぶと危機対応・財政規律の強さが変わる。基本・早期経路は別比較のまま。 |
| Nの終末期7割と共通提言 | (A) Nの独立ストレスケースとして7割を残し共通提言との組合せを留保、(B) 両立可能となる負担・保障条件を設計、(C) 7割の撤回・変更。治療選択への経済的圧力・公平性に影響。今回7割を保持し両方の文書に衝突の可能性を注記。 |
| C3追加負担 | 相対5%か5ポイントか、対象・上限・発動条件の選択で負担が変わる。旧称F3→C3のOwner裁定を維持し、変更は名称のみ。既存実装識別子を変更しない。 |
| AI名・画像の権利 | 特定AI名（Gemini）を来歴として維持する／「AI」と一般化する判断。今回は本文の既存実名を保持。バナーはOwner提示の既存候補画像を変更せず、出所・使用条件・公開権利は未確認。Ownerによる確認または必要に応じた表記・差替判断。 |
| 結果収載・公開範囲 | 比較本文へ既存検証済み結果を収載／結果が揃わなければ政策設計先行公開とする。収載する場合の版・条件・対象・未収束等を明示。2027-01-01は予定であり今回公開しない。追加文書を作るかもOwnerの判断。SQ/F/N3の統合範囲、N/C3 N/A、R4構想のみを維持。R4追加本文・N/C3計算を発生させない。 |

30%の正式仕様確認については、現行main参照固定版 `95d04fcfbd54e82d46428d9712c769f9d36dacff` の政策本文（SQ、F、N3、N、旧F3）及びClaude査読記載のF Annex等を参照した。現行本文の上限記載と旧モデルの制約は異なる系統であり、候補における監視基準への改訂をもっていずれも変更・廃止したとはしない。M20固定基準は維持。

## 5. 外部出典・既存モデル接続の限定確認

- **南海トラフ政府推計（P-04/IR-14）**： [財務省 2026-04-17 財政総論資料 PDF21頁](https://www.mof.go.jp/about_mof/councils/fiscal_system_council/sub-of_fiscal_system/proceedings/material/zaiseia20260417/01.pdf#page=21) に約292.3兆円（資産等224.9、経済活動影響67.4）。[内閣府 2025-03 被害想定 88頁（PDF92頁）](https://www.bousai.go.jp/jishin/nankai/taisaku_wg_02/pdf/saidai_01.pdf#page=92) の生産・サービス低下45.4兆円と、独立の交通寸断推計（道路5.2、鉄道2.7、港湾14.1、計22兆円）を区別して説明した。道路／鉄道6か月・港湾1年は推計の条件。最大死者・全壊数は同一ケースを保証しない。
- **土木学会（P-04/IR-14）**：[2025-06-11要旨 表1](https://jsce-ip.org/wp-content/uploads/2025/06/2025_Jun_jsceip_resilience_report_summary.pdf#page=1) の復興なしの経済被害1241兆円、資産被害225兆円、一定の復興ケースの累積PB赤字拡大506兆円（税収減47＋復興費459）を区別。1466はSPEによる前二項の単純合計。財政負担をさらに加算しない。[JST解説](https://scienceportal.jst.go.jp/stories/20250626_e01/) の20年余りとモデル上の暫定20年も区別。外部長期推計の厳密な集計期間・統一価格年は確認範囲では特定できず本文に留保を記載し、推測で補完しない。
- **2040年の死亡数（P-05）**：[令和7年版厚生労働白書 資料編11頁（PDF8頁）](https://www.mhlw.go.jp/wp/hakusyo/kousei/25-2/dl/01.pdf#page=8) に2040年約165万人（日本国内の日本人死亡数の推計）の記載を確認。2040年の値自体を変更せず出典・対象を明示。[国立社会保障・人口問題研究所 2024年世帯数将来推計 概要p1](https://www.ipss.go.jp/pp-ajsetai/j/HPRJ2024/hprj2024_PR.pdf#page=1) の単独世帯比の説明も確認。
- **直接減収の設定（IR-14）**：12/11統合実計算固定 `9b687e8c56206df5f28eb7eb9b06651f74f46204` の `handoff/chatgpt-common-integrated-runner-20261211/Stage_B/Static/Settings.json` およびRun.pyが主比較4経路（BACKGROUND/TAIWAN/NANKAI/COMPOUND）を構成することを確認。12/06リスク追加固定 `e6419dff732f978af58eb4f2573fecd13c6c075b` の `handoff/chatgpt-compound-risk-addon-20261206/Run.py` にはNANKAI_TAXのみ独立減収感度の処理がある。12/07資本復旧固定 `5fa8272deacc7adc14b9229e66a8e55cc3ec73d5` の `handoff/chatgpt-capital-recovery-addon-20261207/Capital.py` の接続も確認。主比較にNANKAI_TAXを含めないことと、GDP等を通じた減収を区別。計算コード・入力・出力は変更せず、再計算なし。

以上は該当論点の限定確認であり、外部リンク全件のライブ疎通確認や全出典・全政策・全モデルコードの再監査ではない。

## 6. 限定検証

| 項目 | 結果・範囲 |
|---|---|
| Markdown／HTML件数 | 15 / 15。既存15文書構成維持。Report.mdは公開対象外。 |
| 本文の表示テキスト | Pandoc GFM→HTML5の本文テキストとHTML mainを空白正規化後比較し15/15一致。表の数値もこの比較の対象。 |
| 内部相対リンク | Markdownリンク・画像参照106、HTMLリンク・画像参照151（出現数）についてローカルの実ファイル存在、ルート内参照、HTMLからMarkdownへ誤参照しないことを確認。トップから14下位HTMLへの導線、各HTMLヘッダ導線あり。外部リンク36の出現数を集計したが全件HTTP疎通は未検証。公開ホスティング上の404なしとは主張しない。 |
| 強調と表 | 本文のリテラル強調記号残存なし、strong要素開始／終了数の均衡、42表のラッパー一致を静的確認。幅と横スクロール設定・キーボードフォーカス用属性を出力。 |
| 画像 | WebPデコード検証（Pillow）、1536×512、137196 bytes、旧候補と実バイト一致。README及びHTML参照先の存在確認。 |
| PC・スマートフォン実表示／クリック／印刷 | **未実施**。PlaywrightでChromium実行を試みたが、環境の /usr/bin/chromium は起動ラッパーのみで /usr/lib/chromium/chromium 本体が存在しない。静的確認と実表示検証を混同しない。 |
| 結果収載 | 比較結論・数値を埋める新規作業は行わず、計算範囲・留保を明記。 |
| 権限・範囲 | 旧候補・正式本文・計算成果・管制文書を変更しない。新ディレクトリのみ。 |

## 7. 固定版と実バイト保全

修正候補（このReportを除く32件）固定Commit：`44537564c551f603b3bd66bbd317de264c99b2dd`。

GitHub connectorで作成したGitオブジェクトを上記Commit指定で取得（base64）し、デコードした実バイトのサイズ・SHA-256を手元の生成原本のPython hashlib SHA-256と照合した。加えて正規base64も完全一致。**32/32一致**（Markdown15、HTML15、画像1、生成スクリプト1）。成果ディレクトリ以下の個別記録を以下に示す。最終handoff CommitへのReport追加後は、指定ブランチへの反映・最終固定Commit全ファイル再取得照合・Report自身のサイズ／SHA-256を引渡し報告にて記録する（自己参照を避けるため本文には含めない）。

| パス（成果ディレクトリからの相対パス） | bytes | SHA-256（原本＝固定版取得） |
|---|---:|---|
| `README.md` | 9637 | `5a8054bf49e5483bd7157ec1b9d0e6199d72d2c5b063186bc6253fec1f4e9cf7` |
| `docs/CommonRiskEvents.md` | 11957 | `ddae5cd9d4d070c2c22915f66d7c247cd421fa09e89a2a4dfb506dd490cfd5ae` |
| `docs/PolicyComparison.md` | 15897 | `aa66c579e0e9af9f32b631df1d7427081b9578ae1d646971f45a88f54104dc9a` |
| `docs/essays/BetweenGrowthAndDiscipline.md` | 28949 | `6492fd42ec04e93dbab1a9bae443821b9de47ae365da640349818b7986d382f8` |
| `docs/essays/BetweenGrowthAndDiscipline_Compact.md` | 9505 | `fc0c4bcabd9e05616c71652ede3d4f630bb935e6fc3c7cc1551abb90082977e6` |
| `docs/essays/TaxCollateral.md` | 4728 | `61ca6732e872ed0bf58f7d89404aa2de7570989b7da86ca64459d23bc157cfa6` |
| `docs/essays/TaxCollateral_Otetsudai.md` | 5754 | `c2472e1b9638b738c3a98021e5f73cd4807010aee309bd11e26f8c6bf692762b` |
| `docs/essays/TaxCollateral_Otetsudai_Kokusai.md` | 6877 | `eddafb60e86ab613be563b914599df6d40b635a68080e055e45691ee76c20af6` |
| `generate_public.py` | 5154 | `30e30d76622c284d90755a85eabb0f0ba2eb7249b8ca9d86b696ddf4d72c6250` |
| `policies/ConstantRate3linesPolicies.md` | 12463 | `e37c55d0278e193b709d62e35a1f04e9e7e1a3a37dc22835b6d32f5a91bc5c24` |
| `policies/FreedomPolicies.md` | 30818 | `1fa35840de541786ca9724b216f0e241d82bef793622c8631e0bbfa91d54bb7c` |
| `policies/New3linesPolicies.md` | 13598 | `a9388b8781d5c0beb8cfa368a96a3e4d54837e86d843dbc94646767abb2a4f4e` |
| `policies/NobleShiftPolicies.md` | 12822 | `a71c097584420b45afe0c4982c69a0dac4a811bcbe3d7a3e93d3778d9a4b79f9` |
| `policies/StatusQuo.md` | 14371 | `b581b197d666ab8885040715ef2707ec7cf78150d0b19786bfe395045e369693` |
| `proposals/EndOfLifePolicy.md` | 15356 | `cb11bc85fc16bf39d65b35d6fae4c71a2742fce50ed069067b3a3f5f9c94673a` |
| `proposals/Unabsorbed_consumption_tax.md` | 13637 | `32cc8ca6d32c8ef264bd11527b2b9ac1760ab286d4a176a042943aaae46f94bd` |
| `public/assets/SUZUME_Banner_Spring_C3.webp` | 137196 | `1b27514930cb0f0f61fbd82f4131d9a25c4d30ee831d6e005f787fd64e3ebf39` |
| `public/docs/CommonRiskEvents.html` | 17061 | `d1f531d875397b4f068ca41aa3d8e9e686a9596dc9297bcb3bbc6a2c335d028e` |
| `public/docs/PolicyComparison.html` | 21634 | `9ce1114e9b916a04776411589d58417a586fff370d72088e7c4b36490ba6a81a` |
| `public/docs/essays/BetweenGrowthAndDiscipline.html` | 34123 | `953c4579980f564124707e01694498d9b10e49512cb46cae0381de58a627f3d8` |
| `public/docs/essays/BetweenGrowthAndDiscipline_Compact.html` | 13233 | `6abf0f8da94e46e632399459cd02a6f3937dbffe96a82e741b80c743e65e411f` |
| `public/docs/essays/TaxCollateral.html` | 7839 | `015599ba67dc9e3ca9e484d9f2408168194f948b15cdcbae35cd95858b788067` |
| `public/docs/essays/TaxCollateral_Otetsudai.html` | 9291 | `b2b4abfeb90633b5277d2c886bac5d9c83e35d3d89955b40fcc9748e2cf51d63` |
| `public/docs/essays/TaxCollateral_Otetsudai_Kokusai.html` | 10447 | `5aa1434f7f4a5b9524d540cee607a18a0f8eff11c28f9ff3d08c820e8fd3f9bb` |
| `public/index.html` | 13629 | `78e829faec9bd081339460812cd2d8339019c63de989ea2720c6d930eb30da66` |
| `public/policies/ConstantRate3linesPolicies.html` | 17932 | `213b036fcf87ab613f0b22d6dfc5eddefb9d1dadc64773a50ce777b885817029` |
| `public/policies/FreedomPolicies.html` | 38096 | `b64dd484717950ba56252723514b6c08bf110d82566953395768820ff63d0c80` |
| `public/policies/New3linesPolicies.html` | 19017 | `4a2a91a41977d3f5c19c0d62a5b7bed9b6dcebcea03e3e1f1d30dba083d4eaa1` |
| `public/policies/NobleShiftPolicies.html` | 18728 | `5507f1b83b86f39b4302194df80402eec286c26944d6ea32d870c6ae1844683f` |
| `public/policies/StatusQuo.html` | 19475 | `2d4d517053507e4925dd8dc1960e89897c38bd99029f30a7af9129e35370577d` |
| `public/proposals/EndOfLifePolicy.html` | 19839 | `66a41884d3e381ee3317c7bf2a95f6ccff537ce8722d4cfc9c83305512d95c56` |
| `public/proposals/Unabsorbed_consumption_tax.html` | 18918 | `935630626955b6369424ded750a503d245df7be8642577ba1c956f23075cc891` |

本報告上の一致は上記候補固定Commitの32件に限定する。正式採用・公開・政策妥当性のPASSを意味しない。
