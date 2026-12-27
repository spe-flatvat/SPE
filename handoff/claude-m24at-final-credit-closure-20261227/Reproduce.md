# 再現手順（M24at）

```bash
W=/tmp/at; mkdir -p $W/pkg
git archive 9a96881749a195dc739e938c9da17b8ba026c015 handoff/chatgpt-m22-integrated-runtime-20261224 | tar -x -C $W/pkg
P=$W/pkg/handoff/chatgpt-m22-integrated-runtime-20261224
bash $P/Setup.sh $W/root            # 固定ソース437件を照合
D=handoff/claude-m24at-final-credit-closure-20261227
rm -r $W/root/stages/bank_cb && cp -r $D/Runtime/bank_cb $W/root/stages/bank_cb
export PYTHONWARNINGS=ignore
```

81本を最初から実行する場合は、固定納品を上書きしないよう写しで実行します（納品版の `Raw/` と `Logs/cases/*.done` があると実行済みとして飛ばします）。

```bash
cp -r $D $W/copy && rm -r $W/copy/Raw $W/copy/Logs/cases
bash $W/copy/Repro_Code/run_batch.sh $P $W/root $W/copy 2
cd $W/copy
mkdir -p $W/store
for t in $(cut -d' ' -f1 Config/Jobs.txt); do
  python3 -I -B Code/analyze_ar.py extract $W/root/runs $t $W/store
  python3 -I -B Code/checks_ar.py one $W/root/runs $t $W/store
done
python3 -I -B Code/analyze_ar.py aggregate $W/store .
python3 -I -B Code/checks_ar.py final $W/store .
python3 -I -B Code/tables_at.py ../claude-m24ar-final-comparison-20261227   # M24arの納品フォルダを指定
python3 -I -B Code/profile_at.py && python3 -I -B Code/compare_at.py ../claude-m24ar-final-comparison-20261227
mkdir -p Results/Case_Checks && cp $W/store/*.check.json Results/Case_Checks/
python3 -I -B Code/status_at.py && python3 -I -B Code/viewer_at.py && python3 -I -B Code/verify_ui.py
```

- 1本の実行は約2分、2並列で81本は約90分でした。
- 旧方式は `SPE_CREDIT_BASE` を外すと再現します。
- 固定したコード・入力のハッシュは `Logs/Frozen_Code_Inputs_SHA256.txt`、環境は `Logs/Environment.txt` です。固定ハッシュの対象は Runtime・Config・Repro_Code・差分です。集計・検査・画面のスクリプトはバッチ開始後に追加しました。
- `compare_at.py` の投資ゼロの判定は2030年以降です。
