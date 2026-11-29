"""OCR core statement pages for the next two FPT periods; retain exact coverage."""
import csv,json,sys
from pathlib import Path
sys.path.insert(0,str(Path('.ocr_deps').resolve()))
import pymupdf
from rapidocr_onnxruntime import RapidOCR
ROOT=Path('data/public_fundamentals');OUT=ROOT/'multi_period';engine=RapidOCR(intra_op_num_threads=2,inter_op_num_threads=1)
docs=list(csv.DictReader(open(OUT/'documents.csv',encoding='utf-8-sig')));summary=[]
for row in docs:
 if row['symbol']!='FPT' or row['source_listed_update_date'] not in ('2026-04-24','2026-07-27'):continue
 folder=ROOT/'ocr'/Path(row['local_file']).stem;folder.mkdir(exist_ok=True);doc=pymupdf.open(ROOT/row['local_file']);count=0
 for i in range(min(10,len(doc))):
  record_path=folder/f'page_{i+1:03d}.json';image_path=folder/f'page_{i+1:03d}.png'
  if record_path.exists():record=json.loads(record_path.read_text(encoding='utf-8'))
  else:
   pix=doc[i].get_pixmap(matrix=pymupdf.Matrix(1.8,1.8),alpha=False);pix.save(image_path);result,_=engine(str(image_path))
   record={'document':row['local_file'],'source_url':row['document_url'],'page':i+1,'width':pix.width,'height':pix.height,'lines':[{'box':box,'text':text,'confidence':float(confidence)} for box,text,confidence in result or []],'training_eligible':False}
   record_path.write_text(json.dumps(record,indent=2,ensure_ascii=False),encoding='utf-8')
  count+=len(record['lines']);print(row['local_file'],'core page',i+1,flush=True)
 summary.append({'document':row['local_file'],'issuer':'FPT','listed_update':row['source_listed_update_date'],'total_pages':len(doc),'pages_covered':min(10,len(doc)),'ocr_lines':count,'scope':'First 10 pages only; remaining notes not processed in this batch','training_eligible':False})
(OUT/'core_ocr_summary.json').write_text(json.dumps(summary,indent=2));print('Core OCR finished',flush=True)
