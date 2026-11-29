"""Inspect publicly linked issuer JavaScript for documented-in-site archive routes."""
import json,re
from pathlib import Path
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor
import requests
from bs4 import BeautifulSoup
ROOT=Path('data/public_fundamentals');OUT=ROOT/'multi_period'
soup=BeautifulSoup((ROOT/'fpt_disclosures.html').read_text(encoding='utf-8'),'html.parser')
urls=list(dict.fromkeys(urljoin('https://fpt.com',s['src']) for s in soup.find_all('script',src=True)))

def inspect(url):
 try:
  r=requests.get(url,timeout=25)
  if r.status_code!=200:return {'source':url,'status':r.status_code}
  # Only endpoint route strings and archive-specific snippets; no tokens or unrelated application state.
  endpoints=sorted(set(re.findall(r'["\x27`](/api/[^"\x27`\s]{1,180})["\x27`]',r.text)))
  snippets=re.findall(r'.{0,100}(?:disclosures|disclosure|financial-report|annual-report|[?&]year=).{0,160}',r.text,re.I)
  return {'source':url,'endpoints':endpoints,'archive_snippets':snippets[:12]}
 except requests.RequestException as exc:return {'source':url,'error_type':type(exc).__name__}

with ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(inspect,urls))
(OUT/'archive_route_discovery.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
for r in results:
 if r.get('endpoints') or r.get('archive_snippets'):print(json.dumps(r),flush=True)
