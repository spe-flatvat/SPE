# 再現手順
前提：Python3、標準ライブラリのみ。入力は固定Commit（f6739ac6／224d4358／6d68061c／30ad8493）を `git archive` で展開したディレクトリ（既定 `/home/claude/ext7`、タグ f67・w224・w6d68・c30a）。
1. `python3 -I -B Code/check_inputs.py <repo> <inputs_dir> Data/Input_Sources.csv` → 24/24 IDENTICAL_TO_GIT_BLOB
2. `python3 -I -B Code/tests.py` → 22/22 PASS（Data/Hand_Vectors.json は初回実行前に固定）
3. `python3 -I -B Code/analyze.py <inputs_dir> <この配布ディレクトリ>` → Results/*.csv、32件（PASS 23／INFO 9／FAIL 0）。別ディレクトリへの再実行は`cmp`で完全一致。
4. Manifest.csv／SHA256SUMS.txtは自己を含まない（SUMSはManifestを含む）。本Commit SHAは文書に埋め込まない（自己参照除外）。
許容誤差は事前宣言（観測恒等式1e-3、会計恒等式・再生一致1e-9）で変更していない。
