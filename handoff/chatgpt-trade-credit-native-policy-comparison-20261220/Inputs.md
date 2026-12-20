# 入力固定台帳

| 原本 | Commit |
|---|---|
| Owner依頼書 | `ced1a0f75fe4aa068c472581864cb11cca95d1f2` |
| 前回Work（S1〜S4と2049年停止） | `ee3748d3b7bdfb17350e9ef580d3cef01332b45d` |
| Claude取引信用診断 | `4feba6c2aab384d67518f1e62f7a1c421aac8498` |
| 横断評価（既存成果参照） | `0bdf12b3a2782ad640d001abbd2d1d2a68a5cb2f` |
| 銀行・中銀M1統合 | `73bc878fe4c00d0fda068fac2730950023f0463f` |
| M21固定依存元 | `2d168a8bc17e6879d3fa1614e0159568514729c6` |

固定M21台帳437行のサイズとSHA-256をGit blobから照合して実行環境を復元した。`Fixed_M21_Dependencies.csv` は同台帳の原本。旧Workの成果とClaude診断のSHA256SUMSも照合した。前回の未サンプリング年次・試行ログは作業ディレクトリから回収し、固定版の年次表と照合に使った。横断評価の全件再検証は行っていない。
