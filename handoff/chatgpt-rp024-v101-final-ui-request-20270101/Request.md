# SPE RP-024｜Version 1.01 最終UI修正・固定納品
Status: OWNER-AUTHORIZED / LIMITED UI CORRECTIONS
基準納品: e9fc16bdb66e70c76a93ecc4a70b81dc1ee7e079
対象: handoff/rp024-aftercare-public-integration-20270101/
main基底: beb6ec990dbaf051b4b4aa64d31455f7b952a48c
正式Engine v7.0、正式値、既存Acceptance、RP-023／旧M19–25 HOLDを維持。

## Owner実機確認と修正
Android Chrome・Termux隔離worktreeでF −0.5% 複合リスク30年実計算完走。画面証拠: 2055 GDP379.740、所得216.308兆円、30年最大絶対差GDP9.81e-6、所得2.51e-4兆円、内部CSV12/108一致。CSV/JSON原本は未受領。実行ボタンは動作するが無効に見える配色。その他Ownerから追加指摘なし。
1. 現行版表記を Version: 1.01、Last Updated: 2027-01-01 に統一。Engine v7.0維持、歴史的初夢版記録は変更しない。
2. COMPARE冒頭を平時・複合リスクのカードまたは表、共通条件の簡潔な表に整理。内部変数SPE_RISK_CASE、SPE_RISK_INVEST_PRICE、SPE_RISK_RECONは折りたたみ技術詳細へ。既存12ケース、19指標、要約、累計、環境差、仮想危機・非予測注記維持。
3. SIMULATEの初級固定グラフを計算前に表示しない。計算完了後に実計算グラフ・年次表、正式固定値との重ね合わせを表示。CSV/JSON保存維持。
4. 中級設定はモバイル縦配置、固定条件は無効プルダウンでなく表。旧UI感度設定は「現在利用できない設定」等に変更。追加需要の対日支払比率の厳密な定義を正式Engine・既存設計資料から確認し、一般向け短文をCOMPARE/施策比較/中級に整合して追加。支払主体・対象・残余処理は証拠のある範囲のみ。未確認は明記、推測で補わない。設定値変更禁止。
5. 開始・中断ボタンの有効/無効状態を明確な配色とコントラストで区別。待機・準備・計算中・中断・異常・完了の表示を明確化。Run.py等内部名は技術詳細へ。完了・中断・異常時も実測経過時間を保持し分秒表示、再実行時にリセット。主要結果を読みやすく表示し、指数表記の差・内部CSV一致数等は折りたたみ詳細へ（削除しない）。
6. Android Chrome統合画面でF −0.5%完走確認済みと記載。他ブラウザ（iPhone Safari等）未確認を明記。GitHub Pages実配信確認前という開発段階表記は一般向けから外し、公開後確認事項として報告に残す。全ケース・全環境確認済みと誤認させない。
7. 上級に施策比較リンクを追加。Notebook固有でない初級グラフ説明や個別政策結果は施策比較参照に集約。Notebook/Colab/Linux導線と実環境未検証注記維持。
## 実装・納品
計算エンジン、固定ランナー、入力資産、正式値は変更しない。共通ナビ、Analytics、ライセンス維持。対応Markdown/HTML同期。390px実ブラウザ確認が可能なら実施し、開始/停止/完了・経過時間・結果表示を短い模擬試験で検証、既存実計算PASS再利用、長時間再計算不要。未確認範囲明示。
handoff/rp024-v101-final-ui-20270101/ に実際の統合公開資材、更新Manifest/SHA台帳、修正検証報告、Install.py、Main_Termux.mdを固定納品。固定Commitから再取得し全点サイズ・実バイトSHA照合。既存main基底からの適用を検証。Termuxの隔離worktreeでdubious ownershipが発生したため、対象パス限定safe.directory設定を手順に含める。既存worktree・未追跡資料を破壊しない。main書込み・正式公開はOwnerのみ。追加開始承認不要。拒否操作の再試行・迂回禁止。
