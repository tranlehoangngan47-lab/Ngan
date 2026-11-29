"""Read public archive records embedded in the issuer HTML, including declared release dates."""
import json,re
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urljoin
import pandas as pd
ROOT=Path('data/public_fundamentals');OUT=ROOT/'multi_period'
payload=(OUT/'fpt_public_payload.txt').read_text(encoding='utf-8');decoder=json.JSONDecoder();rows=[]
for match in re.finditer(r'\{"id":\d+,"name":',payload):
 try:record=decoder.raw_decode(payload[match.start():])[0]
 except ValueError:continue
 if not record.get('pdfUrl') or not record.get('actualPublishedAt'):continue
 date=str(record['actualPublishedAt'])[:10]
 if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',date):continue
 name=record['name'];url=urljoin('https://fpt.com',record['pdfUrl'])
 if not url.startswith('https://fpt.com/'):continue
 rows.append({'symbol':'FPT','title':name,'document_url':url,'issuer_declared_published_date':date,'available_from_conservative':(pd.Timestamp(date)+pd.Timedelta(days=1)).strftime('%Y-%m-%d'),'date_evidence':'Issuer public archive actualPublishedAt field','date_metadata_verified':True,'file_revision_history_verified':False,'first_observed_utc':datetime.now(timezone.utc).isoformat(),'source_url':'https://fpt.com/vi/nha-dau-tu/thong-tin-cong-bo'})
f=pd.DataFrame(rows).drop_duplicates('document_url').sort_values('issuer_declared_published_date');assert not f.empty
f.to_csv(OUT/'fpt_archive_catalog.csv',index=False,encoding='utf-8-sig')
financial=f[f.title.str.contains('tài chính|financial statement',case=False,regex=True)&f.title.str.contains('hợp nhất|consolidated',case=False,regex=True)].copy()
financial.to_csv(OUT/'fpt_historical_consolidated_catalog.csv',index=False,encoding='utf-8-sig')
summary={'all_dated_pdf_records':len(f),'consolidated_financial_records':len(financial),'first_release':financial.issuer_declared_published_date.min(),'last_release':financial.issuer_declared_published_date.max(),'date_source':'Issuer actualPublishedAt; not PDF filename','file_revision_history_verified':False}
(OUT/'archive_catalog_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary));print(financial.groupby(financial.issuer_declared_published_date.str[:4]).size().to_string())
