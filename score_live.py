"""Reconcile REST daily bars, discard unfinished day, score frozen research model."""
import json,sys
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd,numpy as np,joblib
from train_market import features
ROOT=Path('data/dnse_live')
def main():
 hist=pd.read_csv('data/dnse_market/prices_daily_all.csv');frames=[hist];issues=[]
 now=datetime.now(ZoneInfo('Asia/Ho_Chi_Minh'));today=now.strftime('%Y-%m-%d')
 for p in (ROOT/'raw').glob('*.json'):
  b=json.loads(p.read_text());n=len(b.get('t',[]))
  if not n:continue
  if any(len(b.get(k,[]))!=n for k in ['o','h','l','c','v']):issues.append(p.stem);continue
  f=pd.DataFrame({k:b[k] for k in ['t','o','h','l','c','v']}).rename(columns=dict(t='timestamp',o='open',h='high',l='low',c='close',v='volume'))
  f['date']=pd.to_datetime(f.timestamp,unit='s',utc=True).dt.tz_convert('Asia/Ho_Chi_Minh').dt.strftime('%Y-%m-%d')
  f=f[(f.date>'2026-06-30')&((f.date<today)|((f.date==today)&(now.hour>=18)))].copy()
  dup=f.duplicated('date',keep=False);issues.extend([p.stem+':duplicate'] if dup.any() else []);f=f[~dup]
  f['quality_ok']=(f[['open','high','low','close']]>0).all(axis=1)&(f.volume>=0)&(f.high+.011>=f[['open','close','low']].max(axis=1))&(f.low-.011<=f[['open','close','high']].min(axis=1));f['symbol']=p.stem;frames.append(f)
 f=pd.concat(frames,ignore_index=True).sort_values(['symbol','date']);model=joblib.load('outputs/model.joblib');cols=model['features'];latest=[]
 for s,g in f.groupby('symbol'):
  g=features(g.tail(180));r=g.tail(1)
  if bool(r.eligible.iloc[0]) and r[cols].notna().all(axis=None):latest.append(r)
 q=pd.concat(latest).replace([np.inf,-np.inf],np.nan);q=q[q[cols].notna().all(axis=1)];q=q[q.date.eq(q.date.max())].copy();q['probability_up']=model['model'].predict_proba(q[cols])[:,1];q['direction']=np.where(q.probability_up>=.5,'Tang','Giam')
 q[['symbol','date','close','volume','probability_up','direction']].to_csv(ROOT/'predictions.csv',index=False)
 f.to_csv(ROOT/'prices.csv',index=False)
 (ROOT/'scoring_status.json').write_text(json.dumps({'updated_local':now.isoformat(),'last_bar_date':q.date.max(),'symbols':len(q),'issues':issues,'model_training_end':model['training_end'],'mode':'completed_daily_REST','adjustment_verified':False},indent=2),encoding='utf-8')
 print('Live daily scoring:',len(q),'symbols through',q.date.max(),flush=True)
if __name__=='__main__':main()
