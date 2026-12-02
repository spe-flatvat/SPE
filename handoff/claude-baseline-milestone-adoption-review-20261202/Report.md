# SPE｜11月30日基準成果 正式M20先行格納前・限定独立レビュー（Claude）

Version: 1.0（DRAFT）
Status: LIMITED PRE-ADOPTION REVIEW / NO FORMAL ADOPTION
Last Updated: 2026-12-02
Updated By: Claude（限定独立レビュー担当）

読み取り専用。main・既存原本・M20の状態は変更していない。正式採用、Acceptance、Finding Close、DecisionLog更新、Freeze、Canonical化、HOLD解除はしていない。M19–25／RP-023 HOLD、RP-024 PENDING、既存の正式承認条件を維持する。

## 1. 結論

**条件付き推奨。** F／SQ／N3の固定開発基準（12原本＋運用README）を、Workが示した範囲に限って先行格納する方向に賛成する。ただし、格納前にOwnerが解決すべき条件が下記4点ある（§4-A）。いずれも基準の計算内容の欠陥ではなく、**M20の位置づけ・来歴の保持・READMEの訂正・Claude作成物の扱い**に関するもの。

| 区分 | 評価 |
|---|---|
| 採用範囲（開発用の再現基準に限定）と配置構成 | 妥当。条件付き |
| HOLD対象資産への実質的依存 | **検出なし**（checkoutへの同居はあるが、実行入力ではない） |
| 固定依存41 Commit・339原本・4 worktreeの保持案 | 妥当。ただし参照の保持（ref）をOwnerが先に決める必要あり |
| Claude既存検算の継承 | 固定版・対象ごとに限定して再利用可（§3） |
| M20の正式定義との整合 | **確認できない**（mainにM20の定義がない。§2-6） |

## 2. 確認範囲

### 2-1 今回、自分で実バイト確認したもの
- 依頼書 `7087a464…` を取得。Work報告（`9205ad87…`）を取得し、**47,104 bytes・SHA-256 `3b316ffa…9b79`（依頼書の値と一致）**。
- 固定基準 `cd441e1c…` の `handoff/chatgpt-baseline-consolidation-20261130/` の12原本を取得し、SHA-256とサイズを計算。Manifest記載の10件（Manifest・Custody自身を除く）は**10/10一致**。`Custody.json`は payload `70df579e…`・branch `work/chatgpt-handoff`・11/11 PASS、`Validation.json`は 11段・121/121・PASS と記録（記録内容の読み取り。再実行ではない）。
- `Dependencies.json` を集計：339件、**41 Commit**、トップ階層 handoff 308／policies 18／specifications 10／engine 3。Workの記載と一致。
- 履歴到達性：`work/chatgpt-handoff`（先端 `7087a464…`）を blob なしで取得し、41 Commitのうち**39件がその履歴に含まれる**ことを確認（39件はすべて `cd441e1c` の祖先でもある）。残る `3c77eafc…`・`da79ab62…` の**2件は `work/claude-handoff`（先端 `b1ef9721…`）の履歴にのみ**含まれる。**41件のうちmainの履歴に含まれるものは0件**。
- 4 worktreeのtree SHA（`235d6e78`→`80c34b1d…`、`6ffd83bb`→`46eeb725…`、`1ecb4399`→`4fa6a6cc…`、`25af48f0`→`910fba4d…`）が、Work報告の値と**4/4一致**。4 worktreeはいずれも2,000件超のmain相当のツリーで、`reviews/M19-25/` 等のHOLD関連文書を**受動的に含む**。
- `Dependencies.json` のパス一覧に、M19／M20〜25／RP-023／RP-024／`reviews/`／Control Contract等を示すパスは**ない**。`Run.py`・`Stages.json`・`GitRead.py`・READMEにも該当語はない。
- `Run.py --help` が起動する（採用先ではなく一時コピーでの確認）。
- 主main（`5804388…`）の `docs/Workflow.md`・`DecisionLog.md`・`SPE_Documentation_Standard.md`・`specifications/ProjectStatus.md`、第二次Milestone宣言（`76ae73ef…`）を読んだ。

### 2-2 既存証拠の再利用（今回再確認していない）
Workの実績：移設前の11段・121件一致、339件の全件サイズ・SHA-256照合、4 checkout、移設入口の初期化。私の既存検算（§3）。

### 2-3 未確認
- 移設後のパスからの全11段の実行（Workも未実行）。移設後原本は未実在であり、検証済みとは扱わない。
- 訂正版の運用README（まだ存在しない）。
- Work報告§2にあるM10・M18の関連Commit（`1358b1c3`、`e2238922`）の個別照合。
- 41 Commit・339原本の全面再照合（依頼で不要とされた）。

## 3. 既存Claude検算の継承可否

| 検算（固定版） | 再利用してよい範囲 | 再利用できない範囲 |
|---|---|---|
| `120e8232`（統合比較・732項目、FAIL 0） | 統合比較 `235d6e78` の結合・派生計算、Run.py再実行バイト一致、D1〜D6の内容 | 上流9段の経済・財政計算そのもの、全国推計の妥当性（NOT_VERIFIED）。移設後の動作 |
| `da79ab62`（共通指標検算、FAIL 0） | indicators段の入力 `8a8edb40` に対する検算結果 | 他段 |
| `f864780f`（ChatGPT版HTML） | HTML表示の参考。**HTMLは実行対象外のため採用資格とは無関係** | 実行基準の根拠としては使えない |
| `b1ef9721`（Colab成果） | CSV3件・HTMLの数値と表示がPASS_WITH_LIMITATIONS。`validation_summary.json` の**reference側121件が固定上流と一致** | **regenerated側121件・Colab固有の実行（NOT_VERIFIED）**。「Colabで再生成した」ことの証拠にはならない |

重要：「11段・121件一致」の再生成側は**Workの実績で、私が再実行・再確認したものではない**。私が実バイトで確認したのは、固定参照（reference）側と、比較出力の数値である。Colab検算の数値一致と、Colab固有の実行証跡の不足（X2）を混同しないこと。

留保の整理：D1〜D6・V1/V2・X1/X2は、**いずれも固定開発基準の採用資格と矛盾しない**。D1〜D6は表示・定義・範囲の注意で、数値再現を妨げない。V1/V2・X1はHTML・成果物の表示の問題で、実行基準の対象外。X2はColab実行証跡の追補であり、Linux実績に基づく基準採用の妨げではない（Colab実行は次回正式版で確認する）。N3課税基盤の全国未校正と条件付き債務は「基準の効力＝開発用再現基準」に限定する限り、採用と矛盾しない。

## 4. 評価

### A. 格納前に解決を推奨する事項（採用を妨げ得るもの）

**A1. M20の正式定義が、mainに存在しない。**
- main `5804388…` を全体検索したが、`M20`・`M21`の記載は**どこにもない**（M19–25の語は `reviews/M19-25/` 配下の文書にのみ現れ、M20単独の定義はない）。`specifications/ProjectStatus.md`（v0.6、2026-09-22）はM1〜M4完了・次はM5と記載したままで、M18まで進んだ実態を反映していない。
- 一方、M19–25は**HOLD対象の範囲**であり、その中の番号であるM20を、HOLD対象ではない開発基準の格納に充てることになる。Workの「M20指定自体はHOLD解除ではない」の整理は妥当だが、**M19–25のうちM20だけを独立の正式Milestoneとして使う**ことの裁定記録が現状ない。
- Workflow §2は「ガバナンスレベルの決定はDecisionLogに記録」とする。M20の名称・範囲（本件の12原本＋運用README）・完了基準・M19／M21〜25のHOLDとの関係を、**Ownerが先にDecisionLog等に記すこと**を推奨する。私はDecisionLogを更新しない。

**A2. 履歴の保持（ref）を先に決める。**
- 41 Commitのうちmain履歴に含まれるものは0件。mainだけをcloneしても基準は実行できない。39件は `work/chatgpt-handoff`、2件は `work/claude-handoff` に依存する。
- ブランチ削除・履歴書換えが起きれば、基準が実行不能になる。GitHub上でSHA単独の取得が当面できても、保証はない。
- 案：39件は `cd441e1c` を、2件は `b1ef9721`（または、より限定した固定点）を指す**注釈付きタグ等の削除されにくいref**をOwnerが指定する。別リポジトリや履歴全体のコピーは不要。タグの作成は私の権限外。

**A3. 運用READMEの訂正範囲を確定する。** 原本READMEを確認し、Workの指摘を裏づけた：`baseline=` と `$d` の不一致（`$d` が未定義のまま `pip` と `Run.py` に使われる）。加えて、次を訂正または明示するとよい：①題名が「11月29日基準」だが成果は11月30日固定版、②「正式Milestone格納はOwner依頼の対象外」という旧記述（採用後は不正確になる）、③実行は元Gitに `git worktree` を作る副作用がある（使い捨てのcloneで実行する旨）、④`Manifest.json` の `NON_CANONICAL_BASELINE` と `Custody.json` の来歴表記は取得時のもので、evidenceとして原本のまま保持し、採用後の効力はREADMEが定める旨。運用README以外の11原本は変更しない案で支障ない。

**A4. Claude作成物が実行経路に含まれている。**
- `3c77eafc…` の `SPE_N3_Medical_On_CommonSQ_Draft_DRAFT_20261121.py`（**Claudeが作成したN3医療DRAFT**）は、dynamics・fiscal_base・n3_fiscal・redemptionの**4段が実際に実行**する。これを外すと121件一致が引き継げない（Work報告§4と一致）。
- このDRAFTのコード自体への独立検証は、私の記録では、素案段階のChatGPT Workの検算（CONDITIONAL GO、Ownerから受領）が主で、私は作成者として同一コードを独立検証していない。私の11/21〜11/23の検算は、下流の出力・勘定に対するものである。
- `da79ab62…` の2つのJSONは、prices段が来歴（receipt）確認に、dynamics・f_latest・pricesが `Validation.json` の読取に使う。**入力値としての計算依存ではなく、固定された記録の参照**と読める（私の読み取りの範囲）。
- したがって、READMEに「実行されるが正式採用はしない（DRAFT）」「DRAFTコードの採否は別判断」を明記し、**基準の採用が、DRAFTコードの政策的・数理的な正式採用を意味しない**ことを書き分ける必要がある。Workが「除外する」と述べる範囲と、実際に実行される範囲の差を、文言で閉じること。

**付記（A系の確認事項）**：Workflow §4は正式なリポジトリ更新で複数AIレビューを前提とし、Step 5は、レビューアが不在のときOwnerが免除（理由を記録）できると定める。今回はClaude単独の限定レビューなので、**Gemini・Grokの扱い（免除の記録の要否）**はOwnerの判断事項。

### B. 後続改善（採用を妨げない）
1. 格納先パス：`engine/baselines/f-sq-n3-20261130/` は、既存の `engine/`（M5〜M18の平置きモジュール）に、データ・証拠を含む実行基準を同居させる。M18の既存の受入記録（`M18-R2`、`M18-R3`）はファイル単位（`engine/m18_evaluate.py`）を保護対象としており、新規サブディレクトリの追加は抵触しない。そのうえで、`engine/` の意味（正式モジュール）を保つ観点から、**`baselines/f-sq-n3-20261130/`（トップ階層）**も同等に妥当な代替案。どちらでもよいが、M20の定義（A1）で目的を先に決めてから選ぶとよい。
2. `ProjectStatus.md`・`DocumentationIndex.md` の更新（現状は古い。採用後の記録に必要になるが、私は更新しない）。
3. 新規の`.md`原本（運用README・evidence）に、`SPE_Documentation_Standard.md` のヘッダ（Version／Status／Last Updated／Updated By）を付けるか、evidenceは原本のまま免除と明記するかを決める。
4. 移設後の入口確認（`Baseline` の初期化、Stages.jsonの読取）と、Colab実環境での初回正式実行（次回）。追加検算は、具体的な差異・変更が生じた場合に限る。
5. D1〜D6、V1/V2、X1/X2の補正（表示・追補）は、基準とは別に進める。
6. `Run.py` が、固定履歴を持つ作業ツリーの `.git` に `worktree` を一時作成する点（使い捨てclone推奨）の明記。
7. Pythonの版の記載（実績は3.12.14／openpyxl 3.1.5）と、`requirements.txt` の固定範囲の確認。

## 5. Owner裁定に向けた意見

| 論点 | 意見 |
|---|---|
| ① 採用範囲 | 12原本＋運用READMEを、**開発用の再現基準**として採用する範囲に限る案を支持。政策採用、全国推計妥当性、公開承認、第二期必達目標の達成とは区別する |
| ② 格納先とM20 | 先にM20の定義（名称・範囲・完了基準・M19／M21〜25のHOLDとの関係）を記録（A1）。パスは `engine/baselines/…` と `baselines/…` のどちらも可（B1） |
| ③ 履歴保持 | 格納**前**に保持refを決める（A2）。39件は `work/chatgpt-handoff` 系、2件は `work/claude-handoff` 系 |
| ④ Claude作成DRAFT | 実行されるが採用しないDRAFTとして、READMEに明記（A4） |
| ⑤ 格納後の確認 | Workの原本同一性・取得経路確認＋次回正式版のColab実行を基本とする案は**妥当**。追加検算は差異・変更・不足がある場合に限る |
| ⑥ レビュー体制 | 今回はClaude単独。Gemini・Grokの免除記録の要否はOwner判断 |

## 6. 境界と注意
- 本書は評価であり、Acceptanceでも採用承認でもない。M20の状態は変更していない。
- 「HOLD資産への依存なし」は、固定依存索引・パス一覧・主要コードの文言に基づく。4 worktreeにHOLD関連文書が同居する点は、実行入力でないことを確認したうえで、同居として区別した。
- 既存検算の継承は固定版・対象ごと。移設後に初めて確認できるのは、移設パスでの入口動作、READMEの手順の通し実行、取得経路の再現である。
