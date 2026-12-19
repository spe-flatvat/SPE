# 再取得と抽出

Python 3、openpyxl、Popplerのpdftotext、HTTPS対応curlを用いる。納品フォルダで次を実行する。

```sh
sha256sum -c SHA256SUMS.txt
python3 Code/Verify.py
```

抽出し直す場合は独立コピーに Code/Extract.py を実行する。公式再取得は Source_Ledger.csv の raw_url をHTTPSで取得し、別領域に保存して bytes と sha256 を照合する。日銀の定常URLは更新されるため、同名でも照合に失敗したファイルは別公表版として扱う。納品の個別原本による固定版再生成にネット接続は不要。

Excelの値は openpyxl の data_only で読み、セル位置・原単位を保存した。空欄・記号は value 空欄と source_marker を保持し、ゼロ補完しない。PDFはpdftotext -layoutの表位置・行を保持する。財務省・厚労省の値は億円、内閣府の金額は10億円。日銀は億円。社人研は表ごとに億円または百万円。単位、暦年／年度、期末／フロー／調整、および制度部門を確認して使用する。抽出CSVの列座標が区分を表す場合は原表の見出しも併読する。

Source_Ledger.csv を出典・公表版・使用条件の索引とする。内閣府・財務省・社人研・厚労省はリンク先のPDL1.0と各例外を参照。日銀ファイルは出所を明記した非商用での提供。公式原本は無改変。抽出物はSPEによる選択・再配列であり原表の改変版として表示しない。再利用者は各発行元の条件に従う。

Manifest.csv は自分自身と SHA256SUMS.txt を除外。SHA256SUMS.txt はManifestを含み、自分自身を除外。両台帳を含む全納品原本は別の空bareから得た固定納品Commitのblobと照合する。
