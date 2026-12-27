# 再現手順

```bash
W=/tmp/aq; mkdir -p $W/pkg
git archive origin/work/chatgpt-handoff handoff/chatgpt-m22-integrated-runtime-20261224 | tar -x -C $W/pkg
P=$W/pkg/handoff/chatgpt-m22-integrated-runtime-20261224
bash $P/Setup.sh $W/root            # 固定ソース437件を照合
D=handoff/claude-m24aq-cumulative-integration-20261227
rm -r $W/root/stages/bank_cb && cp -r $D/Runtime/bank_cb $W/root/stages/bank_cb
bash $D/Repro_Code/run_batch.sh $P $W/root $D $W/store 2     # Config/Jobs.txt の33ケース。中断後は同じ命令で再開
export PYTHONWARNINGS=ignore
(cd $D && python3 -I -B Code/analyze_aq.py aggregate $W/store . \
  && python3 -I -B Code/checks_aq.py final $W/store . \
  && python3 -I -B Code/tables_aq.py ../claude-m24ap-social-insurance-comparison-20261227 \
  && python3 -I -B Code/profile_aq.py)
```

`analyze_aq.py aggregate` は納品フォルダの `Data/` と `Ledger/` に書く。固定納品を上書きしないよう、写しの中で実行する。

環境：Python 3.13.18、numpy 2.5.3、pandas 3.0.5、scipy 1.18.1、openpyxl 3.1.5。

`Data/Switches.csv` 以外の対応表（`Policy_Correspondence.csv`、`RP024_*.csv`、`Column_Mapping.csv`）と `UI/`・`Data/Relabeled/` は、本文書の作成時に一度だけ作った写し・対応表である。
