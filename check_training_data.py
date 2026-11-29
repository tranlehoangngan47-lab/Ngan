import pandas as pd
p='data/dnse_alltime/prices_daily_all.csv'
d=pd.read_csv(p,usecols=['symbol','date','open','high','low','close','volume','quality_ok'])
print('rows',len(d),'symbols',d.symbol.nunique(),'dates',d.date.min(),d.date.max())
print('duplicate',d.duplicated(['symbol','date']).sum(),'bad',((d[['open','high','low','close']]<=0).any(axis=1)).sum(),'nan',d[['open','high','low','close']].isna().sum().sum())
print('quality',d.quality_ok.value_counts(dropna=False).to_dict())
d['date']=pd.to_datetime(d.date);d=d.sort_values(['symbol','date']);g=d.groupby('symbol',sort=False)
for n in [1,5,20,126,252]:
 d[f't{n}']=g.close.shift(-n)/d.close-1
 print('target',n,'up',d[f't{n}'].gt(0).mean(),'down',d[f't{n}'].lt(0).mean(),'tie',d[f't{n}'].eq(0).mean())
print('jumps>50pct',d.close.pct_change().abs().gt(.5).sum(),'row_quantiles',d.groupby('symbol').size().describe().to_dict())
dates=sorted(d.date.unique());mp=dict(zip(dates[:-5],dates[5:]));d['global_t5']=d.date.map(mp);print('global_t5',d.global_t5.notna().sum(),'per_t5',d.t5.notna().sum())
