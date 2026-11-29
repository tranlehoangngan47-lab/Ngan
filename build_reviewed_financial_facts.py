"""Record only explicitly visually checked cells; retain point-in-time gate."""
import csv,json
from pathlib import Path
ROOT=Path('data/public_fundamentals');FOLDER=ROOT/'ocr/FPT_e32a7edba4e40fd0'

def main():
 balance=list(csv.DictReader(open(FOLDER/'balance_rows.csv',encoding='utf-8-sig')))
 income=list(csv.DictReader(open(FOLDER/'income_rows.csv',encoding='utf-8-sig')))
 source=json.loads((FOLDER/'page_007.json').read_text(encoding='utf-8'))['source_url']
 disclosure=next(r for r in csv.DictReader(open(ROOT/'financial_disclosures.csv',encoding='utf-8-sig')) if r['document_url']==source)
 definitions=[(balance,'280','2026-09-30','total_assets','value_vnd','VND'),(balance,'300','2026-09-30','total_liabilities','value_vnd','VND'),(balance,'400','2026-09-30','equity','value_vnd','VND'),(income,'10','2026-9M','net_revenue_9m','value','VND'),(income,'50','2026-9M','profit_before_tax_9m','value','VND'),(income,'60','2026-9M','net_income_9m','value','VND'),(income,'70','2026-9M','basic_eps_9m','value','VND_per_share')]
 rows=[]
 for table,code,period,metric,col,unit in definitions:
  r=next(r for r in table if r['code']==code and r['period']==period)
  rows.append({'symbol':'FPT','metric':metric,'period':period,'value':r[col],'unit':unit,'source_page':r['page'],'document_url':source,'source_listed_update_date':disclosure['source_listed_update_date'],'available_from_conservative':disclosure['available_from_conservative'],'numeric_visual_reviewed':True,'original_vintage_verified':False,'training_eligible':False})
 with (ROOT/'financial_facts_reviewed.csv').open('w',encoding='utf-8-sig',newline='') as file:
  writer=csv.DictWriter(file,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
 assert len(rows)==7
 print('Saved 7 visually checked current-period facts, with source pages and issuer-listed availability dates')

if __name__=='__main__':main()
