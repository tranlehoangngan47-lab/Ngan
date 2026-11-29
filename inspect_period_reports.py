"""Inventory native text and the core-statement page coverage before more OCR."""
import csv,json,sys
from pathlib import Path
sys.path.insert(0,str(Path('.ocr_deps').resolve()))
import pymupdf
ROOT=Path('data/public_fundamentals');OUT=ROOT/'multi_period';rows=[]
for row in csv.DictReader(open(OUT/'documents.csv',encoding='utf-8-sig')):
 doc=pymupdf.open(ROOT/row['local_file']);folder=OUT/Path(row['local_file']).stem;folder.mkdir(exist_ok=True)
 pages=[]
 for i,page in enumerate(doc):
  text=page.get_text();pages.append({'page':i+1,'text_chars':len(text)})
  if text.strip():(folder/f'native_{i+1:03d}.txt').write_text(text,encoding='utf-8')
 (folder/'native_inventory.json').write_text(json.dumps(pages,indent=2))
 rows.append({**row,'pages':len(doc),'native_text_pages':sum(p['text_chars']>=50 for p in pages),'core_pages_to_inspect':min(10,len(doc)),'core_pages_needing_ocr':sum(p['text_chars']<50 for p in pages[:10])})
 print(row['symbol'],row['source_listed_update_date'],len(doc),'pages, native',rows[-1]['native_text_pages'],flush=True)
with (OUT/'extraction_inventory.csv').open('w',encoding='utf-8-sig',newline='') as file:
 writer=csv.DictWriter(file,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
