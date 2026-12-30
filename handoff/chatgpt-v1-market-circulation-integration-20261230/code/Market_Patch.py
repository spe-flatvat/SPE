"""Install research-only HQLA realization and FX contract switches."""
from pathlib import Path
import sys

stage = Path(sys.argv[1])
files = {}


def replace(file, old, new):
    path = stage / file
    content = files[path] if path in files else path.read_text()
    if content.count(old) != 1:
        raise ValueError((file, old, content.count(old)))
    files[path] = content.replace(old, new)


replace("Research_Closure.py", 'IMPORT_FX = float', '''HQLA_REALIZABLE_SHARE = float(os.getenv("SPE_RESEARCH_HQLA_REALIZABLE", "1"))
FX_ASSET_RATE = float(os.getenv("SPE_RESEARCH_FX_ASSET_RATE", "0"))
FX_ASSET_TENOR = int(os.getenv("SPE_RESEARCH_FX_ASSET_TENOR", "0"))
if not (0 <= HQLA_REALIZABLE_SHARE <= 1 and 0 <= FX_ASSET_RATE <= .1
        and 0 <= FX_ASSET_TENOR <= 100):
    raise ValueError("invalid liquidity or FX contract assumption")
IMPORT_FX = float''')

replace("fin_credit.py",
        '    reserve_only_liq = signed_liq',
        '    from Research_Closure import HQLA_REALIZABLE_SHARE\n'
        '    hqla_eligible_face = hqla\n'
        '    hqla *= HQLA_REALIZABLE_SHARE\n'
        '    reserve_only_liq = signed_liq')
replace("fin_credit.py",
        '"bank_bonds_liquid_at_screen": hqla,',
        '"bank_bonds_liquid_at_screen": hqla, "bank_bonds_eligible_face": hqla_eligible_face,')
replace("NativeBankIncome.py",
        'return max(0., get(trial.fin_sector_book, "BANK", "BOND", "A") - k.get("cb_loan_close", 0.) / HAIRCUT_RATIO)',
        'return RC.HQLA_REALIZABLE_SHARE * max(0., get(trial.fin_sector_book, "BANK", "BOND", "A")\n'
        '                                         - k.get("cb_loan_close", 0.) / HAIRCUT_RATIO)')
replace("NativeROWFunding.py",
        '    currency: str = CURRENCY\n\n    @property\n    def maturity(self):\n        return self.origin + MATURITY',
        '    currency: str = CURRENCY\n'
        '    tenor: int = MATURITY\n\n'
        '    @property\n    def maturity(self):\n        return self.origin + self.tenor')
replace("NativeROWFunding.py",
        '                successor.append(Bond(year, "FIN", bought_fx, rate=0., currency="FX"))',
        '                import Research_Closure as RC\n'
        '                contract = Bond(year, "FIN", bought_fx, rate=RC.FX_ASSET_RATE, currency="FX")\n'
        '                if RC.FX_ASSET_TENOR:\n'
        '                    contract = replace(contract, tenor=RC.FX_ASSET_TENOR)\n'
        '                successor.append(contract)')
replace("NativeROWFunding.py",
        'maturity=year+MATURITY,opening=0.,issue=bought_fx',
        'maturity=contract.maturity,opening=0.,issue=bought_fx')
for path, content in files.items():
    path.write_text(content)
