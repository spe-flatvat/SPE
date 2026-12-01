# SPE｜Colab実行成果 限定独立検算（Claude）

2026-12-01 / DRAFT / 読み取り専用の限定独立検算。対象原本・main・ChatGPT側・Colab側のbranchは変更していない。Acceptance・Finding Close・DecisionLog更新・Freeze・Canonical化・補正実装は行っていない。RP-023／M19–25 HOLD、RP-024 PENDINGを維持。

## 対象（完全SHA）
- 依頼書: `153b61efe3352e22ae4126257e2dd84fd4464419`（work/chatgpt-handoff）
- 主対象: `d771c5749234010cf9a4da13d4fa2d1945fc7eb0`（work/colab-handoff）`handoff/colab-handoff-20261201-result/` の5原本。完全SHAは `git ls-remote` で解決し、取得できた（依頼書の取得不能状態は解消）。
- 基準: `cd441e1c24d79ebd0ea9eb718081bf201deeed68`（baseline-consolidation）、`235d6e78e4c57d5335a26d8abe0da9429b3462a8`（統合比較・年次原票）、上流11Commit（validation_summaryが参照）。
- 既存検算（再利用）: `120e8232…`（共通経済財政）、`f864780f…`（ChatGPT版HTML）。

## 総合判定
- **CSV3原本・HTMLの数値・表示動作: PASS_WITH_LIMITATIONS**（数値差異0）。
- **Colab実行証跡: NOT_VERIFIED（限定）**。validation_summary.jsonは基準のValidation.jsonと同一内容で、Colab固有の実行記録を含まない。reference側121件の実バイトは固定上流と一致した。
- **推計妥当性: NOT_VERIFIED**（計算の一致は全国推計の妥当性を意味しない）。

実行証跡の確認（JSON申告の読み取り）と、Claude自身による実バイト検証・独立再計算は区別した。

## 結果の要約
| 区分 | 結果 |
|---|---|
| 取得・保全 | 5原本のサイズが報告値と一致（47,334／3,393／354／15,855／77,112）。実バイトSHA-256を記録（`Manifest.json`）。送信元の期待SHAは無く、送信元同一性の証明ではない |
| validation_summary.json | `validation` が基準 `cd441e1c` の Validation.json と完全一致。11段 PASS_BYTE_MATCH・121/121はJSON上の申告として確認。reference側121のsha256・サイズを、固定上流11Commitの実バイトと照合し **121/121一致** |
| Colab実行情報 | 終了コード0、6m2.255s、Python 3.13.18、openpyxl 3.1.5、/content、Drive未マウントは5原本に記録なし → **NOT_VERIFIED**。Notebook・実行ログ・再生成121原本は未格納 |
| Key years CSV | 252行（3政策×3条件×4主体×7年）、重複0。756セルを 235d6e78 の年次原票から抽出し **全一致**（許容1e-9相対） |
| 累積CSV | 36行。実質GDP・PBの30年合計、対SQ差、2055年末の条件付き債務の216値を年次原票から**独立再集計して全一致**。235d6e78 の Cumulative_Comparison とも180値一致。条件A一般政府の抽出CSV（3行）は全条件CSVの対応行と同値 |
| HTML | 埋込936値をCSVと小数2桁丸めで照合し全一致。実Chromeで全フィルタ状態（条件4×主体5=20状態）を、デスクトップ1280px・モバイル390pxで、表示行2,304件をCSVと照合し全一致。JSエラー0、外部通信0、横溢れなし |
| 項目数 | 検算37項目: PASS 24、INFO 8、FINDING 1、NOT_VERIFIED 4（`Check_Results.csv`） |

## 指摘
- **X1（要修正候補）** HTMLに「DRAFT／非採用推計／全国推計の妥当性は未検証」の注記が一つもない。11月29日版にはあった。N3のPB（2055年C+146.29兆円）が、課税基盤未校正の推計であることを示さずに読まれる。数値は正しい。
- **X2（制約）** validation_summary.json は基準の検証記録と同一で、Colabで実際に再生成した証拠にはならない。regenerated側の121原本は独立に確認できない。
- X3〜X5（情報）: 単位ラベル（兆円年／名目の単純合計の区別がない）、N3条件付き債務が2031年以降一定（元原票でも同値）、Key years選定基準の記載なし。詳細は `Discrepancies.md`。

## 既存指摘の影響（D1–D6、V1・V2）
D1・D2・D4は今回の3指標に影響なし。D3は主系列のみ使用のため影響なし。D5は整合（累積はフロー合計と期末債務のみ）。D6は対象外。V1は該当なし（説明文自体がない）。V2は、本検算がColab成果（CSV・HTML）に対することを明記した。

## 未検証・限界
- Colab実環境の独立再実行・実行ログ・Notebook・再生成121原本。11段の全面再実行は依頼書の指示どおり行っていない。
- Android実機・Safari・印刷表示（Chromeのみ）。
- 推計妥当性（N3の所得課税差はSQ所得税の143%で、全国課税基盤は未校正のまま）。

## 必要な修正（実装はしていない）
1. X1: ヘッダ直下に、DRAFT・非採用・全国推計未検証の注記を追加する。
2. X2: Notebook・実行ログ・実環境情報と、再生成原本のsha256一覧を成果に追加する。
3. X3: 単位注記（兆円年、名目単純合計）を追記する。

## 成果物
`Report.md` `Independent_Check.py` `Browser_Check.py` `Check_Results.csv` `Coverage.csv` `Discrepancies.md` `Browser_Check_Results.json` `Evidence_Browser_Desktop_1280.png` `Evidence_Browser_Mobile_390.png` `Manifest.json`（各ファイルの実バイトSHA-256・サイズ）と、push後の `Custody_Verification.json`。再現は `Independent_Check.py`（引数: 5原本ディレクトリ、235d6e78、cd441e1c、上流を取得済みのgit clone、出力CSV）と `Browser_Check.py`。ZIPなし。
