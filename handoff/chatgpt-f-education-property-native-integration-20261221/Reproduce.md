固定Work `abc6e030ae7a0d40fea0dc307afb63f356dcf345` のResultsを固定比較に使用する。同Workの再現手順で得た医療控除46%ネイティブ出力ディレクトリを照合入力に使う。Claude固定 `8db247795e12df8838dc208c6c310f3f73373fc8` の配布物はSHA256SUMSと照合する。

```bash
python Code/Screen.py /path/to/MAIN /path/to/fixed/Results Results
sha256sum -c SHA256SUMS.txt
```

`Native_Posting_Inventory.csv` は固定ネイティブ清算明細から集計。公開比較のAnnual.csvは前回CSVと実バイト同一。新規適格額の空欄は未同定を意味する。
