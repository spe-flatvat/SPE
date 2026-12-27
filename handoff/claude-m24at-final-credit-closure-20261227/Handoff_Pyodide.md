# Pyodide別管制への引継ぎ（M24at）

- 固定入口：`Repro_Code/repro.sh PKG_DIR ROOT JOBS_FILE Config`（手順は `Reproduce.md`）
- 条件：`Config/Public_Candidate_Profile.json`（profile `M24AT_FINAL_CANDIDATE_P`）、行の実体は `Config/Jobs.txt`
- M24arからの変更：環境変数 `SPE_CREDIT_BASE=PRIOR` の追加と、`Runtime/bank_cb` の2ファイル
- 依存：使用版 `Config/requirements-used.txt`、パッケージ指定版 `Config/requirements-package-pinned.txt`。公開基準の版は未確定（Owner裁定）
- 入力：`Config/*.csv` と固定パッケージ（437件照合）
- Pyodideでの実行は未実施です。丸めの違いで0.01〜0.1兆円規模の差が出る箇所があるため（Report §6）、受入はバイト一致ではなく差の許容幅を別途定める必要があります。許容幅は本依頼では決めていません。
- 2026年の初年度参照値は、同じ実行内の2026年台帳から作るので、追加の入力は要りません。
