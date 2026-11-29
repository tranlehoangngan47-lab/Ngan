"""Count genuinely matured labels for the financial pilot by forecast horizon."""
import json
from pathlib import Path
import numpy as np,pandas as pd
ROOT=Path('data/public_fundamentals/multi_period')
prices=pd.read_csv('data/dnse_alltime/prices_daily_all.csv',usecols=['symbol','date','open','close','quality_ok']);dates=sorted(prices.date.unique())
pilot=pd.read_csv(ROOT/'pooled_financial_asof_research.csv');pilot=pilot[pilot.available_from.notna()].copy()
lookup=prices[prices.symbol.isin(pilot.symbol.unique())][['symbol','date','open','close','quality_ok']];rows=[]
for key,h in [('t2',3),('1w',5),('1m',21),('6m',126),('12m',252)]:
 g=pilot[['symbol','date','close','training_eligible']].copy();g['target_date']=g.date.map(dict(zip(dates[:-h],dates[h:])))
 target=lookup[['symbol','date','close','quality_ok']].rename(columns={'date':'target_date','close':'target_close','quality_ok':'target_quality'})
 assert not g.duplicated(['symbol','date']).any()
 g=g.merge(target,on=['symbol','target_date'],how='left',validate='many_to_one')
 if key=='t2':
  g['entry_date']=g.date.map(dict(zip(dates[:-1],dates[1:])));entry=lookup[['symbol','date','open','quality_ok']].rename(columns={'date':'entry_date','open':'entry_open','quality_ok':'entry_quality'});g=g.merge(entry,on=['symbol','entry_date'],how='left',validate='many_to_one');base=g.entry_open;entry_ok=g.entry_quality.eq(True)
 else:base=g.close;entry_ok=pd.Series(True,index=g.index)
 usable=g.target_quality.eq(True)&entry_ok&base.gt(0)&g.target_close.gt(0)&g.target_close.ne(base)
 s=g[usable];rows.append({'horizon':key,'financial_observation_rows':len(g),'matured_research_label_rows':len(s),'unique_signal_dates':s.date.nunique(),'symbols':s.symbol.nunique(),'strict_training_eligible_rows':int(s.training_eligible.eq(True).sum()),'first_signal':s.date.min() if len(s) else None,'last_signal':s.date.max() if len(s) else None})
report={'latest_observed_date':prices.date.max(),'scope':'Financial pilot only, two issuers; not the full price-only training set','horizons':rows,'decision':'Do not claim full-market financial-model accuracy. Long horizons lack matured financial history; vintages remain unverified.'}
(ROOT/'training_readiness.json').write_text(json.dumps(report,indent=2));pd.DataFrame(rows).to_csv(ROOT/'training_readiness.csv',index=False);print(pd.DataFrame(rows).to_string(index=False))
