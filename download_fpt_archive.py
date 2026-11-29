"""Download the issuer-declared consolidated archive, preserving hashes and versions."""
import csv,hashlib,json,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests
ROOT=Path('data/public_fundamentals');OUT=ROOT/'multi_period'
catalog=list(csv.DictReader(open(OUT/'fpt_historical_consolidated_catalog.csv',encoding='utf-8-sig')))
cached={r['document_url']:r['local_file'] for r in csv.DictReader(open(OUT/'documents.csv',encoding='utf-8-sig'))}
if (OUT/'fpt_downloaded_archive.csv').exists():cached.update({r['document_url']:r['local_file'] for r in csv.DictReader(open(OUT/'fpt_downloaded_archive.csv',encoding='utf-8-sig')) if r.get('local_file')})

def fetch(row):
 try:
  filename=cached.get(row['document_url']);path=ROOT/filename if filename else None
  if path is None or not path.exists():
   response=requests.get(row['document_url'],timeout=60);response.raise_for_status()
   if not response.content.startswith(b'%PDF'):return {**row,'status':'not_pdf','local_file':'','sha256':''}
   digest=hashlib.sha256(response.content).hexdigest();path=ROOT/('FPT_'+digest[:16]+'.pdf');path.write_bytes(response.content)
  return {**row,'status':'downloaded','local_file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
 except requests.RequestException as exc:return {**row,'status':type(exc).__name__,'local_file':'','sha256':''}
 finally:time.sleep(.4)

with ThreadPoolExecutor(max_workers=2) as pool:
 results=[]
 for row in pool.map(fetch,catalog):
  results.append(row);print(row['issuer_declared_published_date'],row['status'],flush=True)
with (OUT/'fpt_downloaded_archive.csv').open('w',encoding='utf-8-sig',newline='') as file:
 writer=csv.DictWriter(file,fieldnames=list(results[0]));writer.writeheader();writer.writerows(results)
summary={'requested':len(results),'downloaded_records':sum(r['status']=='downloaded' for r in results),'unique_files':len({r['local_file'] for r in results if r['local_file']}),'first_release':min(r['issuer_declared_published_date'] for r in results),'last_release':max(r['issuer_declared_published_date'] for r in results),'failures':[{'url':r['document_url'],'status':r['status']} for r in results if r['status']!='downloaded'],'training_changed':False}
(OUT/'fpt_archive_download_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary),flush=True)
