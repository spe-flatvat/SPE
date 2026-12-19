# 再現

Git、Python 3、pandas、NumPyを使用。REPOは固定コミットを取得したローカルGit。MAINは固定main 2d168a8bc17e6879d3fa1614e0159568514729c6のdetached作業ツリー。Dはこの納品ディレクトリ、Wは空の作業領域。BASE、CLAUDE、INCOME、WORKは固定原本台帳の各ハンドオフ。STATSは一次統計のData/Extracted。AGENTはb52d4dbf61f8f27f252443294d713f1b7e6f7164の共通経済主体基盤。M213は0c860ffa43dc6ea78fe3f2af31c4a92e4bf65aeaのClaude収納検証。

    mkdir -p "$W/replay" "$W/runtime" "$W/results"
    (cd "$CLAUDE" && sha256sum -c SHA256SUMS.txt)
    (cd "$INCOME" && sha256sum -c SHA256SUMS.txt)
    cp -a "$CLAUDE/." "$W/replay/"
    python3 -I -B "$W/replay/Code/run_behavior.py" "$BASE" "$STATS" "$W/replay"
    cp "$W/replay/Results/Checks.csv" "$W/results/Claude_Checks.csv"
    sh "$WORK/Code/Run_Connected.sh" OFF "$REPO" "$M213" "$MAIN" "$BASE" "$AGENT" "$W/runtime" "$W/results"
    run_diagnostic () {
      python3 -B "$D/Code/Coupled.py" --repo "$REPO" --cache "$W/runtime/cache" \
        --base "$BASE" --claude "$CLAUDE" --income "$INCOME" --work "$WORK" \
        --statistics "$STATS" "$@"
    }
    run_diagnostic --out "$W/results"
    run_diagnostic --out "$W/repeat"
    run_diagnostic --out "$W/artificial" --through 2028 --income-shock -.05
    python3 "$D/Code/Compare.py" --output "$W/results" --repeat "$W/repeat" \
      --artificial "$W/artificial" --b4 "$CLAUDE/Results/Scenario_Annual_All.csv"

Manifestは自身とSHA256SUMSを除外。SHA256SUMSはManifestを含み自身を除外する。
