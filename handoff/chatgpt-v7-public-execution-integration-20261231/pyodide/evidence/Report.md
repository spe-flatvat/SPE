# Engine v7.0 Pyodide代表実行の検証

実装固定コミット `972c058cc4282af76cf76b595837d3dc7406e492`。Engine v7.0正式main `d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74`。公式期待値は `fe09cb5fd21de88af6df832cdb941cc21f6db590` の固定年次CSV。

Linux Chromiumのlocalhost環境で標準SQ・複合リスク・非労働成長0%・対日支払50%・R100を実行した。実効設定は生成した固定Specと一致。2026〜2055年度の30行を出力し、画面のCSV Blobから実データを取得した。Python側の終了コードは0、STOPなし。Workerから出力原本 107 点の返却を確認した。

| 観測 | 結果 |
|---|---:|
| 初期化と依存取得 | 25.5秒 |
| 計算工程 | 446.2秒 |
| 2055年度 実質GDP | 460.415232兆円 |
| 2055年度 実質家計可処分所得 | 233.454837兆円 |
| 公式期待値との実質GDP最大絶対差 | 5.68434188608e-14兆円 |
| 公式期待値との実質家計可処分所得最大絶対差 | 1.13686837722e-13兆円 |

実質GDPで1e−9兆円を超えた年度は0、実質家計可処分所得では0。個別の年次差は [Annual_Comparison.csv](Annual_Comparison.csv)、画面から取得した出力は [Annual_Browser.csv](Annual_Browser.csv)。比較した系列は実質2系列。ネイティブとの構造同等性、全ケース、Android・その他の実機、GitHub Pagesは未検証。

試験Chromiumに実行環境のHTTPSプロキシ用設定を適用した。取得資源は既存Service Workerの固定サイズ・SHA-256検証を通した。
