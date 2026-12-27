# 再現手順（M24ar）

```bash
W=/tmp/ar; mkdir -p $W/pkg
git archive 9a96881749a195dc739e938c9da17b8ba026c015 handoff/chatgpt-m22-integrated-runtime-20261224 | tar -x -C $W/pkg
P=$W/pkg/handoff/chatgpt-m22-integrated-runtime-20261224
bash $P/Setup.sh $W/root            # 固定ソース437件を照合
D=handoff/claude-m24ar-final-comparison-20261227
rm -r $W/root/stages/bank_cb && cp -r $D/Runtime/bank_cb $W/root/stages/bank_cb
(cd $D && bash Repro_Code/run_batch.sh $P $W/root . $W/store 2)   # Config/Jobs.txt の81本。中断後は同じ命令で再開
export PYTHONWARNINGS=ignore
(cd $D && python3 -I -B Code/analyze_ar.py aggregate $W/store . \
  && python3 -I -B Code/checks_ar.py final $W/store . \
  && python3 -I -B Code/regress_ar.py $W/store ../claude-m24ap-social-insurance-comparison-20261227 \
  && python3 -I -B Code/tables_ar.py ../claude-m24aq-cumulative-integration-20261227 \
  && python3 -I -B Code/profile_ar.py && python3 -I -B Code/viewer_ar.py)
```

- 上の集計は `Data/`・`Ledger/`・`Results/`・`UI/` に書く。固定納品を上書きしないよう、写しの中で実行する。
- `Config/Jobs.txt` は `Code/jobs_ar.py` が M24aq と M24ap の固定ジョブ表から作る。格納した表が実行に使った版で、再生成では行内の切替の順序だけが違う場合がある（内容が同じなら上書きしない）。
- `Data/Copay_Effective_Share.csv`：`python3 -I -B Code/copay_effective.py <ランタイム内の f-common-endoflife-finalization-20261121>`
- `Results/Solver_Before_After.csv`：7件を「切替なし」と `SPE_WEDGE_SOLVER=ENDPOINT` で実行し、生出力を残した状態で `Code/solver_compare.py` を実行する。
- コードと入力のハッシュ：`Results/Frozen_Code_Inputs_SHA256.txt`（最終計算の開始前に記録）。
- 環境：Python 3.13.18、numpy 2.5.3、pandas 3.0.5、scipy 1.18.1、openpyxl 3.1.5。パッケージの `requirements.txt` の指定（numpy 2.3.5、pandas 2.2.3、scipy 1.17.0）とは異なる。
