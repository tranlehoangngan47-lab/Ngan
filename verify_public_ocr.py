import csv,hashlib,json
from pathlib import Path
ROOT=Path('data/public_fundamentals');OCR=ROOT/'ocr'
summary=json.loads((OCR/'summary.json').read_text());assert len(summary)==2
assert sum(r['pages'] for r in summary)==58
for doc in summary:
 folder=OCR/Path(doc['document']).stem;records=sorted(folder.glob('page_*.json'));assert len(records)==doc['pages']
 assert hashlib.sha256((ROOT/doc['document']).read_bytes()).hexdigest().startswith(Path(doc['document']).stem.split('_',1)[1])
 for i,path in enumerate(records,1):
  r=json.loads(path.read_text(encoding='utf-8'));assert r['page']==i and not r['training_eligible'];assert (folder/f'page_{i:03d}.png').exists()
  assert all(0<=line['confidence']<=1 and len(line['box'])==4 for line in r['lines'])
folder=OCR/'FPT_e32a7edba4e40fd0'
for name in ('balance_review_summary.json','income_review_summary.json'):
 r=json.loads((folder/name).read_text());assert not r['checks_missing_rows'] and not r['checks_requiring_review']
facts=list(csv.DictReader(open(ROOT/'financial_facts_reviewed.csv',encoding='utf-8-sig')))
assert len(facts)==7 and len({(r['metric'],r['period']) for r in facts})==7
assert all(r['training_eligible']=='False' and r['numeric_visual_reviewed']=='True' and r['available_from_conservative']>r['source_listed_update_date'] for r in facts)
print('PASS: 58 OCR pages, original file hashes, page images, confidence bounds, accounting checks and training gates')
