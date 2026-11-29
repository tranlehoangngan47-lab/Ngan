"""Accounting-checked current-period HPG pilot, joined without future backfill."""
import json,re
from pathlib import Path
import pandas as pd
ROOT=Path('data/public_fundamentals');OUT=ROOT/'multi_period'
PERIODS={'2026-04-29':'2026-03-31','2026-07-30':'2026-06-30','2026-10-29':'2026-09-30'}

def parse(folder):
 values={}
 for page in (2,3,4,5):
  record=json.loads((folder/f'page_{page:03d}.json').read_text(encoding='utf-8'));w=record['width'];lines=record['lines']
  for line in lines:
   cx=sum(p[0] for p in line['box'])/4/w;cy=sum(p[1] for p in line['box'])/4
   if not (.45<=cx<=.56 and re.fullmatch(r'\d{3}',line['text'])):continue
   cells=[r for r in lines if .60<=sum(p[0] for p in r['box'])/4/w<.78 and abs(sum(p[1] for p in r['box'])/4-cy)<10 and re.fullmatch(r'\(?\d{1,3}(?:[.,]\d{3}){2,}\)?',r['text'])]
   if len(cells)==1:
    text=cells[0]['text'];values[line['text']]=int(re.sub(r'\D','',text))*(-1 if text.startswith('(') else 1)
 return values

def main():
 docs=pd.read_csv(OUT/'documents.csv');rows=[];checks=[];issues=[]
 for doc in docs[docs.symbol.eq('HPG')].to_dict('records'):
  if doc['source_listed_update_date'] not in PERIODS:continue
  values=parse(ROOT/'ocr'/Path(doc['local_file']).stem)
  # Visually confirmed: HPG Q1/Q2 use total-assets code 270, Q3 uses 280.
  asset_code='280' if doc['source_listed_update_date']=='2026-10-29' else '270'
  required=['100','200',asset_code,'300','310','330','400','440']
  if not all(k in values for k in required):issues.append({'file':doc['local_file'],'missing_codes':[k for k in required if k not in values]});continue
  assets=values[asset_code]
  identities=[('assets',assets-values['100']-values['200']),('capital',values['440']-values['300']-values['400']),('balance',assets-values['440']),('liabilities',values['300']-values['310']-values['330'])]
  checks.extend({'document':doc['local_file'],'check':name,'difference_vnd':delta} for name,delta in identities)
  if any(delta!=0 for _,delta in identities):issues.append({'file':doc['local_file'],'failed_checks':[name for name,delta in identities if delta!=0]});continue
  if doc['source_listed_update_date']=='2026-10-29':assert values['280']==283449770464603 and values['400']==149568352619326
  rows.append({'symbol':'HPG','period_end':PERIODS[doc['source_listed_update_date']],'source_listed_update_date':doc['source_listed_update_date'],'available_from':doc['available_from_conservative'],'total_assets':assets,'liabilities':values['300'],'equity':values['400'],'current_assets':values['100'],'current_liabilities':values['310'],'leverage':values['300']/assets,'current_ratio':values['100']/values['310'],'source_url':doc['document_url'],'accounting_checks_passed':True,'original_vintage_verified':False,'training_eligible':False})
 financial=pd.concat([pd.read_csv(OUT/'financial_feature_snapshots.csv'),pd.DataFrame(rows)],ignore_index=True)
 financial.to_csv(OUT/'pooled_financial_snapshots.csv',index=False,encoding='utf-8-sig')
 prices=pd.read_csv('data/dnse_alltime/prices_daily_all.csv',usecols=['symbol','date','close']);prices=prices[prices.symbol.isin(financial.symbol.unique())&prices.date.ge('2026-01-01')].copy();prices['date']=pd.to_datetime(prices.date);parts=[]
 for symbol,g in prices.groupby('symbol'):
  right=financial[financial.symbol.eq(symbol)].drop(columns='symbol').copy();right['available_from']=pd.to_datetime(right.available_from)
  joined=pd.merge_asof(g.sort_values('date'),right.sort_values('available_from'),left_on='date',right_on='available_from',direction='backward');has=joined.available_from.notna();assert joined.loc[has,'available_from'].le(joined.loc[has,'date']).all();parts.append(joined)
 pooled=pd.concat(parts,ignore_index=True);pooled['research_only']=True;pooled.to_csv(OUT/'pooled_financial_asof_research.csv',index=False,encoding='utf-8-sig')
 summary={'issuers':sorted(financial.symbol.unique()),'snapshots':len(financial),'HPG_snapshots_added':len(rows),'price_rows':len(pooled),'rows_with_snapshot':int(pooled.available_from.notna().sum()),'HPG_accounting_checks':checks,'issues':issues,'training_eligible_snapshots':0,'no_future_backfill':'passed','deployment_changed':False}
 (OUT/'pooled_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary),flush=True)

if __name__=='__main__':main()
