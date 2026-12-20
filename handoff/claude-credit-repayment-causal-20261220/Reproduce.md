# 再現手順

固定入力:Work統合納品 `a320bbb394858f738b69968c6d28e82e601bfc77`(`handoff/chatgpt-financial-agent-native-integration-20261220/`)を `git archive` で作業ディレクトリ `W` に展開(raw.githubusercontent.com不可のためGit経由)。依頼書 `ffabb50f757d62d838e94d55b69ac15ab5d70008`。

```sh
D=$PWD                       # 本納品ディレクトリ
W=/abs/path/to/W/handoff/chatgpt-financial-agent-native-integration-20261220
python3 -I -B $D/Code/check_inputs.py $W /abs/path/to/spe_git_repo $D/Data/Input_Sources.csv   # 入力実バイトをGit blobと照合
python3 -I -B $D/Code/analyze.py $W $D/Results                                                # 原因分解・診断・Checks.csv
python3 -I -B $D/Code/tests.py $W/Integration/Code $D/Results $D/Data                          # 人工試験・手計算ベクタ
python3 -I -B $W/Code/Check_Credit_Contract.py $W/Integration/Code --candidate               # Work修正の維持確認
(cd $D && sha256sum -c SHA256SUMS.txt)
```

実行時間は合計約10秒。Work納品のネイティブ年次計算(約80秒/ケース×連鎖ステージ)は再実行していない(限定STOP、Report参照)。
Manifest.csvは自身とSHA256SUMS.txtを、SHA256SUMS.txtは自身を列挙しない(SHA256SUMSはManifestを含む)。
