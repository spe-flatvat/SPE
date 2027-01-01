"""Compare the patched runtime against the fixed M-25e delta."""
import argparse
import subprocess
from pathlib import Path


def normalize(delta):
    result = []
    for line in delta.splitlines(keepends=True):
        if line.startswith(("--- ", "+++ ")):
            line = line.split("\t", 1)[0].rstrip("\n") + "\n"
        if line.startswith(("diff -ruN", "diff -ruN ")):
            continue
        result.append(line)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("runtime", type=Path)
    parser.add_argument("fixed_delta", type=Path)
    args = parser.parse_args()
    proc = subprocess.run(["diff", "-ruN", "--exclude=__pycache__", "official-v7", "bank_cb"],
                          cwd=args.runtime / "stages", text=True, capture_output=True)
    if proc.returncode != 1:
        raise SystemExit(f"Unexpected stage diff exit={proc.returncode}: {proc.stderr}")
    actual = normalize(proc.stdout.replace("--- official-v7/", "--- official/").replace("+++ bank_cb/", "+++ research/"))
    expected = normalize(args.fixed_delta.read_text())
    if expected != actual:
        import difflib
        print("".join(difflib.unified_diff(expected, actual, "fixed", "rebuilt")), end="")
        raise SystemExit(1)
    print("PASS: rebuilt stage delta matches fixed M-25e stage.diff")


if __name__ == "__main__":
    main()
