# RP-024｜中級公開実行依存の分離結果

**判定　固定年次プレビューは部分納品可。中級実計算の公開配信はSTOP。**

## 実行経路と停止点

固定接続の `pyodide/Build.py` は先行の仮想FS台帳を引き継ぎ、正式Engine v7.0の差分適用済みランタイム143点と正式入力2点を接続する。旧台帳には6,246個の論理パスがあり、ローカル配信ペイロードで解決できるものは761件だった。論理パスは別名を含み、件数は物理ファイル数と異なる。差分5,485件の個別の必要性は未確定。旧台帳やこれらのパス一覧は納品に含めない。

Workerは版が一致する台帳を開き、内容アドレス付きの個別資産を遅延マウントする。Service Workerが配信資産をサイズとSHA-256で照合する。既存アダプターの `git cat-file blob` は仮想FS内の固定原本を直接読む。

固定共通ランナー `Model.__init__` は初期化時に、数値入力や実行コードの読込に加え、監査・引継ぎ文書や保全記録を `self.blob` で無条件に読む。ここで `git cat-file blob` が原本を取得し、サイズとSHA-256を記録する。固定先行Chromiumの標準SQ・0%の取得記録をローカル入力台帳と照合し、この経路の管理文書に対応する資産が実際に取得されたことを確認した。単なる拡張子やファイル名の推測ではない。対象外文書の本文は調査・納品に使用していない。

これらは経済変数への入力と区別できるが、既存実行経路では必須の証拠取得依存になっている。削除すれば固定原本読込が失敗し、ダミーへの差替えや読込処理の省略は原本同一性・証拠取得を損なう。公開実行依存の閉包は確定せず、公開実行台帳は生成していない。先行自動承認レビューは広範な管理メタデータの混入疑いで格納を拒否した。今回確認した事実は、旧台帳の過大な論理範囲と、この固定ランナーに管理資料への必須参照があること。旧台帳の拒否操作は再試行していない。

## 納品範囲

`public/simulate/` は先行固定の正式6ケース・360値を表示する中級固定年次プレビュー。公開用資材と管理用証拠を分け、配信JSは固定プレビューJSONのSHA-256を検証する。標準SQの実計算ボタンやWorker資産は含まない。ローカルの既存構築物は引き続き実行領域にあり、旧台帳を含む構築一式を配布対象としていない。

既存v7標準SQのLinux Chromium通期計算は446.2秒、STOPなし。実質GDP・実質家計可処分所得の正式値との差は最大5.68e−14・1.14e−13兆円。これは先行資材の証拠。今回の再計算は実施していない。固定年次プレビューはローカルHTTPと模擬DOMで検証。ブラウザ本体が利用できず実ブラウザでの描画を確認できなかった。新配信版のWorker起動・入力読込・通期実計算、Android、WebKit、他条件、GitHub Pages配備は未確認。

## 固定参照

- [正式Engine v7.0](https://github.com/spe-flatvat/SPE/tree/d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74/engine/m24_v7_candidate)
- [固定中級構築手順](https://github.com/spe-flatvat/SPE/blob/06a6f7264a7e1cb83f3f1a203bee064dbda20bec/handoff/chatgpt-v7-public-execution-integration-20261231/pyodide/Reproduce.md)
- [先行標準SQの実計算証拠](https://github.com/spe-flatvat/SPE/blob/06a6f7264a7e1cb83f3f1a203bee064dbda20bec/handoff/chatgpt-v7-public-execution-integration-20261231/pyodide/evidence/Report.md)
- [初級・上級の固定納品](https://github.com/spe-flatvat/SPE/tree/2f7551d2ac3fd8b29ab56810924403e186d971ef/handoff/rp024-v1-final-publication-20261231/)
