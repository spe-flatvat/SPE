# 固定納品の事後取得・実バイト照合

2026年12月29日（日本時間）。対象は [固定納品コミット](https://github.com/spe-flatvat/SPE/tree/2f3afd9b6d1a6975cf7cbd9b62c213b7c39680ba/handoff/chatgpt-post-m24-common-financial-independent-20261229) の成果物一式。指定保存先は spe-flatvat/SPE の work/chatgpt-handoff ブランチ内 handoff/chatgpt-post-m24-common-financial-independent-20261229/。

書込み後に、オブジェクト共有のない新規GitリポジトリへGitHub HTTPSから完全SHA指定で取得した。FETCH_HEADと指定SHAの一致を確認し、固定ツリーから対象ディレクトリを抽出した。ローカル原本のManifest、SHA256SUMS及びファイル一覧を基準に、取得後の全ファイルのサイズ・実バイトSHA-256を比較した。

**CUSTODY PASS。1,321ファイル、102,940,256バイト、不一致0件。** このうち新規生CSVは12ケース、1,276件、100,183,699バイト。以下は照合時の出力（SHA-256、バイト数、ファイル名）。

```text
files=1321 raw=1276 bytes=102940256 raw_bytes=100183699 mismatches=0
e31e941efa9952f107d4647ca0db4b6fd6fb6e2c01738a9b194344bfa86a5870  145573  Manifest.csv
72a315747c915a7cc55fda1d96fe1fecc9499332c974a43a49f5e8912b66f1a3  139531  SHA256SUMS
d9159b0a39bd1175695d363cf8b8f568c1dea6b8c5901c5a8606896d060a9d36  7861  Report.md
d3a56623d0c3f197585a82859eddfa27fff2033bd8640b38a1ce4dee8f0e9940  3476  Owner_Decision.md
```
