# 再現手順

固定Work `4960804e9e0aeae5214c5362e6540e3b0b181e25` の再現手順で、共通法人税までの `stages/bank_cb` と固定計算環境を組み立てる。作業ルートは前回出力から分離する。元のステージはOFF比較用に保存する。Python 3.12、NumPy、SciPy、pandas、openpyxlを使用。

```bash
for f in AgentYear NativeROW; do
    patch --fuzz=0 -d stages/bank_cb -p1 < "$delivery/Code/$f.patch"
done
cp "$delivery/Code/"{PersonalTax,n3_tax}.py stages/bank_cb/
for policy in SQ F N3; do
    SPE_PERSONAL_TAX=COMMON bash Run.sh "$policy" COMMON "${policy}_PERSONAL"
done
for mode in LABOR FIN BOTH HALF COEXIST; do
    SPE_PERSONAL_TAX="$mode" bash Run.sh N3 COMMON "N3_$mode"
done
SPE_PERSONAL_TAX=COMMON bash Run.sh SQ COMMON SQ_REPEAT
SPE_PERSONAL_TAX= bash Run.sh SQ COMMON SQ_OFF
# 別ルートに保存した適用前ステージで同じ設定を実行する。
bash /path/to/original-stage/Run.sh SQ COMMON SQ_BASE
python -B "$delivery/Code/Collect.py" runs /path/to/fixed/Results /path/to/new/Results /path/to/original-stage/runs/SQ_BASE
```

固定Claude `204fd07f7fef144dd237e46ff573306aa9b0d80e` の納品で `sha256sum -c SHA256SUMS.txt` と `python -B Code/tests.py` を実行する。ネイティブ境界試験は、本作業の `stages/bank_cb` と固定FCEの `Code` を `PYTHONPATH` に指定し、`SPE_PERSONAL_TAX=COMMON python -B "$delivery/Code/Test.py"` で実行する。旧債優先は識別済み家計所得税の既存未払について2027年以降に適用する。

`Results/Annual.csv` と単体HTMLは既存14系列の固定結果と新規の確定年を収録。新規系列の差分は共通個人税の3系列では対応する固定共通法人税系列を、N3税制診断では新規のN3共通個人税系列を基準とする。

保全照合は、固定納品コミットを空bareリポジトリに取得し、`Code/Verify_Custody.py BARE COMMIT LOCAL PREFIX RECEIPT` で行う。
