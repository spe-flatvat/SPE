# B3 3施策×3モデル 比較レポート（試験の現在地）

- 内容：Report.md（本文）、Report_B3_Three_Policy_Comparison.pdf（PDF版・5ページ）、Figures/（図4）、Tables/（表6、CSV）、Code/Build_Report.py。
- 元データ：B3固定Commit `a2a1e5956041482a1c015b6623b063c78bd98061` の `Annual_BASE.csv`／`Annual_FACILITY.csv`／`Annual_FEEDBACK.csv`／`Trace_FEEDBACK.csv`。表と図の数値はすべてコードで計算し、手入力していない。
- 再生成：`python3 -I Code/Build_Report.py <B3フォルダ> <出力先>`（matplotlib、python-markdown、headless Chrome、フォント Noto Sans CJK JP が必要）。PDFは生成日時が埋め込まれるため、再生成してもバイト一致はしない。
- DRAFT。正式採用・Acceptance・Finding Close・Freeze・main変更・公開は行っていない。順位付け・優劣判定・採用推奨は含まない。FACILITY／FEEDBACKは実証未較正の試験モデル。
- Manifest.csv／SHA256SUMS.txt は自身を列挙しない。
