"""Trace upstream fixed Git reads and route verified replay bytes into downstream readers."""
import json
import os
from pathlib import Path
import sys


def main():
    args = sys.argv[1:]
    command = args[2:] if args[:1] == ["-C"] else args
    if len(command) == 2 and command[0] == "show" and ":" in command[1]:
        spec = command[1]
        commit, path = spec.split(":", 1)
        if len(commit) == 40 and all(c in "0123456789abcdef" for c in commit):
            routes = json.loads(Path(os.environ["SPE_REPLAY_ROUTES"]).read_text())
            data = Path(routes[spec]).read_bytes() if spec in routes else None
            with open(os.environ["SPE_REPLAY_TRACE"], "a", encoding="utf-8") as trace:
                trace.write(json.dumps([commit, path, "regenerated" if data is not None else "fixed"])+"\n")
            if data is not None:
                sys.stdout.buffer.write(data)
                return
    executable = os.environ["SPE_REAL_GIT"]
    os.execv(executable, [executable, *args])


if __name__ == "__main__":
    main()
