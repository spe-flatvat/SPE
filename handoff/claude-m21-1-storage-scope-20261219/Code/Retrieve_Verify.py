#!/usr/bin/env python3
"""M21-1 自己回収・照合スクリプト（Claude作成。標準ライブラリのみ）。

Storage_Inventory.csv の固定参照行（source_commit, source_path, sha256, bytes）を
空の bare リポジトリへ固定SHAで取得し、実バイトSHA-256・サイズを照合する。
--materialize を付けると <out>/<commit>/<path> に原本バイトを書き出す（上書きしない）。
新規計算・再計算は行わない。主な結果は Retrieval_Results.csv（行ごと）と標準出力の集計。
状態: VERIFIED / SIZE_MISMATCH / SHA_MISMATCH / UNRETRIEVABLE_COMMIT / UNRETRIEVABLE_PATH / NO_EXPECTED_HASH
"""
import argparse, csv, hashlib, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

GIT = "/usr/bin/git" if os.path.exists("/usr/bin/git") else "git"
URL_DEFAULT = "https://github.com/spe-flatvat/SPE"


def run(args, cwd, inp=None):
    return subprocess.run([GIT, *args], cwd=cwd, capture_output=True, input=inp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inventory", required=True)
    ap.add_argument("--results", required=True, help="出力CSV（既存なら中止）")
    ap.add_argument("--url", default=URL_DEFAULT, help="取得元。ローカルclone/パスも可")
    ap.add_argument("--workdir", help="空bareの作成先（省略時は一時ディレクトリ）")
    ap.add_argument("--materialize", help="原本バイトの書き出し先（未作成ディレクトリ）")
    ap.add_argument("--only-category", action="append", help="カテゴリで絞る（複数可）")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    if os.path.exists(a.results):
        sys.exit("results exists; refusing to overwrite")
    rows = [r for r in csv.DictReader(open(a.inventory, encoding="utf-8", newline=""))]
    rows = [r for r in rows if r["source_commit"] and r["source_path"] and not r["source_commit"].startswith("(")]
    if a.only_category:
        rows = [r for r in rows if r["category"] in a.only_category]
    work = a.workdir or tempfile.mkdtemp(prefix="m21bare_")
    os.makedirs(work, exist_ok=True)
    assert not os.listdir(work), "workdir must be empty"
    run(["init", "--bare", "-q"], work)
    commits = sorted({r["source_commit"] for r in rows})
    state = {}

    def fetch(c):
        p = run(["fetch", "--no-tags", "--depth", "1", "-q", a.url, f"{c}:refs/heads/c_{c[:12]}"], work)
        ok = p.returncode == 0
        if not ok:   # shallow取得が許されない場合は通常取得
            p = run(["fetch", "--no-tags", "-q", a.url, f"{c}:refs/heads/c_{c[:12]}"], work)
            ok = p.returncode == 0
        return c, ok, p.stderr.decode("utf-8", "replace")[:200]

    with ThreadPoolExecutor(max_workers=a.jobs) as ex:
        for c, ok, err in ex.map(fetch, commits):
            state[c] = (ok, err)
            print(("FETCH_OK   " if ok else "FETCH_FAIL ") + c + ("" if ok else " " + err), flush=True)
    out = []
    for r in rows:
        c, p = r["source_commit"], r["source_path"]
        res = dict(id=r["id"], source_commit=c, source_path=p, expected_sha256=r["sha256"],
                   expected_bytes=r["bytes"], actual_sha256="", actual_bytes="", state="")
        if not state[c][0]:
            res["state"] = "UNRETRIEVABLE_COMMIT"
        else:
            q = run(["cat-file", "blob", f"{c}:{p}"], work)
            if q.returncode != 0:
                res["state"] = "UNRETRIEVABLE_PATH"
            else:
                d = q.stdout
                res["actual_sha256"] = hashlib.sha256(d).hexdigest()
                res["actual_bytes"] = str(len(d))
                if not r["sha256"]:
                    res["state"] = "NO_EXPECTED_HASH"
                elif str(len(d)) != r["bytes"]:
                    res["state"] = "SIZE_MISMATCH"
                elif res["actual_sha256"] != r["sha256"]:
                    res["state"] = "SHA_MISMATCH"
                else:
                    res["state"] = "VERIFIED"
                if a.materialize:
                    t = os.path.join(a.materialize, c, p)
                    if os.path.exists(t):
                        sys.exit("materialize target exists: " + t)
                    os.makedirs(os.path.dirname(t), exist_ok=True)
                    open(t, "wb").write(d)
        out.append(res)
    cols = ["id", "source_commit", "source_path", "expected_sha256", "expected_bytes", "actual_sha256", "actual_bytes", "state"]
    with open(a.results, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    from collections import Counter
    print("commits:", len(commits), "fetch_ok:", sum(v[0] for v in state.values()))
    print("rows:", len(out), dict(Counter(o["state"] for o in out)))
    sys.exit(0 if all(o["state"] == "VERIFIED" for o in out) else 2)


if __name__ == "__main__":
    main()
