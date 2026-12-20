# 再現手順
前提：Python3、標準ライブラリのみ。入力は固定Commit（fa1bacd4／f6739ac6／6d68061c／30ad8493）を `git archive` で展開したディレクトリ（既定 `/home/claude/ext8`、タグ fa1・f67・w6d68・c30a）。
1. `python3 -I -B Code/check_inputs.py <repo> <inputs_dir> Data/Input_Sources.csv` → 17/17 IDENTICAL_TO_GIT_BLOB
2. `python3 -I -B Code/tests.py` → 25 PASS／1件（T15）は宣言許容を7e-13超過（開示）。Data/Hand_Vectors.json はH1〜H9を初回実行前に固定、H10は追加（開示）。
3. `python3 -I -B Code/analyze.py <inputs_dir> <この配布ディレクトリ>` → Results/*.csv、42件（PASS 31／INFO 11／FAIL 0）。別ディレクトリへの再実行は`cmp`で完全一致。
4. Data/Observed_BOJ_Financials.csv は追加取得（日銀公表ページのWebFetch要約、出所と注意は Logs/Checker_initial_notes.log）。
5. Manifest.csv／SHA256SUMS.txtは自己を含まない（SUMSはManifestを含む）。本Commit SHAは文書に埋め込まない（自己参照除外）。
