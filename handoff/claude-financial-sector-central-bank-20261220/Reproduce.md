# 再現手順
前提：Python3、標準ライブラリのみ。入力は固定Commit（224d4358／6d68061c／57fc912c／0e3a1b1d）の展開ディレクトリ（既定 `/home/claude/ext6`、タグ w224・w6d68・w57f）。
1. `python3 -I -B Code/check_inputs.py <repo> <inputs_dir> Data/Input_Sources.csv` → 21/21 IDENTICAL_TO_GIT_BLOB
2. `python3 -I -B Code/tests.py` → 28/28 PASS（Data/Hand_Vectors.json は初回実行前に固定）
3. `python3 -I -B Code/analyze.py <inputs_dir> <この配布ディレクトリ>` → Results/*.csv、38件（PASS25／INFO13／FAIL0）。別ディレクトリへの再実行は`cmp`で完全一致。
4. Manifest.csv／SHA256SUMS.txtは自己を含まない（SUMSはManifestを含む）。
自己参照の除外：本Commit SHAは文書に埋め込まない。許容誤差は事前宣言（観測照合1e-6兆円、保存則1e-9）で変更していない。
