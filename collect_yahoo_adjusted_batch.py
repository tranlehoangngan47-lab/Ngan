import json
from pathlib import Path
import pandas as pd,yfinance as yf
SYMS=['ACB','BID','BSR','BVH','CTG','FPT','GAS','GVR','HDB','HPG','MBB','MSN','MWG','PLX','POW','SAB','SSB','SSI','STB','TCB','TPB','VCB','VHM','VIB','VIC','VJC','VNM','VPB','VPL','VRE'];OUT=Path('data/yahoo_adjusted_30');OUT.mkdir(exist_ok=True)
def main():
 x=yf.download([s+'.VN' for s in SYMS],start='2020-01-01',end='2026-07-01',auto_adjust=False,progress=False,threads=False,group_by='ticker');rows=[];audit=[]
 for s in SYMS:
  try:
   z=x[s+'.VN'].dropna(subset=['Close']).reset_index();z['date']=pd.to_datetime(z.Date).dt.strftime('%Y-%m-%d');z['symbol']=s;z=z.rename(columns={'Open':'open_raw','High':'high_raw','Low':'low_raw','Close':'close_raw','Adj Close':'adj_close','Volume':'volume'});z['factor']=z.adj_close/z.close_raw.replace(0,pd.NA);z['open']=z.open_raw*z.factor;z['high']=z.high_raw*z.factor;z['low']=z.low_raw*z.factor;z['close']=z.adj_close;keep=['symbol','date','open','high','low','close','volume','factor','close_raw','adj_close'];z[keep].to_csv(OUT/f'{s}.csv',index=False);rows.append(z[keep]);audit.append({'symbol':s,'rows':len(z),'status':'ok'})
  except Exception as e:audit.append({'symbol':s,'status':'error','error':type(e).__name__})
 all_rows=pd.concat(rows,ignore_index=True) if rows else pd.DataFrame();all_rows.to_csv(OUT/'prices_adjusted_30.csv',index=False);(OUT/'audit.json').write_text(json.dumps({'source':'Yahoo Finance yfinance .VN','adjustment':'Adj Close ratio applied to OHLC','symbols':audit,'rows':len(all_rows)},indent=2));print(json.dumps({'symbols_ok':sum(a['status']=='ok' for a in audit),'rows':len(all_rows)}))
if __name__=='__main__':main()
