# SPE 11月29日基準の再実行

Python 3.10以降、Git、Linux互換シェル、requirements.txt の依存が必要。実行環境は Python 3.12.14 / openpyxl 3.1.5。Gitのフル履歴から固定Gitオブジェクトを解決する。Colabでは /content 等のローカルストレージに複製し、Gitのworktreeを作成できる構成を使う。

```sh
git clone --single-branch --branch work/chatgpt-handoff https://github.com/spe-flatvat/SPE.git spe
cd spe
# BASELINE_FINAL_COMMIT には引渡しで提示された最終固定SHAを設定
git checkout --detach "$BASELINE_FINAL_COMMIT"
git fetch --no-tags origin 3c77eafc2073fdaba4c129164817d2f57c9421b9 da79ab621de27a1a2df8dd3edf050e4f02fac63a
git fetch --no-tags origin 120e823254818624f2813f6be983af12e5d84f88 97fbf7c3e640d0cfb0a360f85087a46ce9173c04 f864780f7ba49f56f62f68adb8428de9188ae8c9
baseline=handoff/chatgpt-baseline-consolidation-20261130
python -m pip install -r "$d/requirements.txt"
python -B "$d/Run.py" --root . --outdir ../spe-baseline-output
```

出力先は未作成のパスを指定する。3c77eafc と da79ab62 は実行依存として、その他の明示取得先は検算・PDF表示の参照として取得する。実行起点の固定SHAと例外的な作業ツリー固定は [Stages.json](Stages.json)、実際に参照した固定ファイルのサイズ・SHA-256・用途は [Dependencies.json](Dependencies.json)、段別の一致状態と次段が実際に読んだ再生成ファイルは [Validation.json](Validation.json) を参照。

実行入口が各段のコードを固定Gitオブジェクトから一時ディレクトリに原本のまま展開する。作業ツリーを直接参照する既存コードには、対応するツリーを別worktreeで提供する。上流が生成したファイルのうち固定原本に実バイトで一致したものだけを、既存ランナーの固定受領名で次段のGit読込へ渡す。その他の入力は従来の固定オブジェクトを読む。固定原票を使う読み込みと、下流が実際に使用した再生成ファイルは記録上区別する。段単位の異常は後続を続け、最終終了コード1と段別証跡に反映する。

比較結果の全CSVは実行先の `comparison/` に生成される。固定参照統計・政策原本・過去ケースの入力は履歴内に保持し、集約先に複製しない。A系列など一部段の既存設計は、上流の固定アンカー・既存ケースを入力として再利用する。

Colabへの残作業は、対象ランタイムでの依存導入・フルGit履歴の取得・worktree生成・実行時間の実測・出力の永続格納をノートブック実環境で確認すること。今回はLinuxでの実行と引渡しを行う。正式Milestone格納とColab実環境の構築はOwner依頼の対象外。
