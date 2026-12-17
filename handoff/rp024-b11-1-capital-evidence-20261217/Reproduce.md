# B11-1 再現手順

Python 3 と openpyxl を用いる。成果ディレクトリで `python Analyze.py` を実行する。出力CSV/JSONは同ディレクトリに再生成される。元データの置き場を変える場合は `python Analyze.py /path/to/raw /path/to/b10` と指定する。モデルの import やSPEランナーの起動は不要。JIPの抽出原本は Sources.csv のURLから再取得し、`python JIP_Extract.py /path/to/jip2026_4.xlsx` を実行。

- `raw/` の内閣府データの元ファイル名と正確なURLは Sources.csv に記録した。取得日はいずれも2026-12-17 JST。千円・億円との混同を避け、SNAは十億円÷1,000、社会資本は百万円÷1,000,000で兆円に換算。
- 固定B10から抽出した入力は `b10/` に収録。比較コードには年次原本の5キーと実質GDPだけの抽出CSVを渡す。Sources.csv の固定URLで原本を取得し、同梱コード `Extract_B10.py` で3経路分を作成できる。
- 統計の年次表は比率を小数で出力する。列自体に `pct` が付く実質残高増減率だけ百分率。純形成は投資から減耗を引く。資産別の減耗は同一版の総形成から純資本取引を引く。年次率の平均と候補の比（CFC/GDPの平均÷期首K/GDPの平均、または形成/GDPの平均÷CFC/GDPの平均）は区別する。
- `Supplementary_Observations.csv` は公表表・図・リリース本文からの数値抜粋。URL・表を Sources.csv に付した。実績、統計上の推計残高、条件付き費用見通しを区別。
- Manifest.csvは自分自身およびSHA256SUMS.txtを除く全原本を列挙。SHA256SUMS.txtはManifest.csvを含み、自分自身を除く。パスは成果ディレクトリ基準。
