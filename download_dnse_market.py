"""Resumable market-wide daily OHLCV collection; one request at a time."""
import csv,json,sys,time
from pathlib import Path
from datetime import datetime,timezone
sys.path.insert(0,str(Path('.dnse_deps').resolve()))
from dnse import DNSEClient
root=Path('data/dnse_market'); raw=root/'raw';raw.mkdir(parents=True,exist_ok=True)
cfg=dict(l.strip().split('=',1) for l in Path('.env.dnse').read_text().splitlines() if l.strip() and not l.startswith('#'))
c=DNSEClient(api_key=cfg['DNSE_API_KEY'],api_secret=cfg['DNSE_API_SECRET'],base_url='https://openapi.dnse.com.vn')
def ts(s):return int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())
start,end=ts('2020-01-01'),ts('2026-07-01')
stocks=list(csv.DictReader(open('data/dnse_inventory/stocks.csv',encoding='utf-8-sig')))
def download(item):
 i,r=item
 p=raw/(r['symbol']+'.json')
 if p.exists():return
 try:
  for attempt in range(4):
   status,b=c.get_ohlc(bar_type='STOCK',query={'symbol':r['symbol'],'resolution':'1D','from':start,'to':end})
   if status==200:break
   if status in (401,403):raise RuntimeError('Access rejected; stopping')
   time.sleep(3*(attempt+1))
  if status!=200:raise ValueError(f'HTTP {status}')
  b=json.loads(b) if isinstance(b,str) else b
  if not isinstance(b,dict):raise ValueError('Unexpected response')
  obj={'symbol':r['symbol'],'exchange_current':r['exchange'],'retrieved_utc':datetime.now(timezone.utc).isoformat(),'requested_from':start,'requested_to':end,'body':b}
  tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf-8');tmp.replace(p)
  print(f'{i}/{len(stocks)} {r["symbol"]}: {len(b.get("t",[]))}',flush=True)
 except RuntimeError:raise
 except Exception as e:
  with (root/'errors.log').open('a') as f:f.write(f'{r["symbol"]}: {type(e).__name__}\n')
 time.sleep(.35)
if __name__=='__main__':
 from concurrent.futures import ThreadPoolExecutor
 with ThreadPoolExecutor(max_workers=3) as pool:
  list(pool.map(download,enumerate(stocks,1)))
 print('Download pass finished',flush=True)
