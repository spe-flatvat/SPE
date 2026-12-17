# B11-2 再現

Python 3.12、curl、tarを使用する。ネイティブランナーは固定B10-5、B10-4、B10-3、B3、B1と固定M20・旧災害曝露のデータを読む。以下は取得した作業木を一時ディレクトリ内へ展開する手順。成果物自体は個別原本で保全する。

```bash
set -euo pipefail
D="$(pwd)"
W="$(mktemp -d)"
chmod u+x "$D/git"
for pin in 6ffd83bb2ce4944ea59690b63e93aca1f6826c40 235d6e78e4c57d5335a26d8abe0da9429b3462a8; do
  mkdir -p "$W/trees/$pin"
  curl -fLsS "https://codeload.github.com/spe-flatvat/SPE/tar.gz/$pin" |
    tar -xz --strip-components=1 --no-same-owner -C "$W/trees/$pin"
  touch "$W/trees/$pin.ready"
done
python -B "$D/Run.py" --cache "$W/cache" --trees "$W/trees" --work "$W/run" --workers 4
python -B "$D/Analyze.py" --cache "$W/cache" --work "$W/run" --out "$W/analysis"
```

`Run.py` はB11-1固定JSONから入力を生成し、`Cases.json` と同じ精度で実行する。原本の固定GitHubパスを `Fetch.py` に収録。既定ではB10-5の依存台帳に登録済みの33原本をサイズ・SHA-256照合し、分析側はB10-5比較台帳を固定Manifestと照合する。ネイティブの一時作業木と成熟した原本は分離する。ネットワーク取得で不足する固定パスはコミット指定・原本名指定で回収する。失敗した未完ディレクトリを残す場合は別の `--work` で再試行する。

`Annual/` は年次結果・絶対水準比較、`Investment/` は資本と投資の勘定、`Fiscal/` は四部門勘定、`Recovery/` は複合ケースの施工・資金・残工事を含む。平時の施工・残工事・損傷は年次および投資勘定に収録。ケース別実行ログは `Logs/`。NativeのVAT_OFFはF固定残余の生成に必要な内部工程であり、件数には含めない。台帳の空欄は未出力・適用外、比率平均から2026年のゼロ形成・減耗を除外する。

`GDP_Decomposition.csv` は2順序平均によるmin(需要、供給)の会計的な差の分解、`Interaction.csv` は実計算した単独変更の加算残差。成長因子の容量差は対数平均で配分する。2055年と累積も `Series_Comparison.csv` と `Crisis_Summary.csv` で比較する。`Manifest.csv` は両台帳以外、`SHA256SUMS.txt` はManifestを含め自身を除く。照合は `sha256sum -c SHA256SUMS.txt`。

需給・復旧・財政が動くため、局所感度の差を加えた値と同時に変えた値の一致は仮定しない。条件A・Cの実質GDPが別の旧需要コアに依存する経路を維持する。
