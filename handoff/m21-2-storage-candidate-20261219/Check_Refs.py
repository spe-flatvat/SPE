#!/usr/bin/env python3
"""Check fixed commit reachability and compute minimum retention from the ref snapshot."""
import argparse
import csv
from itertools import combinations
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent


def check(repo, out):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args], text=True).splitlines()

    with (ROOT / "Retrieval_Results.csv").open(newline="") as stream:
        pins = sorted({r["source_commit"] for r in csv.DictReader(stream)})
    refs = git("for-each-ref", "--format=%(refname)", "refs/remotes/origin", "refs/tags")
    coverage = {ref: set() for ref in refs}
    rows = []
    for pin in pins:
        containing = git("for-each-ref", "--contains", pin, "--format=%(refname)",
                         "refs/remotes/origin", "refs/tags")
        tags = [r for r in containing if r.startswith("refs/tags/")]
        branches = [r for r in containing if r.startswith("refs/remotes/")]
        for ref in containing:
            coverage[ref].add(pin)
        descendants = set(git("rev-list", "--all", "--ancestry-path=" + pin, "^" + pin)) & set(pins)
        rows.append(dict(sha=pin, branch_refs=";".join(branches), tag_refs=";".join(tags),
                         dependent_descendants=";".join(sorted(descendants)),
                         main_reachable="refs/remotes/origin/main" in branches))
    with (out / "Dependency_and_Ref_Checks.csv").open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with (out / "Ref_Snapshot.csv").open("x", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("ref", "peeled_sha", "pins_covered"))
        for ref in refs:
            writer.writerow((ref, git("rev-parse", ref + "^{commit}")[0], len(coverage[ref])))
    covered = set().union(*(coverage[r] for r in refs if r.startswith("refs/tags/") or r == "refs/remotes/origin/main"))
    missing = set(pins) - covered
    by_target = {}
    for ref in refs:
        reach = coverage[ref] & missing
        if reach:
            # Use the most specific fixed ancestor that covers the same dependency set.
            maximal = [r["sha"] for r in rows if r["sha"] in reach
                       and not (set(r["dependent_descendants"].split(";")) & reach)]
            sha = maximal[0] if len(maximal) == 1 else git("rev-parse", ref + "^{commit}")[0]
            by_target[sha] = reach
    picked = ()
    targets = sorted(by_target)
    if missing:
        for n in range(1, len(targets) + 1):
            picked = next((group for group in combinations(targets, n)
                           if set().union(*(by_target[s] for s in group)) == missing), ())
            if picked:
                break
        assert picked, missing
    with (out / "Tag_Coverage.csv").open("x", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("tag_candidate", "target_sha", "dependency_sha"))
        for i, sha in enumerate(picked, 1):
            for pin in sorted(by_target[sha]):
                assert subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", pin, sha]).returncode == 0
                writer.writerow((f"m21-rp024-storage-source-{i}", sha, pin))
    print(f"pins={len(pins)} main_or_existing_tags={len(covered)} new_tags={len(picked)}",
          "unreachable=", sum(not (r["branch_refs"] or r["tag_refs"]) for r in rows))
    for sha in picked:
        print(sha, len(by_target[sha]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("out", type=Path, nargs="?", default=ROOT)
    args = parser.parse_args()
    check(args.repo, args.out)
