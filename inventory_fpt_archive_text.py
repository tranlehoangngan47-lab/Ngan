"""Determine archive OCR workload without assuming an embedded text layer is correct."""
import csv,json,sys
from pathlib import Path
sys.path.insert(0,str(Path('.ocr_deps').resolve()))
import pymupdf
ROOT=Path('data/public_fundamentals');OUT=ROOT/'multi_period';rows=[]
for record in csv.DictReader(open(OUT/'fpt_downloaded_archive.csv',encoding='utf-8-sig')):
 if record['status']!='downloaded':continue
 doc=pymupdf.open(ROOT/record['local_file']);texts=[doc[i].get_text() for i in range(min(8,len(doc)))];count=sum(len(t.strip())>=50 for t in texts)
 rows.append({'document':record['local_file'],'issuer_declared_published_date':record['issuer_declared_published_date'],'pages':len(doc),'core_pages_inspected':len(texts),'core_pages_with_text':count,'core_pages_requiring_ocr':len(texts)-count,'embedded_text_quality_verified':False})
with (OUT/'fpt_archive_text_inventory.csv').open('w',encoding='utf-8-sig',newline='') as file:
 writer=csv.DictWriter(file,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
summary={'documents':len(rows),'total_pdf_pages':sum(r['pages'] for r in rows),'core_pages_inspected':sum(r['core_pages_inspected'] for r in rows),'core_pages_requiring_ocr':sum(r['core_pages_requiring_ocr'] for r in rows),'documents_with_all_inspected_core_text':sum(r['core_pages_requiring_ocr']==0 for r in rows),'policy':'Text-layer availability is not validation of numeric values; core inspection limited to first 8 pages.'}
(OUT/'fpt_archive_workload.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary),flush=True)
