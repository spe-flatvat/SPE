# Claude受領・接続手順

1. Work固定納品Commitの本ディレクトリを個別取得し、`sha256sum -c SHA256SUMS` を実行する。続いて `python verify_sources.py` を実行し、公式原本の全バイトとサイズを出典台帳に照合する。公式配布元から欠損補完する場合は `--download-missing` を追加する。配布元の版が変わった場合、旧版の代替として採用しない。
2. Python、openpyxl、Popplerのpdftotextが利用できる状態で `python extract.py` を実行する。生成された `Data/N1.csv` から `Data/N6.csv` と `Diagnostics/` のハッシュを再照合する。資料名、年度・暦年、単位、表内位置を保って取り込む。空欄は欠測。全国と県、国内産出と家計支出、階層の合計と内訳を加算しない。
3. M24c固定版から `handoff/claude-m24c-f-taxbase-source-integration-20261225/Overlay/FBaseInput.py` と `handoff/claude-m24-policy-consistency-f-decomposition-20261225/Overlay/tax_policy.py` を同じ一時ディレクトリへ取得し、`python verify_adapter.py /path/to/adapter` で既存アダプタの入力検証だけを行う。EDU上限のファイルは診断専用。M24cのY2・Y3b・Y4bは維持する。
4. `Identification.csv` の接続先を照合する。EDUは現行家計消費の内訳として既課税の対価を重複除去してから接続する。RENTは帰属家賃・事業用・既課税用途を判別して接続する。LANDは家計消費の単純なシェア切出しを適用せず、譲渡とサービスの台帳区分が先。MEDは補てんと控除の別勘定、金融は既存Fの除外とSQ・F共通基準の維持が必要。
5. 正式入力として使用可能な `OBSERVED_BASE` 行は現時点で0件。アダプタは空表を拒否するため、正式入力CSVは生成していない。N1〜N6 CSVは実装の照合・接続設計に使用し、識別条件を満たすまでエンジン既定OFFを維持する。
