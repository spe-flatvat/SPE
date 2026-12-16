# B10-1 再現手順

固定成果を取得したSPEのルートから、Python 3.12とGitで実行する。浅いクローンでは、`Fixed_Inputs.json`、`Native_Dependencies.json`、固定B9の実行手順が参照するCommit・Gitオブジェクトを取得する。B10-1は標準ライブラリを使用する。

```sh
D=handoff/rp024-b10-1-growth-capital-model-20261216
python -B "$D/Run.py" --repo . --scratch /tmp/spe-b10-cache --out /tmp/spe-b10-off --mode OFF
python -B "$D/Run.py" --repo . --scratch /tmp/spe-b10-cache --out /tmp/spe-b10-on --mode ON
mkdir -p /tmp/spe-b10-report
python -B "$D/Build.py" --repo . --on /tmp/spe-b10-on --off /tmp/spe-b10-off --out /tmp/spe-b10-report
```

上の出力ディレクトリは事前に存在しないパスを使用する。`Build.py` の出力ディレクトリはあらかじめ作成する。実行ログを得る場合は、各Runの標準出力・標準エラーをファイルへ保存する。ONとOFFの計算を同時実行できる。OFFは代表条件のB9マクロを動かす対照。既存ランナーが内部で生成するVAT_OFFとは別の分岐である。

同梱台帳を確認する場合は成果フォルダーで `sha256sum -c SHA256SUMS.txt` を実行する。`Manifest.csv` は計算・資料原本のサイズとSHA-256を収録し、`SHA256SUMS.txt` はこれらの原本とManifestを収録する。2台帳そのものはManifestの対象外。固定Commitからの受領照合では両台帳も原本とバイト比較する。
