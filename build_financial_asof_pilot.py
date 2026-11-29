"""Three-period financial features with explicit issuer-date assumptions; no deployment."""
import csv,json,re
from pathlib import Path
import pandas as pd

ROOT=Path('data/public_fundamentals');OUT=ROOT/'multi_period'
PERIODS={'FPT_5adaee07d5aa1c5a.pdf':'2026-03-31','FPT_a5aa01df2225a062.pdf':'2026-06-30','FPT_e32a7edba4e40fd0.pdf':'2026-09-30'}

def parse(folder):
 values={}
 for page in (3,4,5,6):
  record=json.loads((folder/f'page_{page:03d}.json').read_text(encoding='utf-8'));w=record['width'];lines=record['lines']
  for line in lines:
   cx=sum(p[0] for p in line['box'])/4/w;cy=sum(p[1] for p in line['box'])/4
   if not (.48<=cx<=.55 and re.fullmatch(r'\d{3}',line['text'])):continue
   cells=[r for r in lines if .60<=sum(p[0] for p in r['box'])/4/w<.78 and abs(sum(p[1] for p in r['box'])/4-cy)<9 and re.fullmatch(r'\(?\d{1,3}(?:[.,]\d{3}){2,}\)?',r['text'])]
   if len(cells)==1:
    text=cells[0]['text'];values[line['text']]=int(re.sub(r'\D','',text))*(-1 if text.startswith('(') else 1)
 return values

def main():
 documents=list(csv.DictReader(open(OUT/'documents.csv',encoding='utf-8-sig')));rows=[];checks=[]
 for filename,period in PERIODS.items():
  doc=next(d for d in documents if d['local_file']==filename);values=parse(ROOT/'ocr'/Path(filename).stem)
  for name,terms in [('assets',['100','200']),('capital',['300','400']),('liabilities',['310','330'])]:
   total={'assets':'280','capital':'440','liabilities':'300'}[name];assert all(k in values for k in [total]+terms),(filename,name,'missing OCR code')
   delta=values[total]-sum(values[k] for k in terms);checks.append({'document':filename,'check':name,'difference_vnd':delta});assert delta==0,(filename,name,delta)
  assert values['280']==values['440']
  rows.append({'symbol':'FPT','period_end':period,'source_listed_update_date':doc['source_listed_update_date'],'available_from':doc['available_from_conservative'],'total_assets':values['280'],'liabilities':values['300'],'equity':values['400'],'current_assets':values['100'],'current_liabilities':values['310'],'leverage':values['300']/values['280'],'current_ratio':values['100']/values['310'],'source_url':doc['document_url'],'accounting_checks_passed':True,'original_vintage_verified':False,'training_eligible':False})
 facts=pd.DataFrame(rows).sort_values('available_from');facts.to_csv(OUT/'financial_feature_snapshots.csv',index=False,encoding='utf-8-sig')
 prices=pd.read_csv('data/dnse_alltime/prices_daily_all.csv',usecols=['symbol','date','close']);prices=prices[prices.symbol.eq('FPT')&prices.date.ge('2026-01-01')].copy();prices['date']=pd.to_datetime(prices.date);right=facts.drop(columns='symbol').copy();right['available_from']=pd.to_datetime(right.available_from)
 joined=pd.merge_asof(prices.sort_values('date'),right.sort_values('available_from'),left_on='date',right_on='available_from',direction='backward')
 has=joined.available_from.notna();assert joined.loc[has,'available_from'].le(joined.loc[has,'date']).all();assert joined.loc[joined.date<right.available_from.min(),'total_assets'].isna().all()
 joined['research_only']=True;joined.to_csv(OUT/'financial_asof_research.csv',index=False,encoding='utf-8-sig')
 report={'issuer':'FPT','periods':len(facts),'price_rows':len(joined),'rows_with_financial_snapshot':int(has.sum()),'accounting_identities_passed':len(checks)+len(facts),'no_future_join_check':'passed','training_eligible_snapshots':0,'mode':'Research preparation with issuer-listed dates; original vintages not certified; deployment unchanged'}
 (OUT/'asof_summary.json').write_text(json.dumps(report,indent=2));(OUT/'asof_accounting_checks.json').write_text(json.dumps(checks,indent=2));print(json.dumps(report),flush=True)

if __name__=='__main__':main()
