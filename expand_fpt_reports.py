"""Collect unique issuer financial/annual PDFs from already discovered public links."""
import hashlib,json,re,time,sys
from pathlib import Path
from urllib.parse import urlparse,parse_qs,urljoin,unquote
import requests
sys.path.insert(0,str(Path('.pdf_deps').resolve()))
from pypdf import PdfReader

ROOT=Path('data/public_fundamentals')
def canonical(url):
 parsed=urlparse(url)
 if parsed.path=='/api/download':return urljoin('https://fpt.com',unquote(parse_qs(parsed.query).get('url',[''])[0]))
 return url

def main():
 raw=json.loads((ROOT/'documents.json').read_text());docs={}
 for row in raw:
  url=canonical(row['document_url']);lower=url.lower()
  if not any(x in lower for x in ('bctn','bao_cao_thuong_nien','ar_fpt','bctc','bc_kqkd','ket_qua_kinh_doanh')):continue
  if not re.search(r'202[0-6]',lower):continue
  if url not in docs or row.get('local_file'):docs[url]={**row,'document_url':url}
 output=ROOT/'text';output.mkdir(exist_ok=True);inventory=[];session=requests.Session()
 for url,row in docs.items():
  try:
   path=ROOT/row['local_file'] if row.get('local_file') else None
   if path is None or not path.exists():
    r=session.get(url,timeout=60);r.raise_for_status()
    if not r.content.startswith(b'%PDF'):raise ValueError('not_pdf')
    digest=hashlib.sha256(r.content).hexdigest();path=ROOT/('FPT_'+digest[:16]+'.pdf');path.write_bytes(r.content);row.update(local_file=path.name,sha256=digest,bytes=len(r.content))
   reader=PdfReader(path);pages=[p.extract_text() or '' for p in reader.pages]
   text='\n'.join(f'\n[PAGE {i+1}]\n'+t for i,t in enumerate(pages));(output/(path.name+'.txt')).write_text(text,encoding='utf-8')
   inventory.append({**row,'pages':len(pages),'text_chars':sum(map(len,pages)),'extraction_status':'needs_ocr' if sum(map(len,pages))<1000 else 'text_available','publication_time_verified':False})
   print(path.name,len(pages),sum(map(len,pages)),flush=True)
  except Exception as exc:inventory.append({**row,'error_type':type(exc).__name__})
  time.sleep(.3)
 (ROOT/'financial_documents.json').write_text(json.dumps(inventory,indent=2,ensure_ascii=False),encoding='utf-8')
 summary={'financial_document_urls':len(inventory),'unique_pdf_files':len({r['local_file'] for r in inventory if r.get('local_file')}),'text_readable_documents':sum(r.get('extraction_status')=='text_available' for r in inventory),'needs_ocr':sum(r.get('extraction_status')=='needs_ocr' for r in inventory),'training_status':'staged only; original publication times and numeric tables require verification'}
 (ROOT/'financial_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary),flush=True)

if __name__=='__main__':main()
