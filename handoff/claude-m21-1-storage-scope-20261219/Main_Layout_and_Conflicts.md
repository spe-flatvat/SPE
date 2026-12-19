# M21-1 mainの既存構造と収納先候補・衝突確認

作成 2026-12-19 JST（Claude）。DRAFT／収納準備。**mainへの書込・正式採用・public反映は行っていない。**

## 1. 読み取ったmainの固定状態

- main HEAD（固定）: `792e9d9012a844f50e1433d29ca0393c601a700f`（`git ls-remote https://github.com/spe-flatvat/SPE` で取得し、同SHAをfetchして読取）。
- 構造: 151ファイル・約2.0MB。直下は `.github` `Inbox` `README.md` `SimulationIdeas` `docs` `engine` `policies` `proposals` `public` `reviews` `scenarios` `specifications`。
- `engine/` はM5〜M18の小スクリプトと `engine/baselines/f-sq-n3-20261130/`（M20固定基準。13ファイル、345,083 bytes）。`reviews/` は `RP-023`（23）と `M19-25`（23）のみ。
- mainに B系列（RP-024のB1〜B12）の原本・台帳は**存在しない**（`handoff/` 配下の枝にのみ存在）。`docs/ProjectRoadmap.md` はPhase単位で、B系列の項目は載っていない。`docs/DecisionLog.md` と `specifications/ProjectStatus.md`（v0.8）にもB系列の裁定・状態の記載はない（grepで確認）。
- 公開範囲: `.github/workflows/static.yml` は `./public` のみをPagesへ公開する。下記候補（`engine/` `reviews/`）は公開対象外。`public/` への比較UI反映は本件の範囲外で、候補にしていない（UI原本は `engine/` 側の候補のみ）。

## 2. 収納区分（Storage_Inventory.csvの `storage_class`）

| 区分 | 行数 | 実バイト合計 | 内容 |
|---|---:|---:|---|
| 新規追加 | 185 | 23,673,195 | B12-12／B12-14の実装・再現コード・結果台帳・ネイティブ年次原本・比較UI原本・報告、B11-4固定エンジン9ファイル、Claude独立検算・診断3件の証跡 |
| 参照のみ | 166 | 23,945,622 | 固定コミットで参照可能な依存（M20連鎖等の実行時依存、受領原本）と、別フォルダ内の同一バイト14行。mainへ**再収納しない** |
| 中間引継ぎ保持 | 21 | 58,301 | 実行・検算ログ。handoff枝に残置 |
| 既存（不変） | 13 | 345,083 | main既存のM20固定基準。**上書き禁止**。衝突確認の対象 |

新規追加185行の合計は約23.7MBで、現在のmain（約2.0MB）の約12倍になる。収納可否の判断材料として明示する（実装・登録は行わない）。

## 3. 収納先候補（案。実装しない）

候補は「RP-024は PENDING で正式採用ではない」ことを反映して、`engine/baselines/`（固定基準用）は使わず、`engine/rp024/` と `reviews/RP-024/` を新設する案とした。

| 候補ディレクトリ | 行数 | 実バイト | 内容 |
|---|---:|---:|---|
| `engine/rp024/b11-4-engine/` | 9 | 80,372 | B12-12／B12-14のランナーが `--engine` で読む固定エンジン（Run.py, Fetch.py, Allocation.py, Analyze.py, Integrate.py, UI.py, git, Manifest.csv, Fixed_Inputs.json） |
| `engine/rp024/b12-12-policy-compliant-off/` | 64 | 12,156,317 | B12-12（OFF 36系列1,080年次）の `code/` `results/` `results/native/` `ui/` と Report.md・Reproduce.md・Manifest.csv・SHA256SUMS.txt |
| `engine/rp024/b12-14-crisis-financing-on/` | 51 | 9,322,599 | B12-14（診断ON：危機27系列810年次実計算＋平時9系列270年次再利用）。同上の構成 |
| `reviews/RP-024/b12-12-independent-check/` | 22 | 919,463 | Claude B12-12独立検算（868306a0） |
| `reviews/RP-024/b12-15-crisis-financing-independent-check/` | 25 | 665,341 | Claude B12-15（ec8f9ded） |
| `reviews/RP-024/b12-16-fiscal-cap-discontinuity/` | 14 | 529,103 | Claude B12-16（548623a1） |

各行ごとの候補は Storage_Inventory.csv の `storage_candidate` を正とする。納品フォルダごとのManifest.csv・SHA256SUMS.txtは各フォルダ直下に置き、**自己非列挙・SHA256SUMSがManifestを含む**規則をそのまま維持する（収納時に別領域で実バイト照合する）。

## 4. 衝突確認

- 方法: Storage_Inventory.csv の全 `storage_candidate`（新規追加行）をmain固定SHAのファイル一覧と完全一致比較（Code/Build_Ledger.py）。
- 結果: **同名パス衝突 0件**。`engine/rp024/` と `reviews/RP-024/` はmainに存在しない。
- 既存への影響（M20固定基準）: 候補はいずれも `engine/baselines/f-sq-n3-20261130/` の外。**M20固定基準13ファイルは変更・上書きしない。** 名目アンカーHOLDも維持（本件は名目アンカーの内容に触れない）。
- 既存の正式政策・公開物（`policies/` `public/` `docs/` `specifications/`）は変更しない。DecisionLog・ProjectStatus・ProjectRoadmapへの追記は「採用・DecisionLog更新」に当たるため候補に含めない。
- 固定依存とM20台帳の関係: 本台帳のコミット36件のうち、main既存のM20台帳（evidence/Dependencies.json）にも現れるのは1件（`6ffd83bb…`、N3整合労働基準）のみ。M20の41コミット連鎖は、B12の実行時依存記録には現れない（B10-5以降はM20再生成原票を再利用するため）。M20連鎖は main既存のM20基準の管理下とし、本台帳は重複して列挙しない。

## 5. mainでの再現性のための最小差分候補（提案のみ・未実装）

1. **配置先の変更は不要。** ランナーは `--engine` `--cache` `--trees` `--fixed` `--work` `--out` を引数で受けるため、収納先の物理パスに依存しない（Run_Full.py／Run_Financing.py／Fetch.py の静的確認）。
2. **固定コミットの到達性の保全（推奨候補）。** Fetch.py は `https://raw.githubusercontent.com/spe-flatvat/SPE/<固定SHA>/…` を取得する。固定SHAが `work/*` 枝にのみ載っている場合、枝の整理で取得できなくなる懸念がある（本件では36コミットすべてSHA指定で取得できたが、各コミットがどの枝から到達可能かの分類は**未確認**）。M20の先例（`m20-baseline-20261130-source` 等の保護タグ）に倣い、36コミットへ保護タグを付ける案。**タグは作成していない**（Ownerの判断事項）。
3. **Fetch.py の取得元・固定SHAの書換えは推奨しない。** 書換えるとManifest.csvのSHA-256が変わり、固定エンジンの同一性が失われる（Run_Full.pyが `Manifest.csv` で Run.py・Fetch.py 等を照合する）。
4. **実行環境。** 納品記載は Python 3.12、Git、Playwright＋Chromium headless shell。静的解析では、B12のランナー・エンジン自身は標準ライブラリとPlaywright（UI検査）のみをimportし、numpy（7件）・pandas（6件）のimportは固定依存側の旧ステージ／B10系のスクリプトにある。それらの版の記載は納品物に見つからず**未確認**。参考実績として、本環境（Python 3.13、numpy 2.5.3、pandas 3.0.5、Chromium 158）でB12-14のON27系列を再実行し、Annual/Fiscal 18ファイルが数値差0・行テキスト同一だった（B12-15）。`raw.githubusercontent.com` が遮断される環境では、固定入力をローカルcloneから `git show` で供給するcurlシム（B12-12／B12-15検算の `Code/`）が必要。
5. **ネイティブ生成物。** `Native_Entry.py` はエンジンRun.pyがB10-5固定のRun.pyから実行時に生成する（納品原本ではない生成物依存）。

## 6. 本件が行っていないこと

mainへの書込、保護タグの作成、`public/` 反映、Acceptance、Finding Close、DecisionLog更新、Freeze、正式採用、HOLD解除。**「収納準備完了」であって「main収納完了」ではない。**
