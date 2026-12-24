# 独立実行と公開UI候補の再生成

M22直接起動基盤 `9a96881749a195dc739e938c9da17b8ba026c015` とClaude累積納品 `c64723b3e3292865cafb41636e4f48ad60c0d6de` を取得する。

```bash
git init fixed-sources
m22_pin=9a96881749a195dc739e938c9da17b8ba026c015
claude_pin=c64723b3e3292865cafb41636e4f48ad60c0d6de
git -C fixed-sources fetch --depth=1 https://github.com/spe-flatvat/SPE.git "$m22_pin" "$claude_pin"
mkdir inputs
m22_path=handoff/chatgpt-m22-integrated-runtime-20261224
claude_path=handoff/claude-m22-cumulative-integration-20261225
git -C fixed-sources archive "$m22_pin" "$m22_path" | tar -x -C inputs
git -C fixed-sources archive "$claude_pin" "$claude_path" | tar -x -C inputs
m22="$PWD/inputs/$m22_path"
claude="$PWD/inputs/$claude_path"
(cd "$m22" && sha256sum -c SHA256SUMS.txt)
(cd "$claude" && sha256sum -c SHA256SUMS.txt)
```

Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0。M22の requirements.txt と Reproduce.md で環境を準備する。下記の delivery は本納品ディレクトリ。既存同条件のM22生出力のパスを reference に設定する。対応原本が手元にないときは、M22の Compare.py を使って固定WorkのSHA-256との照合結果を別途残す。

```bash
bash "$m22/Setup.sh" native-run
bash "$delivery/Code/Run.sh" native-run "$claude" local-logs
mkdir final-results
python -B "$delivery/Code/Verify.py" native-run/runs "$reference" "$claude" final-results
python -B "$delivery/Code/Build_Work_Annual.py" native-run/runs "$claude" final-results/Work_Annual.csv
python -B "$delivery/Code/Make_Data.py" final-results/Work_Annual.csv "$claude" final-results
python -B "$delivery/Code/Build_UI.py" final-results/UI_Data.json Comparison_Standalone.html
node "$delivery/Code/Test_UI.cjs" Comparison_Standalone.html
```

6実行は共有Gitを使うため逐次。累積差分は固定基盤への一括適用。全候補OFFではSQ/F/N3を同一条件で比較し、FのCLR単独・両診断は別条件に置く。候補への切替は Code/Run.sh のプロファイルに従う。既存の排他・引受照合ガードを維持する。生CSVは実行先で照合する。

単体HTMLはダウンロード後にローカルで開く。データ差替えは UI_Data.json の schema 1 とケースID・指標IDを維持して Build_UI.py を実行する。数値は年次の確定値のみ。欠測は null。別環境・別モデル版・機構感度はケース属性で区別する。
