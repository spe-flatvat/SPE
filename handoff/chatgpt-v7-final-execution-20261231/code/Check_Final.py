import ast
import csv
from pathlib import Path
import sys
import tempfile
import pandas as pd

package,runtime=map(Path,sys.argv[1:])
sys.path.insert(0,str(package/'code'))
from Ruling_Checks import check, check_f
from Checks import read

rows=[]
runtime=runtime.resolve()
with tempfile.TemporaryDirectory() as tmp:
    aliases=Path(tmp)
    for tag in ('ZERO','M05'):
        (aliases/f'X_{tag}_F_LEDGER').symlink_to(runtime/'runs'/f'X_{tag}_F')
    facts=check_f(rows,aliases)
facts['case']=facts.case.str.removesuffix('_LEDGER')
facts.to_csv(package/'data/F_Trace.csv',index=False)
for row in rows:
    row['case']=row['case'].removesuffix('_LEDGER')
for tag in ('ZERO','M05'):
    case=f'X_{tag}_F'
    run=runtime/'runs'/case
    market=read(run,'Government_Market')
    tax=read(run,'Policy_Tax')
    assert tax.policy.eq('F').all()
    check(rows,case,'government_deposit_close_nonnegative',
          abs(min(0.,market.government_cash_close.min())))
    check(rows,case,'government_deposit_carry',
          (market.government_cash_open-market.government_cash_close.shift()).abs().max())
    entries=pd.read_csv(run/'Debt_Roll_Entries.csv')
    amounts=entries.groupby(['year','kind','instrument','side']).delta.sum().unstack(fill_value=0)
    check(rows,case,'maturity_refunding_counterparty',(amounts.A-amounts.L).abs().max())
    internal=read(run,'F_Rebate_Annual')
    check(rows,case,'guard_scheduled_within_opening_cash',
          (internal.repayment_scheduled-internal.repayment_opening_cash).clip(lower=0).max())
for tag in ('ZERO','M05'):
    for policy in ('SQ','F','N3'):
        case=f'X_{tag}_{policy}'
        run=runtime/'runs'/case
        assets=read(run,'Balance_Sheets').reset_index()
        financial=assets[assets.instrument.isin(['BOND','DEP','LOAN','FUND'])]
        sums=financial.groupby(['year','instrument'])[['close_asset','close_liability']].sum()
        check(rows,case,'balance_sheet_financial_counterparty',
              (sums.close_asset-sums.close_liability).abs().max())
        fx=read(run,'ROW_Funding')
        assert 'row_fx_recycled' not in fx
        check(rows,case,'fx_base_cash_identity',fx.row_fx_cash_gap.abs().max())
module=ast.parse((package/'Runtime/bank_cb/AgentYear.py').read_text())
guard=[node for node in ast.walk(module) if isinstance(node,ast.If) and
       any(isinstance(x,ast.Constant) and x.value=='F_REPAY_MEMO_REALLOCATION_REQUIRED'
           for n in node.body if isinstance(n,ast.Raise) for x in ast.walk(n))]
assert len(guard)==1
code=compile(ast.Module(body=[guard[0]],type_ignores=[]),'F guard','exec')
scope=dict(f_repay=.2,f_repay_cash=.2,year=2046,TOL=1e-8)
exec(code,scope)
check(rows,'F_GUARD','at_cash_limit_allowed',0)
scope['f_repay']=.21
try:
    exec(code,scope)
except ValueError as error:
    assert error.args[0][0]=='F_REPAY_MEMO_REALLOCATION_REQUIRED'
    check(rows,'F_GUARD','material_memo_cut_stops',0)
else:
    raise AssertionError('F memo guard accepted a material cut')
result=pd.DataFrame(rows)
result.to_csv(package/'data/F_Checks.csv',index=False)
assert result.result.eq('PASS').all(),result[result.result.ne('PASS')].to_string(index=False)
print(len(result),'PASS additional policy and counterpart checks')
