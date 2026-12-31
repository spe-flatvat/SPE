# Engine v7.0 比較UI照合

Claude固定報告 `01827768a64b899ac1a9da32101719894b5e9166` の `handoff/claude-v7-final-independent-20261231/`。UI定義、2027〜2055年度集計、2026年度初期値を含む独立年次表を取得し、同版のSHA台帳に照合した。

2027〜2055年度174点は `data/UI_Indicators_Annual.csv`、2026年度6点は `data/Annual_Independent.csv` を使用。名目所得、price_level、実質GDP、実質所得を180年次で照合。実質所得の最大絶対差は 4.946×10⁻⁷兆円で、参照CSVの丸め範囲内。2026年度のモデル基準価格は初期GDPデフレーター600÷580を用いる。

HTML埋込とJSONの一致、0%初期表示と−0.5%切替、各条件の3政策描画、D/Sの既存名目系列と追加実質系列をNodeの比較UI検査で確認。Android実機は未確認。
