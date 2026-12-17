# 限定原因解析の再現

Python 3標準ライブラリとGitを使用。モデルは起動せず、固定年次出力だけを読み取る。以下は固定オブジェクトを取得済みのSPEリポジトリで実行する。

```sh
D=handoff/rp024-b11-f1-f3-causal-diagnosis-20261218
W=$(mktemp -d)
mkdir -p "$W/b11" "$W/b10" "$W/claude" "$W/result"
git archive 3357cf16337a575635fbfd8dbcb4204b20fb874e:handoff/rp024-b11-4-integrated-full-series-20261218 | tar -x -C "$W/b11"
git archive e841d10f4fe7cec66b3bd996be29101a9c3ab445:handoff/rp024-b10-5-integrated-full-series-20261216 | tar -x -C "$W/b10"
git archive fd12536c2b0c62aec205c057358f58bfeb3e8e67:handoff/claude-rp024-b11-independent-check-20261218 | tar -x -C "$W/claude"
python3 "$D/Trace.py" --b11 "$W/b11" --b10 "$W/b10" --claude "$W/claude" --out "$W/result" > "$W/result/Execution.log"
for F in A_N3_Summary.csv F1_Trace.csv F2_Trace.csv F3_Trace.csv Validation.json Execution.log; do
    cmp "$D/$F" "$W/result/$F" || exit 1
done
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

`Manifest.csv` は自身と `SHA256SUMS.txt` を除いた個別原本のサイズとSHA-256を記録する。`SHA256SUMS.txt` は自身を除き、Manifestを含む。固定コミットからの事後照合では両台帳も格納前の実バイト、サイズ、ハッシュと直接比較する。

F2の2054年賃金・拠出の説明例にのみ、B11-4実行時に保存済みの `work/native/B113_reallocation__A_NEGATIVE_M05/Annual_BASE.csv` を補足使用した（SHA-256 `9d815841d57a3d2da6ab15188f6421cdfec1fabbefe73163c1f0cff44231bcaa`）。補足入力は上の再現手順の依存ではない。前年GDP、翌年の営業余剰代理、上限、決裁は固定年次・投資台帳で確認できる。
