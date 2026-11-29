"""Replace unreliable embedded OCR with local OCR of HPG quarterly statement pages."""
import csv,json,sys
from pathlib import Path
sys.path.insert(0,str(Path('.ocr_deps').resolve()))
import pymupdf
from rapidocr_onnxruntime import RapidOCR
ROOT=Path('data/public_fundamentals');engine=RapidOCR(intra_op_num_threads=2,inter_op_num_threads=1);summary=[]
for row in csv.DictReader(open(ROOT/'multi_period/documents.csv',encoding='utf-8-sig')):
 if row['symbol']!='HPG' or row['source_listed_update_date']=='2026-08-28':continue
 folder=ROOT/'ocr'/Path(row['local_file']).stem;folder.mkdir(exist_ok=True);doc=pymupdf.open(ROOT/row['local_file']);count=0
 for i in range(min(7,len(doc))):
  target=folder/f'page_{i+1:03d}.json';image=folder/f'page_{i+1:03d}.png'
  if target.exists():record=json.loads(target.read_text(encoding='utf-8'))
  else:
   pix=doc[i].get_pixmap(matrix=pymupdf.Matrix(1.8,1.8),alpha=False);pix.save(image);result,_=engine(str(image))
   record={'document':row['local_file'],'source_url':row['document_url'],'page':i+1,'width':pix.width,'height':pix.height,'lines':[{'box':box,'text':text,'confidence':float(confidence)} for box,text,confidence in result or []],'training_eligible':False}
   target.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
  count+=len(record['lines']);print(row['local_file'],'page',i+1,flush=True)
 summary.append({'document':row['local_file'],'pages_processed':min(7,len(doc)),'total_pages':len(doc),'ocr_lines':count,'training_eligible':False})
(ROOT/'multi_period/hpg_ocr_summary.json').write_text(json.dumps(summary,indent=2));print('HPG quarterly core OCR complete',flush=True)
