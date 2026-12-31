# 構築・配置・確認手順

## 1. 依存

- 公開配信（利用者側）: 静的HTTPサーバー、Service Worker対応ブラウザ、`cdn.jsdelivr.net` と `files.pythonhosted.org` への接続
- 再構築: Python 3 と git のみ（追加パッケージ不要）

## 2. 再構築（公開リポジトリの固定版から）

```sh
git clone --filter=blob:none --no-checkout https://github.com/spe-flatvat/SPE spe-src
python3 -I -B build/Build.py --repo spe-src --out /tmp/simulate --fetch
diff -r /tmp/simulate public/simulate   # 差分なし
```

## 3. RP-024 への配置

1. `public/simulate/` の全ファイルを、サイトの `public/simulate/` へそのまま複写する（現在の `index.html` は案内ページなので置換）。
2. `release.json` に記載されたファイルと `sources/`・`derived/` は手で編集しない。変更は `build/` 側で行い、再構築する。
3. `index.html` と `app.js` は台帳対象外なので、表示の調整はできる。
4. 配置先の `../index.html`、`../compare/index.html`、`../docs/SimulateAdvanced.html` へのリンクを持つ。
5. 現行の案内ページにある共通CSSと解析スクリプトは引き継いでいない。必要ならRP-024側で追加する。
6. 配備は既存の GitHub Actions（`path: ./public`）を想定。Jekyllを通すブランチ配信では `__init__.py` が除外されるため使わない。

## 4. Termux での確認（Android、未実施の手順）

```sh
pkg update && pkg install git python
git clone --filter=blob:none --no-checkout --depth=1 --branch work/claude-handoff https://github.com/spe-flatvat/SPE spe-check
cd spe-check
git sparse-checkout set handoff/claude-pyodide-runtime-completion-20270101/public
git checkout work/claude-handoff
cd handoff/claude-pyodide-runtime-completion-20270101/public
termux-wake-lock
python -m http.server 8000 --bind 127.0.0.1
```

Android の Chrome で `http://127.0.0.1:8000/simulate/` を開く（`file://` や他端末のIPアドレスでは動作しない）。

確認項目:

1. 2つのグラフに固定公開値が表示され、「待機中」になる。
2. 「標準SQを実計算」で進捗が出る。「中断」で止まる。
3. 完了後、2055年度が実質GDP 460.415兆円、実質家計可処分所得 233.455兆円になる。
4. 固定公開値との最大差が 1e-12兆円未満である。
5. 年次CSVを保存できる。

所要時間とメモリの目安: PC版Chromiumで約2分、WASMヒープ約188MB。端末上の値は未測定。
