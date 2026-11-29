"""Read-only market data collector. Never accesses order/account APIs."""
import argparse,asyncio,json,csv,time,logging
from pathlib import Path
from datetime import datetime,timezone
from dataclasses import asdict
from concurrent.futures import ThreadPoolExecutor
from market_config import client,credentials
ROOT=Path('data/dnse_live');ROOT.mkdir(parents=True,exist_ok=True)
def save(name,obj):
 p=ROOT/name;t=p.with_suffix('.tmp');t.write_text(json.dumps(obj,ensure_ascii=False,default=str),encoding='utf-8');t.replace(p)
def symbols():return [r['symbol'] for r in csv.DictReader(open('data/dnse_inventory/stocks.csv',encoding='utf-8-sig'))]
def backfill(selected):
 c=client();raw=ROOT/'raw';raw.mkdir(exist_ok=True)
 end=int(datetime.now(timezone.utc).timestamp())
 start=int(datetime(2026,7,1,tzinfo=timezone.utc).timestamp())
 failures=[]
 def one(symbol):
  for attempt in range(4):
   try:
    status,b=c.get_ohlc(bar_type='STOCK',query={'symbol':symbol,'resolution':'1D','from':start,'to':end})
    if status in (401,403):raise RuntimeError('Access rejected')
    if status!=200:raise ValueError('Response not successful')
    b=json.loads(b) if isinstance(b,str) else b
    (raw/(symbol+'.json')).write_text(json.dumps(b),encoding='utf-8');return symbol
   except Exception:
    if attempt==3:failures.append(symbol)
    else:time.sleep(2*(attempt+1))
 with ThreadPoolExecutor(max_workers=3) as pool:
  for i,_ in enumerate(pool.map(one,selected),1):
   if i%100==0:print('Backfill',i,'/',len(selected),flush=True)
 save('backfill_status.json',{'updated_utc':datetime.now(timezone.utc).isoformat(),'requested':len(selected),'failures':failures})
 print('Backfill finished; failures',len(failures),flush=True)
async def stream(selected,seconds):
 from dnse import TradingClient
 cfg=credentials();count=0
 # SDK logs can include protocol details; only store explicit sanitized status.
 logging.disable(logging.CRITICAL)
 c=TradingClient(api_key=cfg['DNSE_API_KEY'],api_secret=cfg['DNSE_API_SECRET'],auto_reconnect=True,timeout=20)
 def received(bar):
  nonlocal count
  if bar.resolution!='1D':return
  count+=1
  with (ROOT/'closed_daily_events.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(asdict(bar),default=str)+'\n')
  save('stream_status.json',{'state':'receiving','events':count,'updated_utc':datetime.now(timezone.utc).isoformat()})
 try:
  await c.connect()
  for i in range(0,len(selected),100):
   await c.subscribe_ohlc_closed(selected[i:i+100],resolution='1D',on_ohlc=received if i==0 else None)
   await asyncio.sleep(.2)
  save('stream_status.json',{'state':'subscribed','symbols':len(selected),'events':count,'updated_utc':datetime.now(timezone.utc).isoformat()})
  if seconds:await asyncio.sleep(seconds)
  else:
   while True:await asyncio.sleep(30)
 except Exception as e:
  save('stream_status.json',{'state':'error','error_type':type(e).__name__,'updated_utc':datetime.now(timezone.utc).isoformat()})
  print('WebSocket failed:',type(e).__name__,flush=True)
 finally:
  await c.disconnect()
  save('stream_status.json',{'state':'stopped','symbols':len(selected),'events':count,'updated_utc':datetime.now(timezone.utc).isoformat()})
  save('stream_last_run.json',{'state':'stopped','symbols':len(selected),'events':count,'updated_utc':datetime.now(timezone.utc).isoformat()})
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['backfill','stream']);p.add_argument('--symbols');p.add_argument('--seconds',type=int,default=0);a=p.parse_args();s=a.symbols.split(',') if a.symbols else symbols()
 if a.mode=='backfill':backfill(s)
 else:asyncio.run(stream(s,a.seconds))
