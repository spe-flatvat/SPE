# SQ/F/N3 比較レポート(PDF版)

- 元データ: `handoff/claude-integrated-policy-comparison-20261211/`(Commit `affe0c8a1a71099c4fc5542af0058297a5e0aa17`)の Report.md、Reports/01〜08、Figures、RP024_Handoff.csv。数値は書き直さず、そのまま組版した。
- 構成: 表紙 → 総合報告書 → 付録A 分冊01〜08(横向き) → 付録B RP-024要点(40件の一覧)。全ページのフッターに「DRAFT・正式採用なし・M20固定成果不変・未収束系列は参考扱い」を表示。
- 再生成: `python3 -I Code/Build_PDF.py <元データのフォルダ> <出力先>`(python-markdown と headless Chrome が必要。フォント Noto Sans CJK JP)。
- PDFは生成日時が埋め込まれるため、再生成してもバイト一致はしない(内容は同じ)。
- 正式採用・Acceptance・Finding Close・Freeze・main変更・施策本文変更は行っていない。
- Manifest.csv / SHA256SUMS.txt は自身を列挙しない。
