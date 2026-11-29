"""Additional actually available sources; absent history remains missing."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from expanded_features import FEATURES as BASE_FEATURES

INDICES=['VN30','HNX','UPCOM','HNX30','VNXALLSHARE','VNDIVIDEND','VN50GROWTH','VN100','VNMITECH']
INDEX_FEATURES=[f'idx_{symbol}_{field}' for symbol in INDICES for field in ('ret1','ret20','ret60','vol20','volume_ratio20','available')]
FOREIGN_FEATURES=['foreign_net_volume_ratio','foreign_buy_sell_imbalance','foreign_available']
FEATURES=BASE_FEATURES+INDEX_FEATURES+FOREIGN_FEATURES

def index_context():
 result=None;coverage=[]
 for symbol in INDICES:
  raw=json.loads((Path('data/dnse_alltime/raw')/(symbol+'.json')).read_text())['body']
  g=pd.DataFrame({'date':pd.to_datetime(raw['t'],unit='s',utc=True).tz_convert('Asia/Ho_Chi_Minh').strftime('%Y-%m-%d'),'close':raw['c'],'volume':raw['v']}).sort_values('date')
  g=g[~g.duplicated('date',keep=False)].copy();g.loc[g.close.le(0),'close']=np.nan
  for n in (1,20,60):g[f'ret{n}']=g.close.pct_change(n,fill_method=None)
  g['vol20']=g.ret1.rolling(20).std();g['volume_ratio20']=g.volume/g.volume.rolling(20).mean().replace(0,np.nan)
  g['available']=g.close.notna().astype('float32');coverage.append({'source':symbol,'rows':len(g),'first_date':g.date.min(),'last_date':g.date.max()})
  g=g[['date','ret1','ret20','ret60','vol20','volume_ratio20','available']].rename(columns={c:f'idx_{symbol}_{c}' for c in ['ret1','ret20','ret60','vol20','volume_ratio20','available']})
  result=g if result is None else result.merge(g,on='date',how='outer',validate='one_to_one')
 return result,coverage

def foreign_daily():
 # Intraday totals are cumulative: retain latest timestamp, never sum snapshots.
 rows=[]
 for path in Path('data/dnse_alltime/foreign').glob('*.json'):
  body=json.loads(path.read_text());rows.extend(body.get('foreigners',[]))
 for path in Path('data/dnse_alltime/foreign_daily_raw').glob('*/*.json'):
  envelope=json.loads(path.read_text());body=envelope.get('body',{})
  if not body.get('foreigners'):continue
  cutoff=pd.Timestamp(envelope['requested_date']+' 18:00:00',tz='Asia/Ho_Chi_Minh')
  if pd.Timestamp(envelope['retrieved_utc'])<cutoff:continue
  for row in body['foreigners']:
   if str(row.get('time',''))[:10]==envelope['requested_date']:rows.append({**row,'_eod_reconciled':True})
 if not rows:return pd.DataFrame(columns=['symbol','date','totalBuyVolume','totalSellVolume'])
 g=pd.DataFrame(rows);g['time']=pd.to_datetime(g.time,format='mixed',errors='coerce');g=g[g.time.notna()].copy();g['date']=g.time.dt.strftime('%Y-%m-%d')
 # A snapshot fetched after 18:00 can have an earlier last-trade timestamp.
 # Do not discard inactive symbols just because no late-session update occurred.
 reconciled=g.get('_eod_reconciled',pd.Series(False,index=g.index)).eq(True)
 g=g[reconciled|g.time.dt.hour.ge(16)|(g.time.dt.hour.eq(15)&g.time.dt.minute.ge(30))]
 return g.sort_values('time').drop_duplicates(['symbol','date'],keep='last')[['symbol','date','totalBuyVolume','totalSellVolume']]

def enrich(frame):
 context,coverage=index_context();f=frame.merge(context,on='date',how='left',validate='many_to_one')
 for symbol in INDICES:f[f'idx_{symbol}_available']=f[f'idx_{symbol}_available'].fillna(0)
 foreign=foreign_daily();f=f.merge(foreign,on=['symbol','date'],how='left',validate='one_to_one')
 f['foreign_net_volume_ratio']=(f.totalBuyVolume-f.totalSellVolume)/f.volume.replace(0,np.nan)
 f['foreign_buy_sell_imbalance']=(f.totalBuyVolume-f.totalSellVolume)/(f.totalBuyVolume+f.totalSellVolume).replace(0,np.nan)
 f['foreign_available']=f.totalBuyVolume.notna().astype('float32')
 f=f.drop(columns=['totalBuyVolume','totalSellVolume']).replace([np.inf,-np.inf],np.nan)
 for c in INDEX_FEATURES+FOREIGN_FEATURES:f[c]=f[c].astype('float32')
 return f,coverage

if __name__=='__main__':
 out=Path('outputs/additional_data');out.mkdir(exist_ok=True);context,coverage=index_context();context.to_csv(out/'index_context.csv',index=False);foreign_daily().to_csv(out/'foreign_daily_available.csv',index=False)
 pd.DataFrame(coverage).to_csv(out/'source_coverage.csv',index=False)
 manifest={'base_features':len(BASE_FEATURES),'additional_index_features':len(INDEX_FEATURES),'foreign_features':len(FOREIGN_FEATURES),'total_features':len(FEATURES),'actual_training_features':len(BASE_FEATURES+INDEX_FEATURES),'missing_policy':'No backfill or zero imputation for absent measurements; native missing handling in HistGradientBoosting. Availability flags only are zero.','unavailable_historical_sources':['financial_statements_with_publication_dates','PE_PB_EPS_point_in_time','proprietary_trading','news_with_publication_timestamps','macro_release_vintages'],'foreign_training_policy':'Recent daily snapshots archived but insufficient matured historical coverage to establish predictive value; excluded from current training.'}
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8');print(json.dumps(manifest));print(pd.DataFrame(coverage).to_string(index=False))
