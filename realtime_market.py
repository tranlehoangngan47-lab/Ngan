"""Shared, read-only DNSE WebSocket feed and timestamp-safe UI projections."""
import asyncio
import atexit
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import threading
import time

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent


def local_time(value):
    try:
        if value is None:
            return None
        if isinstance(value, (int, float)):
            stamp = pd.Timestamp(value, unit='ms' if value > 1e12 else 's', tz='UTC')
        else:
            stamp = pd.Timestamp(value)
            stamp = stamp.tz_localize('Asia/Ho_Chi_Minh') if stamp.tz is None else stamp
        return None if pd.isna(stamp) else stamp.tz_convert('Asia/Ho_Chi_Minh')
    except (TypeError,ValueError,OverflowError):
        return None


class LiveMarketFeed:
    """One shared feed per server, not one set of sockets per browser session.

    Eight shards of <=190 daily-candle streams cover the inventory. A ninth
    connection carries G1 trades/definitions for the original 30 stocks plus
    five indices. This stays within DNSE's 10 connections, 200 streams/socket.
    """
    def __init__(self, symbols, enabled=True):
        self.symbols = tuple(sorted(set(symbols)))
        self.lock = threading.RLock()
        self.stop_event = threading.Event()
        self.state = {'bars':{}, 'quotes':{}, 'definitions':{}, 'indices':{}, 'daily_bars':{},
                      'connections':{}, 'events':0, 'last_event_time':None,
                      'enabled':enabled, 'server_pid':os.getpid(), 'started_at':datetime.now(timezone.utc).isoformat()}
        self.thread = None
        cached = ROOT / 'data/dnse_live/realtime_state.json'
        if enabled and cached.exists():
            try:
                old = json.loads(cached.read_text(encoding='utf-8'))
                for key in ['bars','quotes','definitions','indices','daily_bars']:
                    self.state[key] = old.get(key,{})
            except (OSError,ValueError):
                pass
        if enabled:
            self.thread = threading.Thread(target=self._run,name='dnse-live-market',daemon=True)
            self.thread.start()
            atexit.register(self.stop)

    def snapshot(self):
        with self.lock:
            return deepcopy(self.state)

    def stop(self):
        self.stop_event.set()

    def _received(self, bucket, symbol, data, stamp):
        if stamp is None:
            return False
        with self.lock:
            old = self.state[bucket].get(symbol)
            if old and local_time(old.get('event_time')) and local_time(old['event_time']) > stamp:
                return False
            self.state[bucket][symbol] = {**data,'event_time':stamp.isoformat()}
            self.state['events'] += 1
            self.state['last_event_time'] = stamp.isoformat()
            return True

    def on_bar(self, event):
        row = asdict(event) if not isinstance(event,dict) else event
        if row.get('resolution') != '1D' or row.get('type') not in (None,'STOCK'):
            return
        day = local_time(row.get('time'))
        updated = local_time(row.get('lastUpdated')) or day
        if day is None or not row.get('symbol') or float(row.get('close') or 0) <= 0:
            return
        data = {key:row.get(key) for key in ['symbol','open','high','low','close','volume']}
        data['date'] = str(day.date())
        if not self._received('bars',row['symbol'],data,updated):
            return
        with self.lock:
            days = self.state['daily_bars']
            days.setdefault(data['date'],{})[row['symbol']] = {**data,'event_time':updated.isoformat()}
            for date in sorted(days)[:-10]:
                del days[date]

    def on_definition(self, event):
        row = asdict(event) if not isinstance(event,dict) else event
        if row.get('boardId') == 'G1':
            self._received('definitions',row['symbol'],row,local_time(row.get('time')))

    def on_trade(self, event):
        row = asdict(event) if not isinstance(event,dict) else event
        if row.get('boardId') != 'G1':
            return
        stamp = local_time(row.get('time'))
        if stamp is None or float(row.get('price',0) or 0) <= 0:
            return
        data = {'symbol':row['symbol'],'board_id':'G1','trade_date':str(stamp.date()),
                'trade_time':stamp.isoformat(),'match_price':row['price'],
                'avg_price':row.get('avgPrice'),'volume_raw':row.get('totalVolumeTraded'),
                'gross_trade_amount_raw':row.get('grossTradeAmount')}
        self._received('quotes',row['symbol'],data,stamp)

    def on_index(self, event):
        row = asdict(event) if not isinstance(event,dict) else event
        self._received('indices',row['indexName'],row,local_time(row.get('transactTime')))

    def connection_state(self, name, **fields):
        with self.lock:
            self.state['connections'][name] = {**self.state['connections'].get(name,{}),**fields}

    async def _socket(self, name, symbols, extras=False):
        from market_config import credentials
        from dnse import TradingClient
        cfg = credentials()
        if not all(cfg.values()):
            self.connection_state(name,state='error',error='MissingCredentials'); return
        # The SDK's log messages may include protocol details. Keep only our
        # explicit status fields; never persist credentials or authentication frames.
        for logger_name in list(logging.root.manager.loggerDict):
            if logger_name.startswith('dnse.'):
                logging.getLogger(logger_name).disabled = True
        delay = 5
        while not self.stop_event.is_set():
            client = TradingClient(api_key=cfg['DNSE_API_KEY'],api_secret=cfg['DNSE_API_SECRET'],
                                   auto_reconnect=True,max_retries=2,timeout=15)
            failed = asyncio.Event()
            def error(exc):
                text = str(exc).lower()
                kind = 'SubscriptionLimit' if 'limit' in text or 'quota' in text else type(exc).__name__
                self.connection_state(name,state='error',error=kind)
                failed.set()
            client.on('error',error)
            client.on('reconnecting',lambda _:self.connection_state(name,state='reconnecting'))
            client.on('reconnected',lambda _:self.connection_state(name,state='connected'))
            self.connection_state(name,state='connecting',symbols=len(symbols))
            try:
                await client.connect()
                if extras:
                    await client.subscribe_trade_extra(list(symbols),board_id='G1',on_trade_extra=self.on_trade)
                    await client.subscribe_sec_def(list(symbols),board_id='G1',on_sec_def=self.on_definition)
                    for index in ['VNINDEX','VN30','HNX','UPCOM','HNX30']:
                        await client.subscribe_market_index(index,on_market_index=self.on_index if index=='VNINDEX' else None)
                else:
                    await client.subscribe_ohlc(list(symbols),resolution='1D',on_ohlc=self.on_bar)
                await asyncio.sleep(1)
                if failed.is_set():
                    raise RuntimeError('SubscriptionRejected')
                self.connection_state(name,state='connected',error=None)
                delay = 5
                while not self.stop_event.is_set() and not failed.is_set():
                    await asyncio.sleep(2)
                    self.connection_state(name,state='connected' if client.is_healthy else 'reconnecting')
            except Exception as exc:
                if not failed.is_set():
                    self.connection_state(name,state='error',error=type(exc).__name__)
            finally:
                await client.disconnect()
            if not self.stop_event.is_set():
                # Bounded backoff; no REST polling when the market is quiet.
                if failed.is_set():delay=max(delay,60)
                for _ in range(delay):
                    if self.stop_event.is_set():break
                    await asyncio.sleep(1)
                delay = min(delay*2,60)
        self.connection_state(name,state='stopped')

    async def _persist(self):
        path = ROOT / 'data/dnse_live/realtime_state.json'
        while not self.stop_event.is_set():
            state = self.snapshot()
            state['heartbeat_utc'] = datetime.now(timezone.utc).isoformat()
            try:
                temp = path.with_suffix('.tmp')
                temp.write_text(json.dumps(state,ensure_ascii=False,default=str),encoding='utf-8')
                temp.replace(path)
            except OSError:
                pass
            await asyncio.sleep(10)

    async def _main(self):
        shards = [self.symbols[i:i+190] for i in range(0,len(self.symbols),190)]
        if len(shards)>9:
            raise ValueError('Inventory exceeds configured connection budget')
        backup = ROOT / 'data/dnse_inventory/stock_sectors_manual_backup.csv'
        extras = pd.read_csv(backup).symbol.tolist()[:30] if backup.exists() else list(self.symbols[:30])
        tasks = [asyncio.create_task(self._socket(f'candles-{i+1}',group)) for i,group in enumerate(shards)]
        tasks += [asyncio.create_task(self._socket('trades-indices',extras,extras=True)),asyncio.create_task(self._persist())]
        await asyncio.gather(*tasks)

    def _run(self):
        os.environ['DEBUG'] = 'false'
        try:
            asyncio.run(self._main())
        except Exception as exc:
            self.connection_state('service',state='error',error=type(exc).__name__)


def live_status(state, now=None):
    now = local_time(now) if now is not None else pd.Timestamp.now(tz='Asia/Ho_Chi_Minh')
    if not state.get('enabled'):
        return 'Realtime tắt'
    connections = state.get('connections',{})
    connected = sum(c.get('state')=='connected' for c in connections.values())
    if not connected:
        return 'Đang kết nối WebSocket' if not any(c.get('state')=='error' for c in connections.values()) else 'WebSocket mất kết nối'
    bars = [r for r in state.get('bars',{}).values() if r.get('date')==str(now.date())]
    if not bars:
        return f'WS {connected}/{len(connections)} · Chờ giao dịch' + (' · Cuối tuần' if now.weekday()>=5 else '')
    stamp = max(local_time(b['event_time']) for b in bars)
    age = max(0,(now-stamp).total_seconds())
    prefix = 'REALTIME' if age<120 else 'Dữ liệu gần nhất'
    return f'{prefix} · {stamp:%H:%M:%S} · WS {connected}/{len(connections)}'


def project_snapshot(base, state, latest, previous, now=None):
    """Overlay only today's candles; old/suspended rows are never dated forward."""
    now = local_time(now) if now is not None else pd.Timestamp.now(tz='Asia/Ho_Chi_Minh')
    frame = base.copy().set_index('symbol',drop=False)
    frame['is_realtime'] = False
    frame['quote_time'] = ''
    market_date = latest
    past_days = sorted(d for d in state.get('daily_bars',{}) if latest<d<str(now.date()))
    for date in past_days:
        for symbol, bar in state['daily_bars'][date].items():
            if symbol not in frame.index or not bar.get('close'):continue
            if date>frame.loc[symbol,'date']:
                frame.loc[symbol,'previous_close']=frame.loc[symbol,'close']
                frame.loc[symbol,'previous_date']=frame.loc[symbol,'date']
            for field in ['date','open','high','low','close','volume']:
                if bar.get(field) is not None:frame.loc[symbol,field]=bar[field]
            prev=frame.loc[symbol,'previous_close']
            frame.loc[symbol,'change_pct']=(bar['close']/prev-1)*100 if pd.notna(prev) and prev>0 else np.nan
            market_date=max(market_date,date)
    for symbol, bar in state.get('bars',{}).items():
        if symbol not in frame.index or bar.get('date')!=str(now.date()) or bar['date']<latest:
            continue
        price = float(bar.get('close') or 0)
        if price<=0:continue
        old = frame.loc[symbol].copy()
        if bar['date']>old.date:
            frame.loc[symbol,'previous_close'] = old.close
            frame.loc[symbol,'previous_date'] = old.date
        for field in ['date','open','high','low','close','volume']:
            if bar.get(field) is not None:frame.loc[symbol,field]=bar[field]
        prev = frame.loc[symbol,'previous_close']
        frame.loc[symbol,'change_pct'] = (price/prev-1)*100 if pd.notna(prev) and prev>0 else np.nan
        frame.loc[symbol,'is_realtime'] = True
        frame.loc[symbol,'quote_time'] = bar['event_time']
        market_date = max(market_date,bar['date'])
    earlier = sorted(set([latest,previous]+list(state.get('daily_bars',{}))))
    before = [d for d in earlier if d<market_date]
    return frame.reset_index(drop=True),market_date,before[-1] if before else previous


def append_live_bar(history, state, symbol, now=None):
    now = local_time(now) if now is not None else pd.Timestamp.now(tz='Asia/Ho_Chi_Minh')
    recent = [rows[symbol] for day,rows in state.get('daily_bars',{}).items() if day<=str(now.date()) and symbol in rows]
    bar = state.get('bars',{}).get(symbol)
    if bar and bar.get('date')==str(now.date()):recent.append(bar)
    if not recent:
        return history
    recent = [r for r in recent if r['date']>=history.date.max()]
    if not recent:return history
    rows=pd.DataFrame([{k:r[k] for k in ['symbol','date','open','high','low','close','volume']} for r in recent]).drop_duplicates('date',keep='last')
    return pd.concat([history[~history.date.isin(rows.date)],rows],ignore_index=True).sort_values('date')


def combined_quotes(state, cached):
    rows = []
    for symbol, tick in state.get('quotes',{}).items():
        definition = state.get('definitions',{}).get(symbol,{})
        rows.append({**tick,'definition_time':definition.get('event_time'),
                     'basic_price':definition.get('basicPrice'),'ceiling_price':definition.get('ceilingPrice'),
                     'floor_price':definition.get('floorPrice')})
    return pd.concat([cached,pd.DataFrame(rows)],ignore_index=True) if rows else cached


_shared_feed = None
_shared_lock = threading.Lock()


def shared_feed(symbols):
    global _shared_feed
    with _shared_lock:
        if _shared_feed is None:
            _shared_feed = LiveMarketFeed(symbols,enabled=os.environ.get('DSC_REALTIME_DISABLED')!='1')
    return _shared_feed


if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--seconds',type=int,default=12)
    parser.add_argument('--symbols',default='FPT,ACB,VPL')
    parser.add_argument('--all',action='store_true')
    args=parser.parse_args()
    selected=pd.read_csv(ROOT/'data/dnse_inventory/stocks.csv').symbol.tolist() if args.all else args.symbols.split(',')
    feed=LiveMarketFeed(selected)
    for _ in range(args.seconds):time.sleep(1)
    state=feed.snapshot()
    print(json.dumps({k:v for k,v in state.items() if k not in ['bars','quotes','definitions','indices','daily_bars']},ensure_ascii=False))
    feed.stop()
    if feed.thread:feed.thread.join(timeout=15)
