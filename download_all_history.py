"""Retrieve all available daily price history, bounded by provider retention."""
import json,time,csv
from pathlib import Path
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor
from market_config import client
ROOT=Path('data/dnse_alltime');RAW=ROOT/'raw';RAW.mkdir(parents=True,exist_ok=True)
REFRESH=False
def retrieve(item):
 symbol,kind=item;p=RAW/(symbol+'.json')
 if p.exists() and not REFRESH:return
 c=client()
 for attempt in range(4):
  try:
   status,body=c.get_ohlc(bar_type=kind,query={'symbol':symbol,'resolution':'1D','from':0,'to':int(datetime.now(timezone.utc).timestamp())})
   if status!=200:raise ValueError('HTTP '+str(status))
   b=json.loads(body) if isinstance(body,str) else body
   if not isinstance(b,dict):raise ValueError('schema')
   p.write_text(json.dumps({'symbol':symbol,'kind':kind,'retrieved_utc':datetime.now(timezone.utc).isoformat(),'requested_from':0,'body':b}),encoding='utf-8')
   dates=b.get('t',[]);print(symbol,len(dates),datetime.fromtimestamp(min(dates),timezone.utc).date().isoformat() if dates else 'empty',flush=True);return
  except Exception as e:
   if attempt==3:
    with (ROOT/'errors.log').open('a') as f:f.write(symbol+' '+type(e).__name__+'\n')
   else:time.sleep(2*(attempt+1))
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--probe',action='store_true');p.add_argument('--refresh',action='store_true');a=p.parse_args();REFRESH=a.refresh
 items=[('FPT','STOCK'),('ACB','STOCK'),('VPL','STOCK')]+[(s,'INDEX') for s in ['VNINDEX','VN30','HNX','UPCOM','HNX30','VNXALLSHARE','VNDIVIDEND','VN50GROWTH','VN100','VNMITECH']]
 if not a.probe:
  items += [(r['symbol'],'STOCK') for r in csv.DictReader(open('data/dnse_inventory/stocks.csv',encoding='utf-8-sig')) if r['symbol'] not in ('FPT','ACB','VPL')]
 with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(retrieve,items))
