# SPE｜11月29日基準成果集約・Colab移管準備
発出日：2026-11-30
Status: OWNER APPROVAL REQUIRED FOR EXECUTION（Ownerによる作業依頼発出後に実行）
Repository: spe-flatvat/SPE
Branch: work/chatgpt-handoff
成果格納先: handoff/chatgpt-baseline-consolidation-20261130/

## 1. 目的
11月29日までのF・SQ・N3共通経済財政基盤を、Milestone先行格納候補および開発用Colabへの移管元となる一つの実行単位に集約する。既存結果の閲覧だけでなく、上流計算から比較結果生成までの再実行を可能な範囲で接続する。今夜の作業はこの集約に限定し、政策改善や全国課税基盤校正は後続add-onとする。正式Milestone格納・Colab実環境構築そのものは今回の対象外。

## 2. 固定起点
以下は主要起点であり、依存関係は各固定版のDependencies、Config、Manifest、Run.py等から自己回収する。最新branchへの無断置換は禁止。
| 成果 | 固定Commit | handoff配下ディレクトリ |
|---|---|---|
| 共通指標 | 8a8edb403b960cceb535f9b70461646e9374c229 | chatgpt-f-sq-n3-common-indicators-20261123 |
| F家計統合 | 89e5ee2eead0f1b846d33ed0c315168fc461ceb9 | chatgpt-f-middle-class-integrated-20261123（実際のパスを固定treeで確認） |
| F最新実装 | 3d3507e2df9218a6bbda587e9b8b0c0d423ae2ac | chatgpt-f-latest-integration-20261125 |
| 名目実質接続 | 2d8cb85878c931d9d127755af6d2eb336c04c04d | chatgpt-common-price-nominal-real-20261125 |
| 共通リスク動学 | 586cceb2a86c66265237a3616b92dc78f506c786 | chatgpt-common-risk-dynamic-20261125 |
| N3償還配分 | 08d9bddce5bf310e7caf107f70ddf363c341dfa7 | chatgpt-n3-redemption-allocation-20261125 |
| 共通財政基盤 | a6387536959966f1e5a027286065fcb9355439e5 | chatgpt-sq-common-fiscal-20261126 |
| SQ自律財政 | f6861604ce1107a42247b6407b877f704798c744 | chatgpt-sq-fiscal-completion-20261126 |
| F共通財政 | 1239343bd128b60ecdb3ed646df88c48b739363f | chatgpt-f-common-fiscal-20261129 |
| N3共通財政 | 0e815dbe6d3731124f07249b6a02ae9a76b9ca8c | chatgpt-n3-common-fiscal-20261129 |
| 統合比較 | 235d6e78e4c57d5335a26d8abe0da9429b3462a8 | chatgpt-common-economic-fiscal-comparison-20261129 |
| Claude独立検算 | 120e823254818624f2813f6be983af12e5d84f88 | claude-common-economic-fiscal-verification-20261129 |
| HTML | ef860ee81ede3098b9aafcd76df719b37ad146fd | common-visual-report-20261129 |
| PDF/MD | 97fbf7c3e640d0cfb0a360f85087a46ce9173c04 | claude-f-sq-n3-common-economic-fiscal-report-20261129 |
| HTML独立検算 | f864780f7ba49f56f62f68adb8428de9188ae8c9 | claude-chatgpt-visual-report-verification-20261129 |

## 3. 実行指示
1. 固定原本・推移的依存を取得し、必要な実行コード、入力、設定、参照統計、基準結果を集約する。既存の相対パス・Git固定オブジェクト参照を調査し、必要最小限の接続変更のみ行う。元の原本は変更しない。原本コピーと変更した接続コードを区別する。報告書・検算証拠は固定リンク参照でもよいが、実行必須依存は取得可能な形で確保する。
2. 集約ディレクトリを起点とする共通実行入口（Run.py等）と依存ライブラリ一覧、実行手順を生成する。既存ランナーを再利用し、汎用フレームワーク、add-on管理機構、全面リファクタリングは行わない。Git履歴が必要なら固定オブジェクト取得手順を明示し、単独ディレクトリだけで動作するとは誤称しない。秘密情報・認証情報を格納しない。
3. 新規出力先を使用して実行する。可能な限り上流マクロ・政策・財政からF/SQ/N3の2026–2055年、A/C/P2/D/P2主系列を再計算し統合比較まで接続する。既存CSV読込による統合再現と上流新規計算を明確に区別する。既存感度は実行可能な範囲で再利用・再現し、未接続は明示する。計算式・入力値・政策条件を変更しない。既存固定版の同一条件結果と照合し、差異があれば原因と影響範囲を記録する。2055 C/P2の実質GDP F686.428/SQ672.548/N3 627.804、PB -58.902/-21.832/+146.287、条件付き債務2110.841/1825.353/1348.664兆円は丸め済み参照値であり、実際の照合は原本精度で行う。
4. 基準版の未校正・N/A・非採用条件を保持する。ClaudeのPASS_WITH_LIMITATIONSとNOT_VERIFIED、D1–D6、HTML V1/V2を固定参照で明示し、今回は補正しない。既存PASSは再利用し、全面独立再検算を新設しない。
5. 成果を指定handoffディレクトリに格納し、固定Commitから事後取得して原本の実バイトSHA-256・サイズを照合する。保全記録追加後の最終Commitと検証対象Commitを区別する。ZIPは禁止。取得不能・実行不能は該当部分だけSTOPとし、可能な集約・実行・引渡しを続行する。

## 4. 成果物
- 実行可能な集約ディレクトリ（既存構造を優先、engine/inputs/runners/results等の名称は任意）
- 共通実行入口、依存ライブラリ一覧、README.md（実行コマンド、固定依存、Colab移管時の残課題）
- Manifest.json（取得元Commit・パス・格納先・実バイトSHA-256・サイズ・原本/変更区分）、依存関係一覧
- 実際の再実行結果、照合記録、Report.md（新規計算・統合再現・未接続の区別）、保全記録
- 固定比較レポート・独立検算への参照
既存成果の再利用を優先し、重複コピーは実行上必要な範囲に限定する。

## 5. 権限・終了条件
Owner発出後、指定handoffへの生成・実行・検証・書込み・保全を一括実行する。main、Claude側branch、既存固定原本、正式Milestone、DecisionLog、Acceptance、Finding Close、Freeze、Canonical化は変更しない。RP-023／M19–25 HOLD、RP-024 PENDING維持。追加承認・レビューを自動新設しない。
終了報告は実際の集約範囲、実行入口とコマンド、上流再計算範囲、比較結果、未達・制約、固定Commit・取得リンク・保全状態を簡潔に示す。実行できなかった部分を計画書で代替して完了としない。CUSTODY PASSは固定版事後取得と実バイト一致の確認範囲に限る。
