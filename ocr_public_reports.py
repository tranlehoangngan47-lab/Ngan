"""Local OCR with page images, bounding boxes and review gates retained."""
import csv,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path('.ocr_deps').resolve()))
import pymupdf
from rapidocr_onnxruntime import RapidOCR

ROOT=Path('data/public_fundamentals');OUT=ROOT/'ocr'

def main():
 docs=list(csv.DictReader(open('outputs/public_fundamentals/document_inventory.csv',encoding='utf-8-sig')))
 docs=[d for d in docs if d['extraction_status']=='needs_ocr']
 engine=RapidOCR(intra_op_num_threads=2,inter_op_num_threads=1)
 summaries=[];numeric=[]
 for doc in docs:
  stem=Path(doc['local_file']).stem;folder=OUT/stem;folder.mkdir(parents=True,exist_ok=True)
  pdf=pymupdf.open(ROOT/doc['local_file']);count=0;low=0;blank=[];all_text=[]
  for i,page in enumerate(pdf):
   record_path=folder/f'page_{i+1:03d}.json';image_path=folder/f'page_{i+1:03d}.png'
   if record_path.exists():record=json.loads(record_path.read_text(encoding='utf-8'))
   else:
    pix=page.get_pixmap(matrix=pymupdf.Matrix(1.8,1.8),alpha=False);pix.save(image_path)
    result,_=engine(str(image_path));lines=[]
    for box,text,confidence in result or []:lines.append({'box':box,'text':text,'confidence':float(confidence)})
    record={'document':doc['local_file'],'page':i+1,'source_url':doc['document_url'],'width':pix.width,'height':pix.height,'lines':lines,'training_eligible':False,'review_status':'OCR only; Vietnamese diacritics and numeric/table alignment require visual verification'}
    record_path.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
   lines=record['lines'];count+=len(lines);low+=sum(x['confidence']<.9 for x in lines)
   if not lines:blank.append(i+1)
   all_text.append(f'\n[PAGE {i+1}]\n'+'\n'.join(x['text'] for x in lines))
   for line in lines:
    if re.search(r'\d',line['text']):numeric.append({'document':doc['local_file'],'page':i+1,'text':line['text'],'confidence':line['confidence'],'box':json.dumps(line['box']),'training_eligible':False})
   print(stem,'page',i+1,'/',len(pdf),'lines',len(lines),flush=True)
  (folder/'ocr_text.txt').write_text('\n'.join(all_text),encoding='utf-8')
  summaries.append({'document':doc['local_file'],'pages':len(pdf),'recognized_lines':count,'lines_below_90pct_confidence':low,'pages_without_text':blank,'source_url':doc['document_url'],'training_eligible':False})
 OUT.mkdir(exist_ok=True);(OUT/'summary.json').write_text(json.dumps(summaries,indent=2),encoding='utf-8')
 with (OUT/'numeric_candidates.csv').open('w',encoding='utf-8-sig',newline='') as file:
  writer=csv.DictWriter(file,fieldnames=['document','page','text','confidence','box','training_eligible']);writer.writeheader();writer.writerows(numeric)
 print('OCR completed:',json.dumps(summaries),flush=True)

if __name__=='__main__':main()
