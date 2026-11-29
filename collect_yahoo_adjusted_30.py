import json,time
from pathlib import Path
import pandas as pd
import yfinance as yf
SYMS=['ACB','BID','BSR','BVH','CTG','FPT','GAS','GVR','HDB','HPG','MBB','MSN','MWG','PLX','POW','SAB','SSB','SSI','STB','TCB','TPB','VCB','VHM','VIB','VIC','VJC','VNM','VPB','VPL','VRE']
OUT=Path('data/yahoo_adjusted_30');OUT.mkdir(exist_ok=True)
def main():
 rows=[];audit=[]
 for symbol in SYMS:
  try:
   x=yf.download(symbol+'.VN',start='2020-01-01',end='2026-07-01',auto_adjust=False,progress=False,threads=False)
   if x.empty:raise ValueError('empty')
   if isinstance(x.columns,pd.MultiIndex):x.columns=x.columns.get_level_values(0)
   x=x.reset_index();x['date']=pd.to_datetime(x.Date).dt.strftime('%Y-%m-%d');x['symbol']=symbol
   x=x.rename(columns={'Open':'open_raw','High':'high_raw','Low':'low_raw','Close':'close_raw','Adj Close':'adj_close','Volume':'volume'})
   x['factor']=x.adj_close/x.close_raw.replace(0,pd.NA);x['open']=x.open_raw*x.factor;x['high']=x.high_raw*x.factor;x['low']=x.low_raw*x.factor;x['close']=x.adj_close
   keep=['symbol','date','open','high','low','close','volume','factor','close_raw','adj_close'];x[keep].to_csv(OUT/f'{symbol}.csv',index=False);rows.append(x[keep]);audit.append({'symbol':symbol,'rows':len(x),'first_date':x.date.min(),'last_date':x.date.max(),'factor_min':float(x.factor.min()),'factor_max':float(x.factor.max()),'status':'ok'})
  except Exception as e:audit.append({'symbol':symbol,'status':'error','error':type(e).__name__})
  time.sleep(.4)
 all_rows=pd.concat(rows,ignore_index=True) if rows else pd.DataFrame();all_rows.to_csv(OUT/'prices_adjusted_30.csv',index=False);(OUT/'audit.json').write_text(json.dumps({'source':'Yahoo Finance yfinance .VN','adjustment':'Yahoo Adj Close ratio applied to OHLC; independent verification only','symbols':audit,'rows':len(all_rows)},indent=2));print(json.dumps({'symbols_ok':sum(a['status']=='ok' for a in audit),'rows':len(all_rows)}))
if __name__=='__main__':main()
