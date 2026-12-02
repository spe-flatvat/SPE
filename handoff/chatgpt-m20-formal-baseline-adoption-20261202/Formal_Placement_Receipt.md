# SPE｜M20 正式格納・事後照合レシート

日付 2026-12-02 JST。mainの格納13原本およびDL-013は **CUSTODY PASS**。保持タグのリモート発行と正式格納版のColab再現は未完了。

- 正式main固定コミット `cd7034983ebf857f7f1b343e87b9d16bdaaef4a0`。承認前main `5804388482864af08204ba0d0e76a46206dacdbd` を唯一の親とし、14パスだけを反映。承認差分をローカルで適用したtreeとGitHub生成treeは `89c6731273fafcb20371b853fc9fc1bc247ff64f` で一致。
- Owner裁定 OD-M20-01〜05 は `9aa169cd9aff572c93961cfcb79df7fbd36ce54f` のレシートに固定。比較対象は `8641866a9012ed76ba093542a41b0cc4a2e6009c` のCandidate。OD-M20-05は今回限定のレビュー裁定。
- 新規bareリポジトリでGitHub mainと既存handoff 2系統を取得。固定mainから13原本とDecisionLogの14件すべてを承認候補と全バイト照合。固定12原本は集約元 `cd441e1c24d79ebd0ea9eb718081bf201deeed68` とも一致。既存handoff経由の41コミット・339原本を取得し、固定索引のサイズ・SHA-256と全件一致。
- 注釈付きタグ `m20-baseline-20261130-source` と `m20-baseline-20261130-claude-deps` はローカルで作成済み。GitHubへのatomic pushは認証ユーザーを取得できず失敗。GitHub連携には注釈付きタグ発行操作がなく、GitHubのブラウザは未認証。リモートタグの発行・保護・タグ経由の取得は未確認。現時点の代替取得経路は次項。正式READMEのタグ取得手順が成立するのはタグ発行後。
- 全11段の正式格納版再現は後続Colab。M20完了判定は保留。既存M19–25対象作業とRP-023はHOLD、RP-024はPENDING。政策の正式採用、全国推計妥当性、公開承認、既存HOLD対象のAcceptance・Closeは今回の裁定範囲外。

## 履歴の取得と保持タグの発行

タグ発行前でも、使い捨てcloneでGitHub mainと次の2ブランチを取得すれば固定依存が解決する。Colabでは正式格納固定コミットをcheckoutし、運用READMEのタグ取得・確認部分に代えて次のfetchを使える。

```sh
git fetch --no-tags origin refs/heads/work/chatgpt-handoff refs/heads/work/claude-handoff
```

リポジトリへのpushが認証済みの環境で、未発行を確認してから以下の2件を発行する。既存タグに競合があれば上書きせず、タグ型と指すコミットを確認する。

```sh
git fetch --no-tags origin refs/heads/work/chatgpt-handoff refs/heads/work/claude-handoff
git tag -a m20-baseline-20261130-source cd441e1c24d79ebd0ea9eb718081bf201deeed68 -m 'SPE M20 fixed development baseline source, 2026-11-30. OD-M20-04.'
git tag -a m20-baseline-20261130-claude-deps b1ef97216018c737e7675a9dced5b474ea457504 -m 'SPE M20 fixed Claude dependencies, 2026-11-30. OD-M20-04.'
git push --atomic origin refs/tags/m20-baseline-20261130-source refs/tags/m20-baseline-20261130-claude-deps
```

発行後、新規環境でタグをフェッチし、2タグが `tag` 型であること、peeled SHAが指定2件と一致すること、および41コミットへの到達性を確認する。

## 正式格納版の実バイト

| main パス | bytes | SHA-256 |
| --- | ---: | --- |
| `docs/DecisionLog.md` | 9369 | `a99ab18f3726fae8458536f4f405797694ae35c1fdeea76b1628c4ce480333e7` |
| `engine/baselines/f-sq-n3-20261130/GitRead.py` | 1055 | `3276dd135e4f961595c52ea2adf81540ac4a90d19bc84faed399cffc86e2daf6` |
| `engine/baselines/f-sq-n3-20261130/README.md` | 3521 | `ca7b97a780285d526b3e6d9717fd91f6eea1bda31305049f543cca740b5ed08c` |
| `engine/baselines/f-sq-n3-20261130/Run.py` | 9739 | `d8f435c23223bff45882779fcba773567597f02fd0d58f4b64156d88b5ee64d4` |
| `engine/baselines/f-sq-n3-20261130/Stages.json` | 1150 | `dc8f16a2a215fb9dfa211f9ad32574179137bc3ffba81dedf2b118b9b58c743c` |
| `engine/baselines/f-sq-n3-20261130/evidence/Custody.json` | 2687 | `174236666bb51e398aeecdb1c6cdc167731db61762f9ecbe23e7becb6930bfbf` |
| `engine/baselines/f-sq-n3-20261130/evidence/Dependencies.json` | 180165 | `3a3253272339e8c816108806e2e376aeec5bdbf9073a46a50cabfcfe71d41855` |
| `engine/baselines/f-sq-n3-20261130/evidence/Manifest.json` | 7782 | `2254e9db724e8a10af39524638686d4caa8fbea57a73e202450aa3491052191b` |
| `engine/baselines/f-sq-n3-20261130/evidence/README.md` | 2888 | `623d969a3dbb3cc702e4eadd0dbbfe6e5d580ff85d3d9133e412382e3186797a` |
| `engine/baselines/f-sq-n3-20261130/evidence/References.md` | 1861 | `f1a22033ed89f40b3d1217d033d57bfae1990c4a277c6a2990dfdfdeba0c6288` |
| `engine/baselines/f-sq-n3-20261130/evidence/Replayed_Main_Annual.csv` | 57435 | `682c515f70849580f5de2fe6543a580511c7f27669da59062e2f4b8f3b166064` |
| `engine/baselines/f-sq-n3-20261130/evidence/Report.md` | 3403 | `50b26037ab2e808f69e5167623aaf75f2c5cdd7d81c7fb2e978c3ea47fa334a1` |
| `engine/baselines/f-sq-n3-20261130/evidence/Validation.json` | 73381 | `cdd7172d3c41260f491b53aee8a1f6fe1458a577dd3555af3ac583527bf4a363` |
| `engine/baselines/f-sq-n3-20261130/requirements.txt` | 16 | `06d28d69e958deafb09f0a44fcae9b548f15e4debc14ebc39aad5f0934856fbf` |
