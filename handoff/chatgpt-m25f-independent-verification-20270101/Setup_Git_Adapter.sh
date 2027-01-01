#!/usr/bin/env bash
set -euo pipefail
if [[ $# == 7 && $1 == -C && $3 == fetch && $4 == --depth=1 && $5 == --no-tags && $6 == --stdin && $2 == */fiscal-source.git ]]; then
    while IFS= read -r pin; do
        "$SPE_GIT_BINARY" -C "$SPE_EXISTING_REPO" cat-file -e "$pin^{commit}"
    done
    printf '%s\n' "$SPE_EXISTING_REPO/.git/objects" > "$2/objects/info/alternates"
    "$SPE_GIT_BINARY" -C "$2" remote add origin "$7"
    "$SPE_GIT_BINARY" -C "$2" config remote.origin.promisor true
    "$SPE_GIT_BINARY" -C "$2" config remote.origin.partialclonefilter blob:none
    "$SPE_GIT_BINARY" -C "$2" config http.sslVerify false
    exit
fi
exec "$SPE_GIT_BINARY" "$@"
