# B12-5 再現手順

Python 3.12・Git。固定B12-2の再現手順でB11-4ランナー、F1コード、固定キャッシュおよび2つの固定作業木を準備する。B12-2～4の診断計算は省略する。B11-5の実際の格納先は rp024-b11-5-corrected-integration-20261218。以下では SPE 作業木ルートから実行する。

```sh
set -eu
D="$(pwd)/handoff/rp024-b12-5-common-income-consumption-20261219"
mkdir -p "$W/base" "$W/b125-out"
git archive 15845e17ac8a7af3274d75662b5246eadc05a52d:handoff/rp024-b11-5-corrected-integration-20261218 |
  tar -xf - -C "$W/base"
python3 -B "$D/Run_Common.py" --engine "$W/engine" --f1 "$W/f1" --cache "$W/cache" --trees "$W/trees" --work "$W/b125-off"
python3 -B "$D/Run_Common.py" --engine "$W/engine" --f1 "$W/f1" --cache "$W/cache" --trees "$W/trees" --work "$W/b125-on" --common-income
python3 -B "$D/Analyze_Common.py" --engine "$W/engine" --base "$W/base" --cache "$W/cache"   --off "$W/b125-off" --on "$W/b125-on" --out "$W/b125-out"
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

各指定作業ディレクトリに既存の実行原本がある場合は、対応する実行呼び出しを省略できる。共通構造のON/OFFとVAT介入の内部比較は別軸。実行コードは既存の固定ランナーに小さな管理差分を挿入する。各モードの挿入内容は Patches.json 系原本に記録。

Manifestは自身とSHA256SUMSを除外する。SHA256SUMSはManifestを含み自身を除外する。事後取得では両台帳を含む各原本の実バイトSHA-256とサイズを格納前と照合する。
