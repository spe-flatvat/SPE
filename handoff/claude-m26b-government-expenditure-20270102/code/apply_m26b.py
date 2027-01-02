"""Apply the default-OFF M-26b switch to a stage directory (exact single-match patches)."""
import shutil
import sys
from pathlib import Path


def patch(path, old, new, count=1):
    text = path.read_text()
    if text.count(old) != count:
        raise SystemExit(f"{path.name}: expected {count} match(es), found {text.count(old)}: {old[:60]!r}")
    path.write_text(text.replace(old, new))


def main(stage):
    stage = Path(stage)
    shutil.copy(Path(__file__).with_name("M26B.py"), stage / "M26B.py")
    bridge = stage / "CashBridge.py"
    patch(bridge, "from inputs import unid_ident_factory\n", "from inputs import unid_ident_factory\nimport M26B\n")
    patch(bridge, "        unid_ident_factory({year: nominal}, 642.4147, 10.1608, .5126 + .2332))\n",
          "        M26B.wrap(unid_ident_factory({year: nominal}, 642.4147, 10.1608, .5126 + .2332)))\n")
    patch(bridge, "                unid_ident_factory({year:nominal},642.4147,10.1608,.5126+.2332))\n",
          "                M26B.wrap(unid_ident_factory({year:nominal},642.4147,10.1608,.5126+.2332)))\n")
    closure = stage / "Closure.py"
    patch(closure, '    excluded = ("capex_purchase", "consumption_incl_vat", "patient_charge_within_consumption")\n',
          '    excluded = ("capex_purchase", "consumption_incl_vat", "patient_charge_within_consumption")\n'
          '    excluded += ("m26b_capacct_",)   # M-26b: capital-account receipts are not operating cash (none unless ON)\n')
    year = stage / "AgentYear.py"
    patch(year, '                    iv.update({f"fiscal_{key}": value for key,value in gov.items()})\n',
          '                    iv.update({f"fiscal_{key}": value for key,value in gov.items()})\n'
          '                    import M26B   # default OFF\n'
          '                    if M26B.links():\n'
          '                        M26B.put(year, rules, state.adapter.rebate_total(year)\n'
          '                                 if hasattr(state.adapter, "rebate_total") else 0.)\n')
    print("patched", stage)


if __name__ == "__main__":
    main(sys.argv[1])
