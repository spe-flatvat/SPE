# 再現

固定Work `9f8fc7fefc258e79d6c65655498ced1e7eadf495` の Reproduce.md に従い、C1統合ステージまで構成する。今納品の AgentYear.patch を適用し、tax_policy.py をステージへコピーする。作業ルートにこの納品を `result` として置き、Run.sh を作業ルートへコピーする。前回のM21ランタイム・固定依存を同じパスから参照する。

```bash
patch --fuzz=0 -d stages/bank_cb -p1 < result/Code/AgentYear.patch
cp result/Code/tax_policy.py stages/bank_cb/
cp result/Code/Run.sh .
for p in SQ F N3 OFF; do bash Run.sh "$p"; done
bash Run.sh SQ SQ_REPEAT
python3 result/Code/Collect.py runs result/Results
(cd result && sha256sum -c SHA256SUMS.txt)
```

Python 3.12、pandas、NumPy、SciPy、openpyxlを使用。単体HTMLをローカルブラウザで開く。データは同じ年次表から生成し、欠損年を生成しない。納品CSVのうち、収束の最終残差資料や照合ログは確認用原本。
