# 独立実計算・比較の再現

- 固定依頼 77b2192ae67bd4cb08ba691f9ac6fba7eff104ea、M24at 9266075115c45552bc2f370f5f7e429e30007606、Owner裁定 dab4ecf0838b437e76709522aa3de0eec46b3076。
- M22パッケージ 9a96881749a195dc739e938c9da17b8ba026c015 を固定版から展開して Setup.sh を実行。M24atの Runtime/bank_cb を、別の検算用ルートの stages/bank_cb へ展開する。
- M24arの前回独立原本は 4ff1e9c43e9f6155b2ab1e4fa2b3ff5ff014fff8、実行元の固定ソースは f3bdfe37b500424b39c769cb84410a768531dd45。Reuse_Eligibility.csv に前回原本の全CSV照合、ジョブ・入力・借り手側の余裕を記録した。参照原本を取得できない場合は、固定M24atジョブを当初環境で実行する。

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONWARNINGS=ignore
# D=M24at固定納品、P=M22固定実行パッケージ、R=検算用ルート、E=今回の納品フォルダ
bash "$D/Repro_Code/repro.sh" "$P" "$R" "$E/Jobs.txt" "$D/Config" 6 | tee "$E/Execution.log"
# OLD=M24ar独立実行の runs ディレクトリ
python "$E/Verify_Accounting.py" "$D" "$R/runs" "$E/Checks" $(awk '$2=="exit=0"{print $1}' "$E/Execution.log")
python "$E/Build_Comparison.py" "$D" "$OLD" "$R/runs" "$E"
python "$E/Check_Fiscal.py" "$OLD" "$R/runs" "$E"
python "$E/Build_UI.py" "$D" "$E"
node "$E/Verify_UI.js" "$E"
```

生出力は稼働環境の at-run/runs/X_<case>/ 以下にケース単位で保存。既存ケースを再試行する場合はディレクトリを退避し、対象行だけで再実行する。納品 Raw/ は信用審査、企業収益、数量・価格、貸借対照表、得られたソルバーログを個別保全。全CSVのハッシュは Checks/ のケース別JSONにある。未格納の独立生ファイルは同じ固定ジョブから再生成する。Claude固定側の全生出力は別原本として固定M24atの Raw/ から取得できる。
