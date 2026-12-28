# 段階A 公開UI先行整備

現行B0の本線24ケースを使うオフライン比較HTMLを生成した。初期表示は非労働成長−0.5%、複合、本線P、名目GDP、家計発生可処分所得。選択可能な計算条件は成長2×危機4×政策3。指標・年次表・累計／2055年度の表示と、初級・中級・上級の既存固定版案内を備える。公開時の案内リンク先は未確定。

- `Comparison_Hatsuyume_B0.html` をブラウザで直接開く。
- `Comparison_Template.html` がUI本体、`B0_Data.json` が固定B0データ。変更承認後の再組立ては `python Build_Standalone.py Comparison_Template.html B0_Data.json Comparison_Hatsuyume_B0.html`。
- 原本は固定UI `e82196b1b5090fc305cba56c11797c3f647e49c1` と固定年度CSV `41c9527c85c7afd6355f8e0b524db9d84d7c0643`。両ファイルのサイズとSHA-256が各固定Manifestに一致し、埋め込み系列をCSVと照合した。
- `UI_Verification.json` にオフラインChromiumの390px・1280pxの検証結果を収載。STOP・欠損ケースを他のケースで埋めず、年次欠損は表の欠損表記とグラフの途切れで表示する。
- `Owner_Decision_Preliminary.md` に先行独立検算とClaude報告に基づく暫定裁定材料を収載した。

段階Bは未実施。固定依頼書に従い、22:35 JST以降の利用枠回復を目安とする。M24 COMPLETEDと現行B0固定計算基準、RP-024 PENDING、RP-023／旧M19–25 HOLDを維持。Version 1.0の最終採否と公開承認は未裁定。
