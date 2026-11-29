"""Reconcile the four columns on the visually inspected FPT income-statement page."""
import csv,json,re
from pathlib import Path
FOLDER=Path('data/public_fundamentals/ocr/FPT_e32a7edba4e40fd0')

def value(text):
 if not re.fullmatch(r'\(?\d{1,3}(?:[.,]\d{3})+\)?',text):return None
 return int(re.sub(r'\D','',text))*(-1 if text.startswith('(') else 1)

def main():
 record=json.loads((FOLDER/'page_007.json').read_text(encoding='utf-8'));width=record['width'];lines=record['lines'];values={};rows=[]
 columns=[('2026-Q3',.48,.60),('2025-Q3',.61,.72),('2026-9M',.73,.86),('2025-9M',.87,.98)]
 for line in lines:
  x=sum(p[0] for p in line['box'])/4/width;y=sum(p[1] for p in line['box'])/4
  if not (.39<=x<=.43 and re.fullmatch(r'\d{2}',line['text'])):continue
  code=line['text']
  for period,low,high in columns:
   candidates=[c for c in lines if low<=sum(p[0] for p in c['box'])/4/width<high and abs(sum(p[1] for p in c['box'])/4-y)<9 and value(c['text']) is not None]
   if len(candidates)!=1:continue
   cell=candidates[0];values[(code,period)]=value(cell['text']);rows.append({'symbol':'FPT','page':7,'code':code,'period':period,'value':value(cell['text']),'unit':'VND_per_share' if code in ('70','71') else 'VND','ocr_confidence':cell['confidence'],'training_eligible':False})
 identities={'10':{'01':1,'02':-1},'20':{'10':1,'11':-1},'30':{'20':1,'22':1,'23':-1,'25':-1,'26':-1,'27':1},'40':{'31':1,'32':-1},'50':{'30':1,'40':1},'60':{'50':1,'51':-1,'52':-1},'60_ownership':{'61':1,'62':1}}
 checks=[]
 for period,_,_ in columns:
  for name,terms in identities.items():
   total=name.split('_')[0]
   if not all((code,period) in values for code in [total]+list(terms)):checks.append({'period':period,'identity':name,'status':'missing_ocr_row'});continue
   delta=values[(total,period)]-sum(sign*values[(code,period)] for code,sign in terms.items());checks.append({'period':period,'identity':name,'difference':delta,'status':'passed' if delta==0 else 'review_required'})
 # Independently read from the source image, including per-share units.
 expected={('10','2026-9M'):40022659671369,('50','2026-9M'):8770160739433,('60','2026-9M'):7776442470351,('70','2026-9M'):4142,('70','2025-9M'):3672}
 for key,n in expected.items():checks.append({'period':key[1],'identity':'visual_'+key[0],'status':'passed' if values.get(key)==n else 'review_required'})
 with (FOLDER/'income_rows.csv').open('w',encoding='utf-8-sig',newline='') as file:
  writer=csv.DictWriter(file,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
 (FOLDER/'income_checks.json').write_text(json.dumps(checks,indent=2))
 summary={'extracted_values':len(rows),'checks_passed':sum(c['status']=='passed' for c in checks),'checks_requiring_review':sum(c['status']=='review_required' for c in checks),'checks_missing_rows':sum(c['status']=='missing_ocr_row' for c in checks),'visually_reviewed_pages':[7],'training_eligible':False}
 (FOLDER/'income_review_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))

if __name__=='__main__':main()
