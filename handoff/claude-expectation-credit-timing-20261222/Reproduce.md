# 再現手順
1. `git show <commit>:<base><rel>` で Code/common.py の USED 15ファイルを `<inputs>/<tag>/<base><rel>` に展開（固定Commit: 依頼 7bce2c7a, 最新Work eea80393, 先行Work a8ba9631, 先行Claude e7fd424c）。
2. `python3 -I -B Code/check_inputs.py <repo> <inputs> Data/Input_Sources.csv`  → 15/15 IDENTICAL_TO_GIT_BLOB
3. `python3 -I -B Code/tests.py | tee Logs/tests.log` → 106/106
4. `python3 -I -B Code/analyze.py <inputs> Results`  （決定的。13表）
5. `python3 -I -B Code/checks.py <inputs> .`  → Results/Checks.csv（PASS 13 / INFO 6 / FAIL 0。analyze再実行のバイト一致を含む）
ネットワーク不要（制度根拠は Results/Sources.csv に静的に記録）。既存100系列の再計算・ネイティブ実行はしていない。
