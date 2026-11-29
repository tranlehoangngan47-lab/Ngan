"""Template-specific reconciliation after visual review of FPT PDF pages 3–6."""
import csv,json,re
from pathlib import Path

ROOT=Path('data/public_fundamentals');FOLDER=ROOT/'ocr/FPT_e32a7edba4e40fd0'

def number(text):
 if not re.fullmatch(r'\(?[0-9]{1,3}(?:[.,][0-9]{3}){2,}\)?',text.strip()):return None
 value=int(re.sub(r'[^0-9]','',text));return -value if text.startswith('(') else value

def main():
 values={};rows=[]
 for page in (3,4,5,6):
  record=json.loads((FOLDER/f'page_{page:03d}.json').read_text(encoding='utf-8'));width=record['width'];lines=record['lines']
  for line in lines:
   x=sum(p[0] for p in line['box'])/4/width;y=sum(p[1] for p in line['box'])/4
   if not (.48<=x<=.55 and re.fullmatch(r'\d{3}',line['text'])):continue
   code=line['text']
   for period,lower,upper in [('2026-09-30',.60,.78),('2025-12-31',.78,.96)]:
    candidates=[l for l in lines if lower<=sum(p[0] for p in l['box'])/4/width<upper and abs(sum(p[1] for p in l['box'])/4-y)<9 and number(l['text']) is not None]
    if len(candidates)!=1:continue
    candidate=candidates[0];value=number(candidate['text']);values[(code,period)]=value
    rows.append({'symbol':'FPT','page':page,'code':code,'period':period,'value_vnd':value,'ocr_confidence':candidate['confidence'],'training_eligible':False})
 checks=[]
 identities={'100':['110','120','130','140','160'],'110':['111','112'],'120':['123','124'],'130':['131','132','134','135','136'],'140':['141','142'],'160':['161','162','163'],'200':['210','220','250','260','270'],'280':['100','200'],'300':['310','330'],'440':['300','400']}
 for period in ('2026-09-30','2025-12-31'):
  for total,parts in identities.items():
   keys=[(c,period) for c in [total]+parts]
   if not all(k in values for k in keys):checks.append({'period':period,'identity':total+'='+ '+'.join(parts),'status':'missing_ocr_row'});continue
   delta=values[(total,period)]-sum(values[(c,period)] for c in parts)
   checks.append({'period':period,'identity':total+'='+ '+'.join(parts),'difference_vnd':delta,'status':'passed' if delta==0 else 'review_required'})
  if ('280',period) in values and ('440',period) in values:
   delta=values[('280',period)]-values[('440',period)];checks.append({'period':period,'identity':'assets_280=capital_440','difference_vnd':delta,'status':'passed' if delta==0 else 'review_required'})
 # Values independently read from the rendered original pages, not inferred from identities.
 reviewed={('280','2026-09-30'):75329492718303,('300','2026-09-30'):31290111378462,('400','2026-09-30'):44039381339841,('280','2025-12-31'):88141991634625,('300','2025-12-31'):44393950887086,('400','2025-12-31'):43748040747539}
 for key,expected in reviewed.items():
  checks.append({'period':key[1],'identity':'visual_check_code_'+key[0],'status':'passed' if values.get(key)==expected else 'review_required'})
 with (FOLDER/'balance_rows.csv').open('w',encoding='utf-8-sig',newline='') as file:
  writer=csv.DictWriter(file,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
 (FOLDER/'accounting_checks.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
 summary={'extracted_balance_values':len(rows),'checks_passed':sum(c['status']=='passed' for c in checks),'checks_missing_rows':sum(c['status']=='missing_ocr_row' for c in checks),'checks_requiring_review':sum(c['status']=='review_required' for c in checks),'visually_reviewed_pages':[3,4,5,6],'training_eligible':False,'limitation':'Arithmetic and selected visual checks do not certify all OCR cells, publication vintages or historical comparability.'}
 (FOLDER/'balance_review_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary),flush=True)

if __name__=='__main__':main()
