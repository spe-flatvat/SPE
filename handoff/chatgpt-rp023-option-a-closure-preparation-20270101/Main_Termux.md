# Owner Termux格納手順案

現段階は候補。現行Workflowに従う限定レビューの完了後、Ownerが格納対象5点の最終版とmain基準を確定してから実施する。レビューで修正が生じた場合は、修正を反映した別の固定版と対応する索引を使う。mainが進んでいる場合は現行差分への影響を確認して基準を再確定する。

## SSH接続と入力

TermuxでGit・OpenSSH・coreutilsが利用できる端末を想定。利用するGitHubアカウントの認証と当該リポジトリの権限を確認する。SSH初回接続のホスト鍵はGitHubの公表値と照合する。既存作業に影響しない新規ディレクトリを使う。以下は同じBashセッションで順に実行する。

```bash
set -euo pipefail
read -r -p 'Owner確定済み最終成果Commit: ' rp_payload
read -r -p 'Owner確定済みmain基準Commit: ' rp_base
[[ "$rp_payload" =~ ^[0-9a-f]{40}$ && "$rp_base" =~ ^[0-9a-f]{40}$ ]]
rp_root=$(mktemp -d)
rp_handoff=handoff/chatgpt-rp023-option-a-closure-preparation-20270101
git clone --filter=blob:none --no-checkout git@github.com:spe-flatvat/SPE.git "$rp_root/repo"
cd "$rp_root/repo"
git fetch --filter=blob:none origin main "$rp_payload"
test "$(git rev-parse refs/remotes/origin/main)" = "$rp_base"
git switch --detach "$rp_base"
git show "$rp_payload:$rp_handoff/SHA256SUMS.txt" > "$rp_root/SHA256SUMS.txt"
rp_paths=(docs/Workflow.md docs/DecisionLog.md docs/ProjectRoadmap.md specifications/ProjectStatus.md specifications/RPInventory.md)
for rp_path in "${rp_paths[@]}"; do
  mkdir -p "$rp_root/Candidates/$(dirname "$rp_path")"
  git show "$rp_payload:$rp_handoff/Candidates/$rp_path" > "$rp_root/Candidates/$rp_path"
done
awk '$2 ~ /^Candidates\// {print}' "$rp_root/SHA256SUMS.txt" > "$rp_root/candidates.sha256"
test "$(wc -l < "$rp_root/candidates.sha256")" -eq "${#rp_paths[@]}"
diff -u <(printf 'Candidates/%s\n' "${rp_paths[@]}" | sort) <(awk '{print $2}' "$rp_root/candidates.sha256" | sort)
(cd "$rp_root" && sha256sum --strict -c candidates.sha256)
for rp_path in "${rp_paths[@]}"; do
  cp "$rp_root/Candidates/$rp_path" "$rp_path"
done
git add -- "${rp_paths[@]}"
git diff --cached --check
diff -u <(printf '%s\n' "${rp_paths[@]}" | sort) <(git diff --cached --name-only | sort)
git diff --cached
```

Ownerが差分・Markdown・状態整合を確認する。続く操作はOwnerが正式格納を決めた時点で実行する。mainへの通常のfast-forward pushを使用し、保護設定が拒否する場合はその設定に従う。

```bash
git fetch --filter=blob:none origin main
test "$(git rev-parse refs/remotes/origin/main)" = "$rp_base"
git commit -m 'docs: close RP-023 by Owner decision and amend Workflow'
rp_main=$(git rev-parse HEAD)
git push origin "$rp_main:refs/heads/main"
```

## 固定版を事後取得して照合

検証用リポジトリを別に作成し、SSH経由でmainと固定コミットを取得する。そのコミットがmainに含まれ、格納後の5原本が承認時の索引と一致することを確認する。

```bash
git init "$rp_root/verify"
git -C "$rp_root/verify" remote add origin git@github.com:spe-flatvat/SPE.git
git -C "$rp_root/verify" config remote.origin.promisor true
git -C "$rp_root/verify" config remote.origin.partialclonefilter blob:none
git -C "$rp_root/verify" fetch --filter=blob:none origin refs/heads/main:refs/remotes/origin/main
git -C "$rp_root/verify" merge-base --is-ancestor "$rp_main" refs/remotes/origin/main
for rp_path in "${rp_paths[@]}"; do
  mkdir -p "$rp_root/verify/Candidates/$(dirname "$rp_path")"
  git -C "$rp_root/verify" show "$rp_main:$rp_path" > "$rp_root/verify/Candidates/$rp_path"
  test "$(wc -c < "$rp_root/verify/Candidates/$rp_path")" -eq "$(wc -c < "$rp_root/Candidates/$rp_path")"
done
(cd "$rp_root/verify" && sha256sum --strict -c "$rp_root/candidates.sha256")
printf 'Verified main commit %s\n' "$rp_main"
```

上記の一致を確認してから、通知案の正式main固定コミット欄を更新する。
