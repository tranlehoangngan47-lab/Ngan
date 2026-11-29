"""Extract labelled numeric pairs from the issuer's readable 9M presentation."""
import json,re
from datetime import datetime,timezone
from pathlib import Path
import pandas as pd

ROOT=Path('data/public_fundamentals')
SOURCE='https://fpt.com/api/media/FPT_BC_KQKD_9_M2026_1_357286c0de.pdf'

def main():
 text=(ROOT/'text/FPT_9bb986877d12b6c8.pdf.txt').read_text(encoding='utf-8');clean=re.sub(r'\s+',' ',text)
 number=r'([0-9]+(?:,[0-9]{3})*)';rows=[]
 for metric,label,unit in [('revenue','Doanh thu Tập đoàn','billion_VND'),('profit_before_tax','LNTT Tập đoàn','billion_VND'),('net_income','LNST Tập đoàn','billion_VND'),('eps','EPS','VND_per_share')]:
  match=re.search(number+r'\s+'+number+r'\s+9M2025\s+9M2026\s+'+re.escape(label),clean)
  if not match:raise ValueError('Missing labelled numeric pair: '+metric)
  for year,value in zip([2025,2026],match.groups()):rows.append({'symbol':'FPT','period':f'{year}-9M','metric':metric,'value':float(value.replace(',','')),'unit':unit,'source_url':SOURCE,'retrieved_utc':datetime.now(timezone.utc).isoformat(),'publication_time_verified':False,'available_from':None,'restated_comparative':year==2025,'training_eligible':False,'review_status':'Labelled text extraction; original publication time and visual table verification pending'})
 f=pd.DataFrame(rows);assert len(f)==8 and not f.duplicated(['symbol','period','metric']).any()
 f.to_csv(ROOT/'financial_facts_staging.csv',index=False,encoding='utf-8-sig')
 (ROOT/'fact_extraction_summary.json').write_text(json.dumps({'facts':len(f),'issuer':'FPT','periods':['2025-9M restated comparative','2026-9M'],'training_eligible_facts':0,'reason':'Report publication time and vintage verification pending; 2025 comparative is a 2026 restatement'},indent=2))
 print('Extracted 8 labelled financial facts; historical-training gate remains closed',flush=True)

if __name__=='__main__':main()
