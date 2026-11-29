"""Archive last post-close foreign cumulative snapshot per symbol/day."""
import json,time
from pathlib import Path
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
from market_config import client

def main(probe=False,date=None,symbols=None):
 date=date or pd.read_csv('data/dnse_alltime/prices_daily_all.csv',usecols=['date']).date.max()
 start=datetime.fromisoformat(date).replace(tzinfo=ZoneInfo('Asia/Ho_Chi_Minh'));end=start+timedelta(days=1)
 out=Path('data/dnse_alltime/foreign_daily_raw')/date;out.mkdir(parents=True,exist_ok=True)
 symbols=symbols if symbols is not None else (['FPT'] if probe else pd.read_csv('data/dnse_inventory/stocks.csv').symbol.tolist())
 def get(symbol):
  path=out/(symbol+'.json')
  if path.exists():return 'cached'
  try:
   status,body=client().get_foreign_trading(symbol=symbol,board_id='G1',from_date=int(start.timestamp()),to_date=int(end.timestamp())-1,limit=1,order='DESC')
   body=json.loads(body) if isinstance(body,str) else body
   if status!=200:return 'HTTP_'+str(status)
   temporary=path.with_suffix('.tmp')
   temporary.write_text(json.dumps({'symbol':symbol,'requested_date':date,'retrieved_utc':datetime.now(ZoneInfo('UTC')).isoformat(),'body':body}),encoding='utf-8');temporary.replace(path)
   return 'ok' if body.get('foreigners') else 'empty'
  except Exception as exc:return type(exc).__name__
  finally:time.sleep(.2)
 with ThreadPoolExecutor(max_workers=3) as pool:statuses=list(pool.map(get,symbols))
 summary={'date':date,'requested':len(symbols),'statuses':{s:statuses.count(s) for s in sorted(set(statuses))}}
 status_name='_probe.json' if probe else '_status.json' if len(symbols)>1000 else '_subset_status.json'
 (out/status_name).write_text(json.dumps(summary,indent=2));print(json.dumps(summary),flush=True)

if __name__=='__main__':
 import sys
 main('--probe' in sys.argv)
