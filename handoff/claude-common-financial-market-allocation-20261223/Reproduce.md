# 再現手順
1. 固定入力: Code/common.py の FIXED/USED に従い `git show <commit>:<base><rel>` で <inputs>/<tag>/<base><rel> に展開。
2. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv` → 47/47 IDENTICAL_TO_GIT_BLOB
3. 試験: `python3 -I -B Code/tests_fm.py`（62）と再利用13スイート（991）。
4. `python3 -I -B Code/analyze.py <inputs> Results`（決定的、15出力）
5. `python3 -I -B Code/checks.py <inputs> .`（Results/Checks.csv）
native再実行（未実施）には、固定Workの Reproduce.md 連鎖（64段）で bank_cb ステージと root Run.sh、依存437 Blob を用意する必要がある。
