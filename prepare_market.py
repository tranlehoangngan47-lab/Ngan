"""Normalize downloaded daily bars without filling or inventing observations."""
import json,csv
from pathlib import Path
import pandas as pd
root=Path('data/dnse_market')
DATE_START='2020-01-01'
DATE_END='2026-06-30'
def main():
 frames=[];coverage=[];errors=[]
 for p in sorted((root/'raw').glob('*.json')):
  o=json.loads(p.read_text(encoding='utf-8'))
  if o.get('kind','STOCK')!='STOCK':continue
  b=o['body'];n=len(b.get('t',[]))
  if not n:
   coverage.append({'symbol':o['symbol'],'rows':0,'first_date':'','last_date':'','status':'no_data'});continue
  try:
   if any(len(b.get(k,[]))!=n for k in ['o','h','l','c','v']):raise ValueError('array_length')
   f=pd.DataFrame({k:b[k] for k in ['t','o','h','l','c','v']}).rename(columns=dict(t='timestamp',o='open',h='high',l='low',c='close',v='volume'))
   f['date']=pd.to_datetime(f.timestamp,unit='s',utc=True).dt.tz_convert('Asia/Ho_Chi_Minh').dt.strftime('%Y-%m-%d')
   f=f[(f.date>=DATE_START)&(f.date<=DATE_END)].copy()
   for col in ['open','high','low','close','volume']:f[col]=pd.to_numeric(f[col],errors='coerce')
   f['symbol']=o['symbol'];f['exchange_current']=o.get('exchange_current','');f['source']='DNSE'
   dup=int(f.duplicated('date').sum())
   bad=f[['open','high','low','close','volume']].isna().any(axis=1)|(f[['open','high','low','close']]<=0).any(axis=1)|(f.volume<0)|(f.high+0.011<f[['open','close','low']].max(axis=1))|(f.low-0.011>f[['open','close','high']].min(axis=1))
   f['quality_ok']=~bad
   # Conflicting daily bars must not be silently aggregated or chosen arbitrarily.
   conflicts=f.duplicated('date',keep=False)
   if conflicts.any():
    q=root/'quarantine';q.mkdir(exist_ok=True)
    f.loc[conflicts].to_csv(q/(o['symbol']+'_duplicate_dates.csv'),index=False)
    f=f.loc[~conflicts].copy()
   coverage.append({'symbol':o['symbol'],'rows':len(f),'first_date':f.date.min(),'last_date':f.date.max(),'duplicates':dup,'quarantined_rows':int(conflicts.sum()),'bad_rows':int((~f.quality_ok).sum()),'zero_volume_rows':int((f.volume==0).sum()),'nextTime':b.get('nextTime'),'status':'ok'})
   frames.append(f)
  except Exception as e:errors.append({'symbol':o['symbol'],'error':str(e)})
 if not frames:raise RuntimeError('No usable data')
 f=pd.concat(frames,ignore_index=True).sort_values(['symbol','date'])
 cols=['symbol','date','open','high','low','close','volume','exchange_current','source','quality_ok','timestamp']
 f[cols].to_csv(root/'prices_daily_all.csv',index=False)
 pd.DataFrame(coverage).to_csv(root/'coverage.csv',index=False)
 report={'symbols_downloaded':len(coverage),'symbols_with_bars':f.symbol.nunique(),'rows':len(f),'first_date':f.date.min(),'last_date':f.date.max(),'quality_failures':int((~f.quality_ok).sum()),'errors':errors,'price_adjustment':'Unverified; do not claim corporate-action adjustment has been established','universe':'Current DNSE instruments; survivorship and historical exchange changes unresolved'}
 (root/'quality_summary.json').write_text(json.dumps(report,indent=2,default=str),encoding='utf-8');print(json.dumps(report,default=str))
if __name__=='__main__':main()
