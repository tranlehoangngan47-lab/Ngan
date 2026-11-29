import csv,hashlib,json
from pathlib import Path
import pandas as pd
ROOT=Path('data/public_fundamentals');OUT=ROOT/'multi_period'
records=list(csv.DictReader(open(OUT/'fpt_downloaded_archive.csv',encoding='utf-8-sig')));assert len(records)==70
for r in records:
 assert r['status']=='downloaded' and hashlib.sha256((ROOT/r['local_file']).read_bytes()).hexdigest()==r['sha256']
 assert r['available_from_conservative']>r['issuer_declared_published_date']
facts=pd.read_csv(OUT/'pooled_financial_snapshots.csv');assert len(facts)==6 and facts.symbol.nunique()==2
assert (facts.total_assets==facts.liabilities+facts.equity).all();assert not facts.training_eligible.any()
joined=pd.read_csv(OUT/'pooled_financial_asof_research.csv');known=joined.available_from.notna();assert joined.loc[known,'available_from'].le(joined.loc[known,'date']).all()
assert not joined.duplicated(['symbol','date']).any()
ready=pd.read_csv(OUT/'training_readiness.csv');assert ready.strict_training_eligible_rows.eq(0).all()
assert ready.loc[ready.horizon.eq('12m'),'matured_research_label_rows'].eq(0).all()
print('PASS 70 archive file hashes, 6 financial snapshots, accounting identities, as-of joins and readiness gates')
