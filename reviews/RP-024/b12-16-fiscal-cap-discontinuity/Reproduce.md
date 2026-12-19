# B12-16 再現手順（静的診断。新規ネイティブ実行なし）
1. 固定Commit（B12-14 `4305016a…`、B12-12 `2812582f…`、Claude B12-15 `ec8f9ded…`、B10-4 `c8c7f178…`、監査 `78572e9…`）を取得し、B12-14・B12-12・B12-15の原本を空ディレクトリへ展開（Manifest/SHA256SUMSで照合）。リポジトリは `git show` で固定Run.py・Settings.json・監査Frames_Settings.json・Report.mdを読むため、上記コミットを含むcloneが必要。
2. `python3 -I Code/Diag16.py <B12-14> <B12-12> <B12-15> <repo> <out>`（数秒）。
3. 事前宣言: 台帳との再構成差の許容 絶対1e-6、零判定1e-9。F6の0.2兆円は診断用の分類閾値（恒等式の許容ではない）。
4. 出力: Results/Checks.csv（22項目）ほか。初回の検算側の誤りは Logs/Checker_initial_notes.log。
Manifest.csvはSHA256SUMS・自身を、SHA256SUMS.txtは自身を一覧しない。
