# RP-024固定成果の収納と再現入力

B12-12は政策準拠OFF、B12-14は有限危機資金調達の診断ON。ONの平時9系列270年次はOFF再利用。比較UIと計算原本は各収納先にある。前提・留保は Interpretation_Notes.md を参照。

| 固定成果 | Git commit |
|---|---|
| M21-1 収納台帳と取得手順 | dcfe525cb13314b87cbbb111fb47e4d76c8499df |
| M21-2 収納候補と適用手順 | 9df40257b19c90e827d4c134b1722d855d1ea643 |
| M21-3 代表実行と追加依存 | 0c860ffa43dc6ea78fe3f2af31c4a92e4bf65aea |
| B12-12 政策準拠OFF | 2812582f56f0e9e2cf564cf3c00732934c14c6db |
| B12-14 診断ON | 4305016a334931046fbdf53a4e77c7fc1b417581 |
| B12-16 財政枠の注記 | 548623a1661add542f991f569b8e2e7f4aa84a49 |

Fixed_Dependencies.csv はM21-1の385件とM21-3で観測した52件を統合した437件。追加52件中33件はM20依存台帳に掲載済み。19件は両台帳外だった。得られた実行経路に基づく一覧で、全経路の依存閉包は未確認。

Python 3とGitを使用する。GitHubの固定commitを含むローカルGitからキャッシュを生成できる。依存が全ref取得後も欠ける場合は台帳の該当固定SHAを追加取得する。

```sh
git init --bare pins
git -C pins fetch --no-tags https://github.com/spe-flatvat/SPE.git \
  '+refs/heads/*:refs/remotes/origin/*' '+refs/tags/*:refs/tags/*'
python3 -B engine/rp024/storage/Code/Retrieve_Fixed.py pins --materialize cache
```

ネイティブ入口は、収納済みB11-4エンジンとB12-12/14 code配下のランナーを使用する。各ランナーは元の固定納品フォルダの平置き相対パスでManifest等を読む。元の納品フォルダを固定コミットから別領域へ展開し、キャッシュや固定作業ツリーを M21-2_Reproduce.md と M21-3_Reproduce.md に従って指定する。M21-3の元コードは上記固定Commit下の `handoff/claude-m21-3-storage-candidate-check-20261219/Code/` にある。

raw.githubusercontent.com が利用できない場合は、取得済みGit原本のバイトを供給するM21-3の `Code/shim/curl` をPATH先頭に置き、`SHIM_REPO` に固定コミットを持つGitリポジトリ、`SHIM_LOG` に要求ログの絶対パスを指定する。

M21-3の代表実行環境はPython 3.13.18、NumPy 2.5.3、pandas 3.0.5、Chromium 158.0.8127.36。固定成果の再現手順に記載のPythonは3.12。代表F・C−0.5複合のOFF/ON各30年次は数値差0。OFF最小起動では背景比較列が空、背景を含む補足実行で共通列の差が解消した。Android実機、平時ON直接計算、全動的経路、追加の較正は未検証。

Tag_Candidates.md と Tag_Coverage_Check.csv は保全refの対応根拠。現在の実在は `git ls-remote` で確認する。指定タグは source-1 がB12-14、source-2 がB12-16の固定SHAを指す。タグの保護設定と外部実行環境の可用性は別途残る。
