# 標準SQ｜公開配信候補の分類・検証

前回の標準SQ完走・60値一致を維持し、試験台帳から開発専用の静的レビュー証拠と汎用管理マニフェストを除いた（5論理パス）。残した統計出典記録は府省の公開統計の取得元・サイズ・SHA-256を示す。財政ランナーがGFS原典の同一性を照合し、出典を出力するために用いる。解決済みランタイム、社会保障根拠セル、参照年次系列はコードが計算入力として消費するため、拡張子やファイル名では除外しなかった。

旧配信の2つのファイル台帳（200行、38行）は、固定ランナーが検査するコード5点と設定1点の計6行に限定した。元台帳のバイト照合と各行が指す実資産のサイズ・SHA-256を照合してから抽出した。旧来の開発経路は変更していない。候補の705論理パス・334個別資産・49,932,871バイトと8メタデータの実バイト照合を実施し、候補WorkerとService Workerの照合経路を維持した。

## GitHub格納結果

自動承認レビューは、候補 `public/simulate/inputs.json` をblobとして作成する操作を拒否した。内部ワークスペースの論理パス・ハッシュが残り、公開適否が確定していないという判定。拒否操作は再試行していない。公開台帳・配信ペイロードはGitHub未格納で、確定公開資材のTermux配備手順とRP-024組み込みは未成立。ここでの納品先は試験証拠のみ。

## 候補配信セットのChromium実測

標準SQ（非労働成長0%、複合リスク、対日支払50%、R100）の2026〜2055年が完走。ランナーの終了コード0、計算経過384.31秒。固定Python依存14件は先行のサイズ・SHA-256検証済み資産をローカル試験キャッシュに入れ、Service Workerが再照合した。GitHub PagesやAndroidでの起動は未確認。

正式公開接続資料の年次CSVと照合し、実質GDP・実質家計可処分所得とも30値一致（絶対許容差1e−9兆円）。最大絶対差は順に5.684341886080802e−14、1.1368683772161603e−13兆円。Workerが返した内部CSV107点はすべて正式計算コミット `41f11002c4629b8753d29b519f4144f3f080845a` の標準SQ生出力とサイズ・SHA-256・バイトが一致。正式側の108点目は納品台帳 `Manifest.csv` で、Workerの計算出力ではない。照合結果は個別一覧を参照。

## Termuxで固定証拠を照合

納品報告の固定コミットを `commit` に指定して実行する。以下は計算証拠の照合手順。

```sh
pkg install -y git coreutils tar
printf '今回の証拠固定コミット: '
IFS= read -r commit
stage=$(mktemp -d "${TMPDIR:-$PREFIX/tmp}/spe-sq-evidence.XXXXXX")
p=handoff/chatgpt-pyodide-runtime-separation-20270101
(
  set -e
  git init -q "$stage/repo"
  git -C "$stage/repo" fetch --depth=1 --filter=blob:none https://github.com/spe-flatvat/SPE.git "$commit"
  git -C "$stage/repo" archive "$commit" "$p" | tar -xf - -C "$stage"
  cd "$stage/$p"
  sha256sum -c SQ_Public_Evidence_SHA256SUMS.txt
)
```
