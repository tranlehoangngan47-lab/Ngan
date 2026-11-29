"""Match public issuer listing dates to PDF URLs; no date inferred from filenames."""
import json,re
from pathlib import Path
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import pandas as pd

ROOT=Path('data/public_fundamentals')
SOURCE='https://fpt.com/vi/nha-dau-tu/thong-tin-cong-bo'

def main():
 soup=BeautifulSoup((ROOT/'fpt_disclosures.html').read_text(encoding='utf-8'),'html.parser');rows=[]
 for span in soup.find_all('span'):
  if 'Cập nhật' not in span.get_text():continue
  match=re.search(r'\d{2}/\d{2}/\d{4}',span.get_text())
  if not match:continue
  card=span.parent.parent;date=pd.to_datetime(match.group(),format='%d/%m/%Y');title=card.get_text(' ',strip=True).split('Cập nhật')[0].strip()
  links=[urljoin(SOURCE,a['href']) for a in card.find_all('a',href=True) if '/api/media/' in a['href'] and '.pdf' in a['href']]
  for url in set(links):rows.append({'symbol':'FPT','title':title,'source_listed_update_date':date.strftime('%Y-%m-%d'),'available_from_conservative':(date+pd.Timedelta(days=1)).strftime('%Y-%m-%d'),'document_url':url,'source_url':SOURCE,'original_publication_time_verified':False,'date_evidence':'Public issuer listing update date; intraday time unknown','version_status':'Original publication and revision history not independently certified'})
 f=pd.DataFrame(rows).drop_duplicates('document_url');assert not f.empty
 f.to_csv(ROOT/'issuer_disclosures.csv',index=False,encoding='utf-8-sig')
 financial=f[f.title.str.contains('tài chính|kết quả kinh doanh|thường niên',case=False,regex=True)].copy();financial.to_csv(ROOT/'financial_disclosures.csv',index=False,encoding='utf-8-sig')
 docs=json.loads((ROOT/'documents.json').read_text());by_url={r['document_url']:r for r in docs}
 for row in financial.to_dict('records'):by_url[row['document_url']]={**by_url.get(row['document_url'],{}),**row}
 (ROOT/'documents.json').write_text(json.dumps(list(by_url.values()),indent=2,ensure_ascii=False),encoding='utf-8')
 summary={'issuer':'FPT','dated_pdf_disclosures':len(f),'financial_disclosures':len(financial),'earliest_listing_date':f.source_listed_update_date.min(),'latest_listing_date':f.source_listed_update_date.max(),'date_policy':'Use no earlier than day after issuer-listed update; do not assume original vintages certified','training_changed':False}
 (ROOT/'disclosure_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary),flush=True)

if __name__=='__main__':main()
