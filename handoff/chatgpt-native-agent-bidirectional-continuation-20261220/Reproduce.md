# 再現

Python 3、pandas、NumPy、openpyxl、Git。先行納品の固定原本とB12・Claude・一次統計のパスは前回の再現手順を継承する。固定M21のdetached作業ツリーをMAINとし、RUNTIMEに固定OFFの準備済みcache・treesを使用する。初回のみ既存Work Run_Connected.shで固定入力を準備する。REPOは固定commitを取得したGit、Dは本納品ディレクトリ、M213はClaude M21-3、WORKはWork観測接続、BASEは固定B12-12、STATSは一次統計Data/Extracted、AGENTは共通主体基盤。CLAUDE、INCOMEは各固定実装。PRIORは先行納品Results。出力先は新規ディレクトリ。

    run_on () {
      python3 -B "$D/Code/StageHook.py" --mode ON --repo "$REPO" --m213 "$M213" \
        --main "$MAIN" --base "$BASE" --agent "$AGENT" --runtime "$RUNTIME" \
        --claude "$CLAUDE" --income "$INCOME" --work "$WORK" --statistics "$STATS" "$@"
    }
    run_on --out "$W/native"
    run_on --out "$W/test" --firm-test
    python3 -B "$D/Code/OfflineRouteCheck.py" --engine "$MAIN/engine/rp024/b11-4-engine" --cache "$RUNTIME/cache"
    python3 -B "$D/Code/Verify.py" --native "$W/native" --test "$W/test" \
        --prior "$PRIOR" --claude "$CLAUDE" --out "$W/results"
    python3 -B "$D/Code/IncomeRegression.py" --claude "$CLAUDE" --base "$BASE" \
        --stats "$STATS" --out "$W/results/Income_Regression.csv"

Firm-testは2027年の企業投資承認額に限って45%の減額を適用し、2028年まで実行する。これは伝達の検査用入力。共通ランナーの固定初期化に付帯の内部検査がある。新しい主体ONの出力はSQのみ。

Manifestは自身とSHA256SUMSを除外。SHA256SUMSはManifestを含み自身を除外する。
