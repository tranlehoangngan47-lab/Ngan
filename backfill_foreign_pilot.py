"""Small historical pilot before committing to market-wide daily API backfill."""
import json
from pathlib import Path
import pandas as pd
from collect_foreign_daily import main as collect
from additional_features import foreign_daily

def main():
 dates=sorted(pd.read_csv('data/dnse_alltime/prices_daily_all.csv',usecols=['date']).date.unique())
 dates=[d for d in dates if '2026-07-01'<=d<='2026-11-20']
 for date in dates:collect(date=date,symbols=['FPT','MBB','HPG'])
 daily=foreign_daily();daily.to_csv('outputs/additional_data/foreign_daily_available.csv',index=False)
 expected=pd.MultiIndex.from_product([['FPT','MBB','HPG'],dates],names=['symbol','date']).to_frame(index=False)
 expected=expected.merge(daily,on=['symbol','date'],how='left',validate='one_to_one');expected['available']=expected.totalBuyVolume.notna()
 out=Path('outputs/source_verification');expected.to_csv(out/'foreign_pilot_coverage.csv',index=False)
 report={'symbols':['FPT','MBB','HPG'],'dates':len(dates),'expected_symbol_days':len(expected),'available_symbol_days':int(expected.available.sum()),'coverage_fraction':float(expected.available.mean()),'first_date':dates[0],'last_date':dates[-1],'policy':'Missing daily snapshots stay missing; no zeros or carrying daily flow across dates. This pilot is not full-market training coverage.'}
 (out/'foreign_pilot_summary.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)

if __name__=='__main__':main()
