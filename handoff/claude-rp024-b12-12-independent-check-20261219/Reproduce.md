# B12-12 独立検算の再現手順
1. 固定Commit（依頼 `4dab1383…`、B12-12結果 `2812582f…`、B11-5補正統合 `f2771411…`、B11-5単体版 `816ca616…`、Claude B12-11 `2048da1f…`、B12-11結果 `f2771411…`）をローカルcloneへ取得し、B12-12の68原本・B11-5補正統合・B12-11納品原本を各々新規の空ディレクトリへ展開する（SHA256SUMS照合）。
2. 作業ディレクトリ `in/` に T（B12-12原本）、B115（B11-5補正統合）、B11T（B12-11原本）、REPO（cloneのパス）をシンボリックリンクする。raw.githubusercontent.comが遮断される環境では、納品Fetch.pyが呼ぶ `curl` を `git show <commit>:<path>` に置換する代替を PATH に置く。
3. `Code/Run_Repro.sh` の順で、固定ランナー（Run_Full.py）・固定アナライザー（Analyze_Full.py）・固定UIビルダ（Build_UI.py）を無改変で各1回実行（約500秒、最大2並列）。
4. `python3 -I Code/Check12.py <in> Results`（自作の独立検算。納品コードは読み込まない）。
5. `python3 -I Code/Check_UI12.py <in> Results <Chromium headless shellのパス>`（390 CSS px・オフライン）。
6. 許容: 水準1e-6、指数・比1e-9、バイトは完全一致、報告4桁丸め照合±0.00051（2桁は±0.0051）。事後に緩めない。
7. 結果は `Results/Checks.csv`（86項目）・`Results/UI_Checks.csv`（16項目）。初期実行の失敗（自作側）は `Logs/Check_initial_runs.log`。
