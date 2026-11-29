import sys,json,csv,time
from pathlib import Path
sys.path.insert(0,str(Path('.dnse_deps').resolve()))
from dnse import DNSEClient
cfg=dict(l.strip().split('=',1) for l in Path('.env.dnse').read_text().splitlines() if l.strip() and not l.startswith('#'))
c=DNSEClient(api_key=cfg['DNSE_API_KEY'],api_secret=cfg['DNSE_API_SECRET'],base_url='https://openapi.dnse.com.vn')
out=Path('data/dnse_inventory');out.mkdir(parents=True,exist_ok=True)
status,b=c.get_instruments(limit=100,page=1)
b=json.loads(b) if isinstance(b,str) else b
(out/'page_1.json').write_text(json.dumps(b,ensure_ascii=False,indent=2),encoding='utf-8')
print('HTTP',status,'type',type(b).__name__)
if isinstance(b,dict):
 print('keys',list(b));print(str(b)[:2200].encode('ascii','backslashreplace').decode())
else:print(str(b)[:2200].encode('ascii','backslashreplace').decode())
rows=b['data']
for page in range(2,(b['total']+b['pageSize']-1)//b['pageSize']+1):
 time.sleep(.5)
 status,raw=c.get_instruments(limit=100,page=page)
 if status!=200: raise RuntimeError(f'page {page}: HTTP {status}')
 obj=json.loads(raw) if isinstance(raw,str) else raw
 (out/f'page_{page}.json').write_text(json.dumps(obj,ensure_ascii=False),encoding='utf-8')
 rows.extend(obj['data'])
stocks=[r for r in rows if r.get('securityGroupId')=='ST' and r.get('marketId') in ('STO','STX','UPX')]
for r in stocks:r['exchange']={'STO':'HOSE','STX':'HNX','UPX':'UPCoM'}[r['marketId']]
with (out/'stocks.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(stocks[0]));w.writeheader();w.writerows(stocks)
from collections import Counter
summary={'total_api':b['total'],'retrieved':len(rows),'unique_symbols':len({r['symbol'] for r in rows}),'stock_count':len(stocks),'exchanges':dict(Counter(r['exchange'] for r in stocks)),'security_groups':dict(Counter(r.get('securityGroupId') for r in rows)),'limitation':'Current instrument inventory; does not establish historical completeness or delisting status.'}
(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary))
