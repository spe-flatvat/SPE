# M21-1 再現・自己回収手順

Python 3（標準ライブラリのみ）、Git。ネットワークから `https://github.com/spe-flatvat/SPE` へ到達できること（SHA指定のfetchが許可されていること）。新規計算・モデル実行は不要。

## 1. 納品物の取得（固定Commitは納品後のチャット報告に記載）
```sh
git init --bare m21chk && cd m21chk
git fetch --no-tags https://github.com/spe-flatvat/SPE <固定Commit>:refs/heads/chk
git archive chk handoff/claude-m21-1-storage-scope-20261219 | tar -x -C ../m21out
cd ../m21out/handoff/claude-m21-1-storage-scope-20261219 && sha256sum -c SHA256SUMS.txt
```

## 2. 固定依存・成果の自己回収と照合（385行）
```sh
python3 Code/Retrieve_Verify.py --inventory Results/Storage_Inventory.csv \
    --results /tmp/Retrieval_Results_new.csv --workdir /tmp/m21bare   # workdir は未作成/空
# 期待: commits: 36 fetch_ok: 36 / rows: 385 {'VERIFIED': 385}（終了コード0）
# 原本バイトも取り出す場合: --materialize /tmp/m21orig（未作成ディレクトリ。<commit>/<path> に書出し）
# カテゴリで絞る場合: --only-category DELIV_B12-14 など（複数可）
```
`--url` にローカルcloneのパスを渡すことも可能（ネット遮断環境）。`raw.githubusercontent.com` が遮断される場合でも、この手順はgit経由のため影響しない。

## 3. 台帳・検査の再生成（任意。固定コミットを含むlocal cloneが必要）
```sh
python3 Code/Build_Ledger.py --repo <local clone> --out <未作成でなくてよいが既存ファイルは上書きされず失敗する出力先>
python3 Code/B_Series_Status.py <local clone> /tmp/B_Series_Status.csv
python3 Code/Check_Ledger.py <local clone> Results /tmp/Checks.csv   # 期待: PASS 15
```
`Build_Ledger.py` は main固定SHA・B12-12／B12-14／B12-15／B12-16／B12-12検算・B11-4エンジンなど固定コミットが local clone に存在することを要する（`git fetch origin <SHA>` で取得）。出力は既存ファイルを上書きしない（`open(...,"x")`）。

## 4. 保全の規則
Manifest.csv（path,bytes,sha256）とSHA256SUMS.txt（sha256＋空白2つ＋path）は自分自身を載せない。SHA256SUMS.txtはManifest.csvを含む。Manifest.csvは台帳ファイル（SHA256SUMS.txt）を載せない。格納後は別領域で全原本の実バイトSHA-256とサイズを格納前と照合する。
