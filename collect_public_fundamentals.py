"""Public HTTP collection only: no browser sessions, credentials or access bypass."""
import hashlib,json,re,time
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urljoin,urlparse
import requests,pandas as pd
from bs4 import BeautifulSoup

ROOT=Path('data/public_fundamentals')
SOURCES={'fpt_ir':'https://fpt.com/vi/nha-dau-tu','fpt_reports':'https://fpt.com/vi/nha-dau-tu/bao-cao-thuong-nien'}
KNOWN_PDF='https://fpt.com/api/media/20261028_FPT_BCTC_hop_nhat_Quy_3_nam_2026_5cc2369cdd.pdf'
NSO='https://www.nso.gov.vn/du-lieu-va-so-lieu-thong-ke/2026/01/thong-cao-bao-chi-tinh-hinh-kinh-te-xa-hoi-quy-iv-va-nam-2025/'

def main():
 ROOT.mkdir(parents=True,exist_ok=True);session=requests.Session();session.headers['User-Agent']='Academic financial-data research (public reports only)';status=[];documents=[];releases=[]
 def get(url,params=None):
  response=session.get(url,params=params,timeout=45);status.append({'url':response.url,'http_status':response.status_code,'content_type':response.headers.get('Content-Type','')});return response
 for key,url in SOURCES.items():
  try:
   r=get(url)
   if r.status_code!=200:continue
   (ROOT/(key+'.html')).write_text(r.text,encoding='utf-8');soup=BeautifulSoup(r.text,'html.parser')
   links=[]
   for node in soup.find_all(True):
    for value in node.attrs.values():
     if isinstance(value,str) and '.pdf' in value.lower():links+=re.findall(r'(?:https?://[^\s<>\"\']+|/[^\s<>\"\']+)\.pdf(?:\?[^\s<>\"\']*)?',value,re.I)
   for link in links:
    full=urljoin(url,link)
    if urlparse(full).hostname in ('fpt.com','www.fpt.com'):
     documents.append({'symbol':'FPT','source_page':url,'document_url':full,'publication_time_verified':False})
  except requests.RequestException as exc:status.append({'url':url,'error_type':type(exc).__name__})
 documents.append({'symbol':'FPT','source_page':SOURCES['fpt_ir'],'document_url':KNOWN_PDF,'publication_time_verified':False})
 documents=list({d['document_url']:d for d in documents}.values())
 # Keep the first pilot bounded; retain the complete discovered manifest for follow-up.
 selected=sorted(documents,key=lambda d:0 if d['document_url']==KNOWN_PDF else 1)[:8]
 for i,doc in enumerate(selected):
  try:
   r=get(doc['document_url'])
   if r.status_code==200 and r.content.startswith(b'%PDF'):
    name='FPT_'+hashlib.sha256(r.content).hexdigest()[:16]+'.pdf';(ROOT/name).write_bytes(r.content);doc.update(local_file=name,bytes=len(r.content),sha256=hashlib.sha256(r.content).hexdigest())
  except requests.RequestException as exc:doc['error_type']=type(exc).__name__
  time.sleep(.3)
 # A public WordPress endpoint; if disabled, retain only the public report page.
 endpoint='https://www.nso.gov.vn/wp-json/wp/v2/posts'
 try:
  for page in (1,2):
   r=get(endpoint,{'search':'thông cáo báo chí tình hình kinh tế','after':'2020-01-01T00:00:00','per_page':100,'page':page,'orderby':'date','order':'asc','_fields':'id,date,date_gmt,modified,modified_gmt,link,title,content'})
   if r.status_code!=200:break
   payload=r.json()
   if not isinstance(payload,list):break
   (ROOT/f'nso_posts_{page}.json').write_text(json.dumps(payload,ensure_ascii=False),encoding='utf-8')
   for post in payload:
    text=BeautifulSoup(post.get('content',{}).get('rendered',''),'html.parser').get_text(' ',strip=True)
    releases.append({'id':post['id'],'title':BeautifulSoup(post.get('title',{}).get('rendered',''),'html.parser').get_text(),'published_at':post.get('date'),'published_at_utc':post.get('date_gmt'),'modified_at':post.get('modified'),'source_url':post.get('link'),'text':text,'vintage_verified':False})
   if page>=int(r.headers.get('X-WP-TotalPages','1')):break
 except (requests.RequestException,ValueError) as exc:status.append({'url':endpoint,'error_type':type(exc).__name__})
 if not releases:
  try:
   r=get(NSO)
   if r.status_code==200:
    (ROOT/'nso_public_report.html').write_text(r.text,encoding='utf-8');soup=BeautifulSoup(r.text,'html.parser')
    dates={node.get('property') or node.get('name'):node.get('content') for node in soup.find_all('meta') if any(k in str(node.get('property','')) for k in ['published','modified'])}
    body=soup.find('article') or soup.find('main') or soup
    releases.append({'id':None,'title':soup.title.get_text() if soup.title else '', 'published_at':dates.get('article:published_time'),'modified_at':dates.get('article:modified_time'),'source_url':NSO,'text':body.get_text(' ',strip=True),'vintage_verified':False})
  except requests.RequestException as exc:status.append({'url':NSO,'error_type':type(exc).__name__})
 (ROOT/'documents.json').write_text(json.dumps(documents,indent=2,ensure_ascii=False),encoding='utf-8')
 (ROOT/'macro_releases.json').write_text(json.dumps(releases,indent=2,ensure_ascii=False),encoding='utf-8')
 manifest={'retrieved_utc':datetime.now(timezone.utc).isoformat(),'document_links_discovered':len(documents),'pdfs_downloaded':sum('local_file' in d for d in documents),'macro_release_pages':len(releases),'requests':status,'training_policy':'Raw staging only. PDF filename dates are not verified publication dates; macro revisions not certified. No current values backfilled into history.'}
 (ROOT/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8');print(json.dumps(manifest,indent=2),flush=True)

if __name__=='__main__':main()
