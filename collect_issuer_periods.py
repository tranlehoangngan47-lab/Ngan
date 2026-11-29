"""Expand a bounded multi-period pilot from public issuer pages, without browser sessions."""
import hashlib,json,re,time
from pathlib import Path
from urllib.parse import urljoin,urlparse
import pandas as pd,requests
from bs4 import BeautifulSoup

ROOT=Path('data/public_fundamentals');OUT=ROOT/'multi_period'
HPG='https://www.hoaphat.com.vn/quan-he-co-dong/bao-cao-tai-chinh'

def main():
 OUT.mkdir(exist_ok=True);rows=[];errors=[]
 fpt=pd.read_csv(ROOT/'financial_disclosures.csv');selection=fpt[fpt.title.str.contains('tài chính',case=False)&fpt.title.str.contains('hợp nhất',case=False)]
 for row in selection.to_dict('records'):
  if any(t in row['title'].lower() for t in ('quý 1','quý 2','quý 3','bán niên','năm 2025')):rows.append(row)
 session=requests.Session();session.headers['User-Agent']='Academic research, public issuer reports'
 try:
  response=session.get(HPG,timeout=40);response.raise_for_status();response.encoding='utf-8';(OUT/'hpg_reports.html').write_text(response.text,encoding='utf-8');soup=BeautifulSoup(response.text,'html.parser')
  for anchor in soup.find_all('a',href=True):
   url=urljoin(HPG,anchor['href'])
   if '.pdf' not in url.lower() or urlparse(url).hostname not in ('file.hoaphat.com.vn','www.hoaphat.com.vn','hoaphat.com.vn'):continue
   card=anchor
   for _ in range(5):
    text=card.get_text(' ',strip=True);dates=re.findall(r'\b\d{2}/\d{2}/\d{4}\b',text)
    if dates:break
    if card.parent is None:break
    card=card.parent
   if not dates:continue
   title=text.split(dates[0])[0].strip();lower=(title+' '+url).lower()
   if not ('hợp nhất' in lower or 'hop-nhat' in lower):continue
   date=pd.to_datetime(dates[0],format='%d/%m/%Y')
   rows.append({'symbol':'HPG','title':title[:350],'source_listed_update_date':date.strftime('%Y-%m-%d'),'available_from_conservative':(date+pd.Timedelta(days=1)).strftime('%Y-%m-%d'),'document_url':url,'source_url':HPG,'original_publication_time_verified':False,'version_status':'Issuer-listed update date; original vintage not certified'})
 except requests.RequestException as exc:errors.append({'source':'HPG','error_type':type(exc).__name__})
 # Four most recent HPG consolidated reports; all six identified FPT versions.
 fpt_rows=[r for r in rows if r['symbol']=='FPT'];hpg_rows=sorted([r for r in rows if r['symbol']=='HPG'],key=lambda r:r['source_listed_update_date'],reverse=True)
 hpg_rows=list({r['document_url']:r for r in hpg_rows}.values())
 rows=list({r['document_url']:r for r in fpt_rows+hpg_rows[:4]}.values())
 old=json.loads((ROOT/'documents.json').read_text(encoding='utf-8'));cached={r['document_url']:r.get('local_file') for r in old if r.get('local_file')}
 if (OUT/'documents.csv').exists():cached.update({r['document_url']:r['local_file'] for r in pd.read_csv(OUT/'documents.csv').to_dict('records') if r.get('local_file')})
 downloaded=[]
 for row in rows:
  try:
   local=cached.get(row['document_url']);path=ROOT/local if local else None
   if path is None or not path.exists():
    r=session.get(row['document_url'],timeout=60);r.raise_for_status()
    if not r.content.startswith(b'%PDF'):raise ValueError('not_pdf')
    digest=hashlib.sha256(r.content).hexdigest();path=ROOT/(row['symbol']+'_'+digest[:16]+'.pdf');path.write_bytes(r.content)
   row.update(local_file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),training_eligible=False)
   downloaded.append(row);print(row['symbol'],row['source_listed_update_date'],path.name,flush=True)
  except Exception as exc:errors.append({'url':row['document_url'],'error_type':type(exc).__name__})
  time.sleep(.3)
 pd.DataFrame(downloaded).to_csv(OUT/'documents.csv',index=False,encoding='utf-8-sig')
 (OUT/'collection_status.json').write_text(json.dumps({'downloaded_documents':len(downloaded),'symbols':sorted({r['symbol'] for r in downloaded}),'errors':errors,'training_changed':False},indent=2));print('Multi-period collection finished',flush=True)

if __name__=='__main__':main()
