#!/usr/bin/env bash
# SPE 中級（Pyodide）公開構成の実機確認。固定版を取得・照合して、この端末内だけに配信します。
# 使い方: bash spe-check.sh [作業フォルダ]   （停止は Ctrl+C。2回目以降は取得を省きます）
set -euo pipefail
COMMIT=9f7cec8904c3b04e1a9ff7c8784f64caec5f4c05
REPO=https://github.com/spe-flatvat/SPE
BASE=handoff/claude-pyodide-runtime-completion-20270101
FINAL=handoff/claude-pyodide-final-completion-20270101
DIR=${1:-$HOME/spe-check-20270101}
PORT=${PORT:-8000}

if [ ! -f "$DIR/ready" ]; then
    if [ -e "$DIR" ]; then
        echo "停止: $DIR が既にあります。別の場所を指定してください（例: bash spe-check.sh ~/spe-check2）"
        exit 1
    fi
    echo "固定版を取得しています（約50MB）..."
    git init -q "$DIR/src"
    cd "$DIR/src"
    git remote add origin "$REPO"
    git sparse-checkout set "$BASE/public" "$FINAL"
    git fetch -q --depth 1 --filter=blob:none origin "$COMMIT"
    git checkout -q FETCH_HEAD
    mkdir -p "$DIR/site"
    cp -r "$BASE/public/simulate" "$DIR/site/simulate"
    rm "$DIR/site/simulate/reference-sq.json"
    cp -r "$FINAL/public/simulate/." "$DIR/site/simulate/"
    (cd "$DIR/site/simulate" && sha256sum -c --quiet "$DIR/src/$FINAL/PUBLIC_SHA256SUMS.txt")
    [ "$(find "$DIR/site/simulate" -type f | wc -l)" -eq 333 ]
    touch "$DIR/ready"
fi
echo "照合OK（333ファイル）"
if [ -n "${NO_SERVE:-}" ]; then exit 0; fi
if command -v termux-wake-lock >/dev/null; then termux-wake-lock; fi
echo "Chrome で http://127.0.0.1:$PORT/simulate/ を開いてください（この画面は閉じないでください）"
cd "$DIR/site"
exec "$(command -v python || command -v python3)" -m http.server "$PORT" --bind 127.0.0.1
