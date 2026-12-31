# Engine v7.0 公開接続｜Business Work・RP-024

Ownerによるmain格納後、その確定SHAを参照してください。格納先は既存手順に沿った `engine/m24_v7_candidate/`、公開上の版名は Engine v7.0 です。

| 公開面 | 接続先と確認事項 |
|---|---|
| 初級 | `Comparison.html` は自己完結型。既存RP-024に組み込む場合は `data/comparison-data.js` の D/S を同時更新し、グラフのキーを `real_gdp`、`household_income_real` に設定。0%で開始し−0.5%に切替。複合リスク、対日支払50%、R100の6ケースを使用。 |
| Pyodide中級 | 既存配信基盤の台帳を、同一main SHAの `Runtime/bank_cb/`、`inputs/`、`config/`、基底 `engine/m24_v1/` の固定依存に合わせて更新。実行入口、組立方法・依存版は `run.sh` と `Reproduce.md`。比較期待値は `data/Annual.csv`。ブラウザ実計算でケース条件と期待値を確認してから公開候補に接続。 |
| 上級・Notebook | 既存QuickStartから固定main SHAを取得し、新規実行ディレクトリで `Reproduce.md` に従う。基底・コード・入力のSHAを確認し、比較用の期待値・表示版も同一main SHAに揃える。 |

年次キーは `growth,policy,year`。率は比率で0と−0.005、政策はSQ／F／N3、年度は2026〜2055。CSVの追加列とJSONの追加キーは `household_income_real`。名目は従来の `household_income`（Dでは `household_accrual_income`）。D/Sのケースキーは `G0_CP_FINAL50_政策`、`GM_CP_FINAL50_政策`。従来系列とキーを保持し、JSONの `schema_version` は1。CSV空欄とJSON nullは欠測。

所得は発生主義の年度フローで、名目値をモデルのGDP系物価指数 `price_level` で除した兆円（モデル固定価格）。基準年度2026の初期物価は600÷580。Fの0%では還付実払いゼロで、2055年度の政府債務は両成長率でSQを上回る。N3純発行ゼロは政策目標で、−0.5%の2053〜2055年度は未達。海外外貨600兆円は無較正研究仮定で還流OFF。消費の比較には物価指数と系列範囲を併記する。

公開環境への差替え・公開承認はRP-024の別工程。
