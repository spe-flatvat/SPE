# 固定コミットからの事後取得照合

- 照合対象コミット：`69146abbf2aacac3c09e744b6ec94734c2380d47`（spe-flatvat/SPE、work/claude-handoff）
- 方法：GitHubから新しい作業フォルダへ取得し直し、実バイトのサイズとSHA-256を照合（自己点検。独立検算ではありません）
- Manifest.csv：14,223ファイル、不一致0。SHA256SUMS 照合OK
- Manifest に含まないのは Manifest.csv、SHA256SUMS、本ファイルのみ
- Manifest.csv SHA-256：`57df1453e43d138be9d2e652e5c734e85511c7339ac1153507c9ff82faad621e`
- SHA256SUMS SHA-256：`1a8c0edde9c485b7f599e2a1df64844d8509ab6949d4bf31b79d5bbaec75e4ef`
- 再利用原本（Reuse_Register.csv）：5,222ファイル、固定コミットの内容とのサイズ・SHA-256不一致0、欠落0（こちらは手元に取得済みの固定コミットのGitオブジェクトから照合）
