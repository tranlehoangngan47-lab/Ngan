"""Download public ICB classifications; no brokerage credentials are transmitted."""
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'data/dnse_inventory'
URL = 'https://iq.vietcap.com.vn/api/iq-insight-service/v2/company/search-bar?language=1'


def normalize_sectors(payload, inventory, fetched):
    if not isinstance(payload, dict) or not isinstance(payload.get('data'), list):
        raise ValueError('Unexpected classification response')
    symbols = set(inventory.symbol)
    rows = []
    for company in payload['data']:
        symbol = str(company.get('code', '')).strip().upper()
        if (symbol not in symbols or company.get('isIndex') is True
                or str(company.get('floor', '')).upper() not in {'HOSE','HNX','UPCOM'}):
            continue
        level2 = company.get('icbLv2') or {}
        if not str(level2.get('name') or '').strip() or not level2.get('code'):
            continue
        row = {'symbol':symbol, 'sector':str(level2['name']).strip(),
               'source':'Vietcap IQ', 'classification_system':'ICB',
               'classification_level':2, 'fetched_at_utc':fetched, 'source_url':URL,
               'source_exchange':company['floor'], 'source_company_name':company.get('name','')}
        for level in range(1, 5):
            sector = company.get(f'icbLv{level}') or {}
            row[f'sector_l{level}'] = str(sector.get('name') or '').strip()
            row[f'icb_code_l{level}'] = str(sector.get('code') or '').strip()
        rows.append(row)
    if not rows:
        raise ValueError('No inventory stocks classified; existing mapping has been kept')
    frame = pd.DataFrame(rows).drop_duplicates()
    conflicts = frame[frame.symbol.duplicated(keep=False)]
    if not conflicts.empty:
        raise ValueError('Conflicting classification rows: ' + ', '.join(conflicts.symbol.unique()))
    return frame.sort_values('symbol').reset_index(drop=True)


def main():
    inventory = pd.read_csv(OUT / 'stocks.csv')
    response = requests.get(URL, headers={'User-Agent':'Mozilla/5.0', 'Accept':'application/json'}, timeout=30)
    response.raise_for_status()
    payload = response.json()
    fetched = datetime.now(timezone.utc).isoformat()
    frame = normalize_sectors(payload, inventory, fetched)
    mapping = OUT / 'stock_sectors.csv'
    if mapping.exists():
        previous = pd.read_csv(mapping)
        if len(frame) < len(previous):
            raise ValueError('New source covers fewer symbols; existing mapping has been kept')
        backup = OUT / 'stock_sectors_manual_backup.csv'
        if not backup.exists() and 'source' not in previous.columns:
            shutil.copy2(mapping, backup)
    raw = OUT / 'sector_classification_vietcap.json'
    temp = raw.with_suffix('.tmp')
    temp.write_text(json.dumps({'fetched_at_utc':fetched, 'source_url':URL, 'payload':payload}, ensure_ascii=False), encoding='utf-8')
    temp.replace(raw)
    temp = mapping.with_suffix('.tmp')
    frame.to_csv(temp, index=False, encoding='utf-8-sig')
    temp.replace(mapping)
    missing = inventory[~inventory.symbol.isin(frame.symbol)]
    missing.to_csv(OUT / 'stock_sectors_unmatched.csv', index=False, encoding='utf-8-sig')
    summary = {'source':'Vietcap IQ', 'source_url':URL, 'classification_system':'ICB',
               'classification_level':2, 'fetched_at_utc':fetched, 'inventory_symbols':inventory.symbol.nunique(),
               'mapped_symbols':len(frame), 'unmapped_symbols':len(missing), 'sector_count':frame.sector.nunique(),
               'missing_symbols':missing.symbol.tolist(),
               'coverage_by_exchange':inventory.assign(mapped=inventory.symbol.isin(frame.symbol)).groupby('exchange').agg(
                   symbols=('symbol','size'), mapped=('mapped','sum')).reset_index().to_dict('records')}
    (OUT / 'stock_sectors_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
