# SPE M21-4｜main収納・固定依存保全

**main収納およびmain事後照合完了。指定保全タグ2本は未作成。M21収納作業の総合判定は未完了。**

main固定収納Commitは `2d168a8bc17e6879d3fa1614e0159568514729c6`。固定main基準 `792e9d9012a844f50e1433d29ca0393c601a700f` を親とし、GitHub連携で通常のfast-forward更新を行った。M21-2の候補を同版の適用スクリプトで展開し、候補185原本と補助資料9件を追加した。補助資料の正確な一覧はStorage_Manifest.csvとMain_Diff.tsvを参照。

空bareにGitHubから固定収納Commitを深さ2で事後取得した。185原本と補助資料9件すべての実バイトSHA-256、サイズ、Gitモード、blob IDが一致。不一致0。既存main151件のblob・モードも基準と完全一致。M20基準13件、正式政策、publicを含む。取得8秒、照合0.46秒。Remote_Refs.logでGitHub mainが固定収納Commitを指すことを確認した。

M21-3の90原本を固定GitHub版から取得。Manifest/SHA256SUMS掲載の期待値を照合し、自己非列挙の値は固定Git原本から記録した。M21-1の385件とM21-3の追加52件を統合し、437件の固定Git実バイトSHA-256・サイズを照合した。追加52件はM20掲載33件、両台帳外19件。重複・不一致0。追加分は固定参照として保全資料に記録した。全実行経路の依存閉包は未確認。

## タグと到達性

| 承認済みタグ | 対象SHA | GitHub状態 |
|---|---|---|
| m21-rp024-storage-source-1 | 4305016a334931046fbdf53a4e77c7fc1b417581 | 未作成 |
| m21-rp024-storage-source-2 | 548623a1661add542f991f569b8e2e7f4aa84a49 | 未作成 |

既存同名タグがないことを確認し、標準Gitのatomic pushを試行した。Git CLIにGitHub認証がなく `could not read Username ... terminal prompts disabled` で終了した。使用可能なGitHub連携のref更新はブランチ用で、タグ作成操作は備わっていなかった。事後のGitHub参照一覧でも2タグは未作成。既存main、既存タグ、現行作業枝から36＋21＋17の群別74行（重複を除く63コミット）が到達可能であることを確認した。タグ候補自体の祖先包含は確認済み。作業枝の整理に対する指定タグでの保全は未達。

## 引継ぎ

収納済みB12-12/14のコード・経済モデル・HTML原本は候補と同一。M21-3の代表60年次実計算・UI検査を再利用した。OFF最小実行の背景比較列は補足実行で確認済み。B12-16注記4点、F A南海の財政回復補足、B12-12丸めFAIL1と既存Finding、未較正、平時ON再利用、Android実機未検証、外部依存を収納資料に記録した。正式採用、調整・再計算、Acceptance、Finding Close、DecisionLog、Freeze、public反映、保護設定変更は未実施。RP-023／M19–25 HOLD、RP-024 PENDING、M20固定基準・名目アンカーHOLD、B12-7留保、N/C3対象外、R4繰延を維持する。
