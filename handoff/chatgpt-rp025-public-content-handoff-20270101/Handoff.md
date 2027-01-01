# SPE RP-025｜Engine v7.5対応公開コンテンツ引継ぎ
発出日: 2027-01-01 JST
Status: HANDOFF ISSUED / RP-025 PUBLIC CONTENT PREPARATION / ENGINE ACCEPTANCE AND PUBLICATION SUBJECT TO OWNER
Repository: spe-flatvat/SPE
本書は新規RP-025チャットへの引継ぎ。M-25のEngine v7.5開発を代替せず、正式採用・公開を先取りしない。RP-024はCOMPLETEDのまま維持。

## 1. 固定基準・自己回収先
- 現行公開 Version 1.01 / Last Updated 2027-01-01 / Engine v7.0。公開 https://spe-flatvat.github.io/SPE/
- v7.0 Acceptance 62ef3516e5cc2b7c3332abb7debb5446c4e61d10、正式main d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74、正式計算 41f11002c4629b8753d29b519f4144f3f080845a。
- Version 1.0公開 7b098232bc4abdc53366d3b70cf31302544e376d、Analytics追加 beb6ec990dbaf051b4b4aa64d31455f7b952a48c。
- 1.01正式main e66f9a5bb400c75d247cb8bf504e0a1dd11e92c4。引継ぎ作成時に取得したmain HEAD 2170f2b094aa92dae913ebd73828c9d9905c2fcc（内容全件未検証）。
- 1.01公開裁定 11ae94a57857fc1c0f32dc64517d422bbcac252d。最終納品 8911deb82712275f63114aee1c81f9bc4b871d29 / handoff/rp024-v101-label-unification-20270101/（375点50,867,079B Work CUSTODY PASS報告）。
- RP-024完了裁定: work/chatgpt-handoff の handoff/chatgpt-rp024-completion-owner-ruling-20270101/Owner_Ruling_Receipt.md（2027-01-01 11:44:45 JST、今回本文取得済み、裁定固定Commitは未特定）。管理文書先行納品 d582256a436121a461c9053efe940c372e4795ac。
- Claude平時・差異調査 753e0457250c4269f9c5bc19ecde8c2f088fc732 / handoff/claude-rp024-aftercare-calculation-20270101/。公開実行構成 9f7cec8904c3b04e1a9ff7c8784f64caec5f4c05、同753e0457の handoff/claude-pyodide-release-confirmation-20270101/。
- 世代間差分 3f92b9146421b841d8e9ccecd0f38c564cc80e12 / handoff/claude-engine-v5-v6-v7-comparison-20270101/。
- 公開前4AI裁定 da368bc0af529540bc3cbb480c2322c018fbb1d5、修正納品 8ed95499f09014ca104a1d924013627eaacbc051。先行統合 e9fc16bdb66e70c76a93ecc4a70b81dc1ee7e079、UI修正 c0c9d23a16e0cad0ae726fc06cde7b1643316088。既存依頼書 66aeb4701e844be589cea9dc51064001b95effcc、c5dba4d1e505f07c2a6c37bf0cd4b4747f2ebb34、7527bc1b0f2dc90a802a8d8ff70bd1bbc41f3444。
- M-25a〜e進行中のv7.5成果は担当チャット・handoffから固定納品とOwner採用範囲を自己回収。現時点でv7.5正式固定Commit・採用値・公開版番号は未確定として扱う。Version 1.1は案であり裁定ではない。v8分岐シナリオ開発とは区別。

## 2. 現行機能と有効な証拠
READ政策本文・比較説明、COMPARE SQ/F/N3×成長0%/−0.5%×平時/複合の12ケース、19指標の独立2グラフ、条件連動要約、2055年度値・2027〜2055年度29年累計フロー対SQ差、SIMULATE複合固定6ケースのブラウザ実計算・CSV/JSON、ADVANCED Notebook/Colab/Linux入口。Owner報告で370/370 main事後照合PASS、Pages #7成功、公開Android F−0.5%複合完走4分42秒 GDP379.740・所得216.308兆円、平時COMPARE表示確認。ローカル最終版N3−0.5%は3分17秒 GDP382.162・所得170.750（表示桁一致）。全原本独立照合や全環境PASSではない。

## 3. RP-025での更新要点
- M-25の採用済み実装差分、実計算、検証、制約を根拠に、READ/COMPARE/SIMULATE/ADVANCEDを一体更新。v7.0の数値・結論・未実装注記を機械的に流用しない。旧版は歴史記録として保持。v7.5正式結果と研究・候補値を区別し、採用前は現行公開を変更しない。
- 平時・複合12ケースを基本比較軸として維持する案。v7.5の実行可能条件・正式採用範囲に従い、不足はClaudeへ依頼。異なるEngineの値を同一比較に混在させない。指定環境差・導出値・誤差の範囲を明示。
- 19指標の定義・列・単位・名目実質・価格基準・ストック/フロー・欠損を再確認。実質家計可処分所得は名目発生主義フロー÷GDP系price_levelの導出値（v7.0）。2026計算起点と固定価格基準、初期600/580を混同しない。累計はフローのみ、29年と30年を区別。条件連動要約と本文のトレードオフを新値から再作成。因果・優位性・危機耐性の断定禁止。
- N3純発行ゼロは政策目標で必達制約ではない。実際の税率経路、外貨残高枯渇・600兆円未較正仮定、Fの50:50計画と実執行・繰延べ、食料時限減税の法定期間と年度加重、R100、就業者負担軽減支援金の個別識別可否を新実装に照らす。N/C3/R4の扱いも採用範囲に従う。政策思想の変更はOwner裁定。
- 2027台湾・2031南海は仮想条件で非予測。平時はv7.0では危機指定なし（背景災害もなし）。対日支払50%はv7.0旧入札方式の設定で、現行手元資金方式では実支払率に適用されない。v7.5実装を確認し、旧設定を有効な政策パラメータとして表示しない。
- SIMULATEは正式固定値の閲覧と端末実計算を明確に分離。管理・監査資料を公開ランタイムに混入させず、必要依存・ハッシュ・release ID・ライセンスを更新。正式値への置換禁止。実際に接続した条件だけ選択可能にし、未対応を説明。v7.0の微小差（主要指標最大相対0.00012%等）は新Engineの保証に転用しない。実行環境差と確認範囲を新証拠で説明。
- UI維持: 冒頭カード/表、内部変数は技術詳細へ、スマホ縦配置、固定条件は表、開始/中断の明確な配色、計算前グラフなし、完了後カード・グラフ・表、完了/中断/異常後の経過時間保持、詳細照合折りたたみ、CSV/JSON保存。技術状態を一般向け本文に混在させない。ADVANCEDは原本利用・再現検証、Notebook固定参照・取得・Colab/Linux手順を新Engineに合わせる。
- 共通ナビ READ / COMPARE / SIMULATE / ADVANCED、見出し ADVANCED — 原本利用・再現検証。全現行HTML・対応Markdown・READMEのVersion/Last Updatedを新公開裁定に合わせ一括統一（内容未変更ページも含む）。歴史日付は維持。相対リンク・戻り導線・Analytics・第三者ライセンス維持。390px数値分断・ページ横溢れを防止。

## 4. 未反映・未確認の改善バックログ（新規義務ではない）
- 中級自由条件設定、平時実計算、旧感度設定の実接続は未実装。固定6ケースのみだった。v7.5対応可能範囲と費用を確認し、Owner判断で拡張。
- iPhone Safari、Colab全工程、Linux上級30年実行、公開環境全6ケース再検算は未確認。既存公開承認を取り消さない。新Engineで必要な代表実計算・実機確認を選ぶ。
- Muse公開後外部査読の指摘は原本・裁定・現行反映状況を自己回収して未反映分のみ検討。本書作成時に個別指摘の確定原本を取得できておらず、未反映と断定しない。公開前4AIの残存軽微提案も同様。公開説明の改善、図解・要約は必要性を判断し、政策本文と重複させない。
- 信用需要ゼロ、対外決済・金利・銀行配当、価格貿易較正、住宅・家計借入、人口労働供給・技術進歩、階層別分配等はM-25以降の構造課題。v7.5に実際に採用されたものだけ説明更新し、未採用は限界・後続課題として区別。v8開発をRP-025に自動追加しない。

## 5. 分担・引渡し
RP-025通常チャットは編集・表示設計・要約・依頼書・統合判断、Claudeは計算・技術・独立検算、Workは実装・検証・固定納品、管制は全体調整、Ownerは政策裁定・実機・正式公開・Termux main push。既存成果を自己回収し重複計算を避ける。依頼書はwork/chatgpt-handoff、Claude成果はwork/claude-handoff、Work成果はwork/chatgpt-handoffへ固定格納。個別原本、Manifest、実バイトSHA-256・サイズ、固定再取得、Termux手順。隔離worktree限定safe.directory対策、既存未追跡資料維持。公開後Pages実動作確認。RP-023／旧M19–25 HOLD、M24完了、RP-024完了を維持。新M-25開発と旧HOLDを混同しない。追加管理工程・一律再査読を設けない。正式採用・main書込み・公開はOwner承認に従う。
