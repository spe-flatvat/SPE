# Owner Termux｜RP-024 Version 1.01

既存リポジトリの作業を保ったまま、専用worktreeで候補を確認します。GitとPython 3を使用します。固定納品SHAを受領報告から入力してください。

```bash
(
set -euo pipefail
cd /storage/emulated/0/Documents/SPE
git status --short
read -r -p 'Work固定納品SHA: ' delivery
[[ "$delivery" =~ ^[a-f0-9]{40}$ ]]
package=handoff/rp024-v101-final-ui-20270101
base=beb6ec990dbaf051b4b4aa64d31455f7b952a48c
git fetch --no-tags origin refs/heads/work/chatgpt-handoff
git merge-base --is-ancestor "$delivery" FETCH_HEAD
git fetch --no-tags origin refs/heads/main
[[ "$(git rev-parse FETCH_HEAD)" == "$base" ]] || { echo 'STOP main基底不一致'; exit 1; }
temp=$(mktemp -d)
# Termuxの所有権判定向けに、今回作る隔離worktreeだけを登録。
git config --global --add safe.directory "$temp/main"
git worktree add --detach "$temp/main" "$base"
cd "$temp/main"
git show "$delivery:$package/Install.py" > "$temp/Install.py"
python "$temp/Install.py" stage "$delivery"
git diff --cached --stat
printf '実機確認用worktree = %s\n' "$temp/main"
termux-wake-lock
python -m http.server 8000 --bind 127.0.0.1 --directory public
)
```

Chromeから `http://127.0.0.1:8000/` を開きます。

1. COMPAREで4条件、2つの指標選択、要約と29年累計の連動を確認します。詳細表は横へスクロールします。
2. SIMULATEで、待機時は結果が出ず、開始できるボタンと無効ボタンが見分けられることを確認します。開始直後に中断し、分秒の表示が残ることを確認します。F −0.5%のAndroid完走は既存証拠を使用します。追加で完走確認を行う場合は、実質GDP約379.740兆円・実質所得約216.308兆円、完了時間、結果グラフとCSV／JSON保存を確認します。
3. 上級ページでNotebookの取得とColabリンク、戻り導線を確認します。確認後、TermuxでCtrl+Cを押し、必要なら `termux-wake-unlock` を実行します。

Ownerが公開反映を承認し、同じ作業ツリーから格納する場合に次を実行します。既存Pages workflowがmainのpushで配備する場合、このpushが公開反映を伴います。

```bash
(
set -euo pipefail
read -r -p '表示された実機確認用worktreeの絶対パス: ' worktree
read -r -p '同じWork固定納品SHA: ' delivery
[[ "$delivery" =~ ^[a-f0-9]{40}$ ]]
cd "$worktree"
helper="$(dirname "$worktree")/Install.py"
base=beb6ec990dbaf051b4b4aa64d31455f7b952a48c
[[ "$(git rev-parse HEAD)" == "$base" ]]
git diff --quiet
python "$helper" verify "$delivery" "$(git write-tree)"
[[ "$(git ls-remote --exit-code origin refs/heads/main | cut -f1)" == "$base" ]] || { echo 'STOP main更新を検出'; exit 1; }
git diff --cached --name-status
git commit -m 'Install SPE RP-024 Version 1.01'
placed=$(git rev-parse HEAD)
printf '格納コミット = %s\n' "$placed"
python "$helper" verify "$delivery" "$placed"
git push origin "$placed:refs/heads/main"
git fetch --no-tags origin refs/heads/main
[[ "$(git rev-parse FETCH_HEAD)" == "$placed" ]]
remote=$(git remote get-url origin)
proof="$(dirname "$worktree")/proof"
git init -q "$proof"
git -C "$proof" remote add origin "$remote"
git -C "$proof" config remote.origin.promisor true
git -C "$proof" config remote.origin.partialclonefilter blob:none
git -C "$proof" fetch --no-tags --depth=1 --filter=blob:none origin "$placed" "$base" "$delivery"
cd "$proof"
python "$helper" verify "$delivery" "$placed"
)
```
