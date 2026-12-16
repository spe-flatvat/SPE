# B10-4 再現手順

SPEリポジトリのルートでPython 3.12とGitを使用する。B10-3の固定入力と、そのネイティブ依存Commitを取得できるチェックアウトを使う。初回と再開時は出力先を分け、計算キャッシュだけ共有できる。

```sh
D=handoff/rp024-b10-4-fiscal-crisis-resilience-20261216
W=/tmp/spe-b104
mkdir -p "$W/runs" "$W/result"
for mode in OFF ON LOW HIGH P3OFF P3; do
  python3 -B "$D/Run.py" --repo . --scratch "$W/cache" \
    --out "$W/runs/$mode" --mode "$mode" > "$W/runs/$mode.log" 2>&1 || exit 1
done
python3 -B "$D/Build.py" --repo . --runs "$W/runs" --output "$W/result"
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

OFFは既存枠を適用する政策準拠対照。ONは代表9系列の有限追加発行診断。LOW/HIGHは複合3系列の年額・累積枠を同時に0.5倍・2倍にする。P3OFF/P3は外部価格参照3%の複合3系列を同率で比較する。ON/OFFは参照2%。3%平時比較には固定B10-3の同率平時を使用する。比較・検証の対象はネイティブ出力のBASE系列。

Manifestは両台帳を除くファイルの実バイト数とSHA-256を記録する。SHA256SUMSはManifestを含み、自身を除く。B10-3の固定原本を別途取得済みの場合、Run.pyとBuild.pyに `--fixed-copy` でそのディレクトリを指定できる。
