"""Collect public market endpoints only; never access account or order APIs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import threading
import time

import pandas as pd
import urllib3

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'data/dnse_live/market_snapshot'
FIELDS = ['symbol', 'board_id', 'trade_date', 'trade_time', 'match_price',
          'avg_price', 'volume_raw', 'gross_trade_amount_raw', 'definition_time',
          'basic_price', 'ceiling_price', 'floor_price', 'reference_session_safe', 'fetched_at_utc']


def select_board(payload, key, symbol):
    rows = payload if isinstance(payload, list) else payload.get(key, []) if isinstance(payload, dict) else []
    if isinstance(rows, dict):
        rows = [rows]
    return next((r for r in rows if r.get('symbol') == symbol and r.get('boardId') == 'G1'), {})


def timestamp(value):
    # REST market-data timestamps without timezone are explicitly GMT+7.
    try:
        dt = pd.Timestamp(value)
        if pd.isna(dt):
            return None
        return dt.tz_localize('Asia/Ho_Chi_Minh') if dt.tz is None else dt.tz_convert('Asia/Ho_Chi_Minh')
    except (ValueError, TypeError):
        return None


def normalize_record(symbol, trade_payload, definition_payload, fetched_at):
    trade = select_board(trade_payload, 'trades', symbol)
    definition = select_board(definition_payload, 'data', symbol)
    tt, dt = timestamp(trade.get('time')), timestamp(definition.get('time'))
    if tt is None or not trade:
        return None
    def num(value):
        value = pd.to_numeric(value, errors='coerce')
        return float(value) if pd.notna(value) and float('-inf') < value < float('inf') else None
    price, basic, ceiling, floor = [num(v) for v in (
        trade.get('matchPrice'), definition.get('basicPrice'),
        definition.get('ceilingPrice'), definition.get('floorPrice'))]
    if price is None or price <= 0:
        return None
    # End-of-day security definitions can have rolled to the next session.
    # Date equality alone does not establish that they apply to the last trade.
    safe = (dt is not None and dt.date() == tt.date() and dt <= tt
            and all(v is not None and v > 0 for v in (basic, ceiling, floor))
            and floor <= basic <= ceiling and floor <= price <= ceiling)
    return dict(zip(FIELDS, [symbol, 'G1', str(tt.date()), tt.isoformat(), price,
        num(trade.get('avgPrice')), num(trade.get('totalVolumeTraded')),
        num(trade.get('grossTradeAmount')), dt.isoformat() if dt is not None else '',
        basic, ceiling, floor, bool(safe), fetched_at]))


def publish_cache(results, requested, auth_failure=False, rate_limit=False, rate_headers=None):
    rows = []
    for path in sorted((OUT / 'raw').glob('*.json')):
        data = json.loads(path.read_text(encoding='utf-8'))
        row = normalize_record(data['symbol'], data.get('trade', {}), data.get('secdef', {}), data['fetched_at_utc'])
        if row:
            rows.append(row)
    frame = pd.DataFrame(rows, columns=FIELDS)
    tmp = OUT / 'quotes.tmp'
    frame.to_csv(tmp, index=False)
    tmp.replace(OUT / 'quotes.csv')
    manifest = {'updated_utc':datetime.now(timezone.utc).isoformat(), 'requested':requested,
        'stored_quotes':len(rows), 'reference_session_safe':int(frame.reference_session_safe.sum()),
        'auth_failure':auth_failure, 'rate_limit':rate_limit, 'rate_headers':rate_headers or {},
        'attempted':sum(bool(r.get('statuses')) for r in results),
        'board':'G1', 'results':results,
        'units':'Price, volume and turnover retained in native DNSE REST units; no assumed currency conversion.'}
    (OUT / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k:v for k,v in manifest.items() if k != 'results'}, ensure_ascii=False), flush=True)


class RateAwarePool(urllib3.PoolManager):
    def request(self, *args, **kwargs):
        response = super().request(*args, **kwargs)
        self.rate_headers = {name: response.headers[name] for name in (
            'X-RateLimit-Limit','X-RateLimit-Remaining','X-RateLimit-Reset','Retry-After') if name in response.headers}
        return response


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--symbols', help='Comma-separated inventory symbols; omitted = all stocks')
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--resume', action='store_true', help='Skip cached symbols with both endpoints successful')
    parser.add_argument('--rebuild-only', action='store_true', help='Publish existing cache without network requests')
    args = parser.parse_args()
    os.chdir(ROOT)
    os.environ['DEBUG'] = 'false'
    from market_config import client
    inventory = pd.read_csv(ROOT / 'data/dnse_inventory/stocks.csv')
    selected = list(dict.fromkeys(args.symbols.upper().split(','))) if args.symbols else inventory.symbol.tolist()
    if not set(selected).issubset(set(inventory.symbol)) or any(not re.fullmatch('[A-Z][A-Z0-9]{1,9}', s) for s in selected):
        parser.error('Only known stock symbols are permitted')
    OUT.mkdir(parents=True, exist_ok=True)
    raw_dir = OUT / 'raw'
    raw_dir.mkdir(exist_ok=True)
    if args.rebuild_only:
        cached = [json.loads(p.read_text(encoding='utf-8')) for p in raw_dir.glob('*.json')]
        limited = any(429 in d.get('statuses',{}).values() for d in cached)
        publish_cache([{'symbol':d['symbol'],'statuses':d.get('statuses',{})} for d in cached], len(selected), rate_limit=limited)
        return
    if args.resume:
        successful = set()
        for path in raw_dir.glob('*.json'):
            data = json.loads(path.read_text(encoding='utf-8'))
            fetched = timestamp(data.get('fetched_at_utc'))
            if data.get('statuses') == {'trade':200,'secdef':200} and fetched is not None and fetched.date() == pd.Timestamp.now(tz='Asia/Ho_Chi_Minh').date():
                successful.add(data['symbol'])
        selected = [s for s in selected if s not in successful]
    local, rate_lock, halt = threading.local(), threading.Lock(), threading.Event()
    auth_failure, rate_limit = threading.Event(), threading.Event()
    rate_headers = {}
    next_call = [0.0]
    def collect(symbol):
        if halt.is_set():
            return {'symbol': symbol, 'state': 'skipped_after_api_limit_or_auth_failure'}
        if not hasattr(local, 'client'):
            local.client = client()
            local.client._http = RateAwarePool(timeout=urllib3.Timeout(connect=5, read=15), retries=False)
        c = local.client
        payloads, statuses = {}, {}
        for name, method in [('trade', c.get_latest_trade), ('secdef', c.get_security_definition)]:
            if halt.is_set():
                break
            for attempt in range(3):
                with rate_lock:
                    delay = max(0, next_call[0] - time.monotonic())
                    next_call[0] = max(next_call[0], time.monotonic()) + .12
                if delay:
                    time.sleep(delay)
                if halt.is_set():
                    break
                try:
                    code, body = method(symbol, board_id='G1')
                    statuses[name] = code
                    if code in (401, 403):
                        auth_failure.set(); halt.set(); break
                    if code == 429:
                        rate_limit.set(); halt.set()
                        with rate_lock:
                            rate_headers.update(c._http.rate_headers)
                        break
                    if code in (500, 502, 503, 504):
                        time.sleep(2 ** attempt); continue
                    if code == 200:
                        payloads[name] = json.loads(body) if isinstance(body, str) else body
                    break
                except (urllib3.exceptions.HTTPError, ValueError) as exc:
                    statuses[name] = type(exc).__name__
                    if attempt < 2:
                        time.sleep(2 ** attempt)
        fetched = datetime.now(timezone.utc).isoformat()
        if payloads:
            path = raw_dir / f'{symbol}.json'
            temp = path.with_suffix('.tmp')
            temp.write_text(json.dumps({'symbol':symbol, 'fetched_at_utc':fetched, 'statuses':statuses, **payloads}, ensure_ascii=False), encoding='utf-8')
            temp.replace(path)
        row = normalize_record(symbol, payloads.get('trade', {}), payloads.get('secdef', {}), fetched)
        return {'symbol':symbol, 'state':'collected' if row else 'no_trade', 'statuses':statuses}
    status = []
    with ThreadPoolExecutor(max_workers=max(1, min(args.workers, 4))) as pool:
        for i, result in enumerate(pool.map(collect, selected), 1):
            status.append(result)
            if i % 100 == 0 or i == len(selected):
                print(f'Processed {i}/{len(selected)}', flush=True)
    publish_cache(status,len(selected),auth_failure.is_set(),rate_limit.is_set(),rate_headers)
    if halt.is_set():
        raise SystemExit(2 if rate_limit.is_set() else 1)


if __name__ == '__main__':
    main()
