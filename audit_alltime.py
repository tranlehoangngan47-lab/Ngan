import json,csv
from pathlib import Path
from datetime import datetime,timezone
import pandas as pd
root=Path('data/dnse_alltime');meta={r['symbol']:r for r in csv.DictReader(open('data/dnse_inventory/stocks.csv',encoding='utf-8-sig'))};rows=[]
for p in (root/'raw').glob('*.json'):
 o=json.loads(p.read_text());b=o['body'];times=b.get('t',[]);first=datetime.fromtimestamp(min(times),timezone.utc).date().isoformat() if times else '';last=datetime.fromtimestamp(max(times),timezone.utc).date().isoformat() if times else '';listed=meta.get(o['symbol'],{}).get('listedDate','')
 rows.append({'symbol':o['symbol'],'kind':o['kind'],'rows':len(times),'first_date':first,'last_date':last,'current_listing_date':listed,'potential_missing_before_first':bool(first and listed and first>listed),'provider_nextTime':b.get('nextTime')})
df=pd.DataFrame(rows);df.to_csv(root/'source_coverage.csv',index=False)
stocks=df[df.kind.eq('STOCK')];report={'requested_stock_symbols':1519,'stock_responses':len(stocks),'stock_symbols_with_data':int(stocks.rows.gt(0).sum()),'raw_stock_rows':int(stocks.rows.sum()),'raw_index_rows':int(df[df.kind.eq('INDEX')].rows.sum()),'stock_first_date':stocks.loc[stocks.rows.gt(0),'first_date'].min(),'last_date':df.last_date.max(),'potential_listing_gaps':int(stocks.potential_missing_before_first.sum()),'scope':'All daily history returned by current DNSE instruments, not guaranteed all securities ever traded or all exchange data types','excluded_data':'Foreign intraday history requires bounded time ranges and is not added as fabricated daily history; historical financial statements/news unavailable through selected endpoints'}
(root/'source_audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report))
