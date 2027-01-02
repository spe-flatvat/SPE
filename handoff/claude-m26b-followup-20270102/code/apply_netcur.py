"""Apply the default-OFF netting switch to a stage that already carries the M-26b switch (exact single-match patch)."""
import shutil
import sys
from pathlib import Path


def main(stage):
    stage = Path(stage)
    shutil.copy(Path(__file__).with_name("M26BF.py"), stage / "M26BF.py")
    bridge = stage / "CashBridge.py"
    text = bridge.read_text()
    old = "        claims_for_settlement = split_claims(claims_for_settlement, SHARES, FUN, **ss_finance)\n"
    new = old + "    import M26BF   # default OFF\n    claims_for_settlement = M26BF.net(year, claims_for_settlement)\n"
    if text.count(old) != 1:
        raise SystemExit(f"CashBridge.py: expected 1 match, found {text.count(old)}")
    bridge.write_text(text.replace(old, new))
    print("patched", stage)


if __name__ == "__main__":
    main(sys.argv[1])
