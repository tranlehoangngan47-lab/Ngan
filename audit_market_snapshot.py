"""Reconcile native DNSE REST totals against the existing daily candle archive."""
import json
from pathlib import Path
import numpy as np
import pandas as pd


def main():
    root = Path(__file__).resolve().parent
    quotes = pd.read_csv(root / 'data/dnse_live/market_snapshot/quotes.csv')
    prices = pd.read_csv(root / 'data/dnse_alltime/prices_daily_all.csv', usecols=['symbol','date','close','volume'])
    latest = prices.date.max()
    candles = prices[prices.date.eq(latest)]
    inventory = pd.read_csv(root / 'data/dnse_inventory/stocks.csv', usecols=['symbol','exchange'])
    candles = candles.merge(inventory,on='symbol',how='left',validate='one_to_one')
    joined = candles.merge(quotes, left_on=['symbol','date'], right_on=['symbol','trade_date'], how='left', validate='one_to_one')
    joined['price_matches'] = np.isclose(joined.close, joined.match_price, rtol=0, atol=1e-6)
    joined['volume_ratio'] = joined.volume / joined.volume_raw.where(joined.volume_raw.gt(0))
    joined['amount_ratio'] = joined.gross_trade_amount_raw / (joined.avg_price * joined.volume_raw).where((joined.avg_price * joined.volume_raw).gt(0))
    matched = joined[joined.price_matches]
    summary = {
        'candle_date':latest, 'latest_candle_symbols':len(candles), 'stored_api_quotes':len(quotes),
        'same_date_quotes':int(joined.trade_date.notna().sum()), 'same_date_and_price':len(matched),
        'positive_api_turnover_matched':int(matched.gross_trade_amount_raw.gt(0).sum()),
        'references_updated_after_trade':int((pd.to_datetime(quotes.definition_time, utc=True, format='mixed', errors='coerce') > pd.to_datetime(quotes.trade_time, utc=True, format='mixed', errors='coerce')).sum()),
        'volume_ratio_median':float(matched.volume_ratio.median()),
        'volume_ratio_equal_10':int(np.isclose(matched.volume_ratio,10,rtol=0,atol=1e-6).sum()),
        'amount_div_avg_price_raw_volume_median':float(matched.amount_ratio.median()),
        'by_exchange':matched.groupby('exchange').agg(
            symbols=('symbol','size'), volume_ratio_median=('volume_ratio','median'),
            amount_ratio_median=('amount_ratio','median')).reset_index().to_dict('records'),
        'policy':'Use raw G1 grossTradeAmount for area only; keep candle volume unchanged. Reject stale dates, mismatched closing prices, and definitions updated after last trade.'}
    out = root / 'outputs/data_audit'
    out.mkdir(exist_ok=True, parents=True)
    joined.to_csv(out / 'dnse_snapshot_reconciliation.csv', index=False)
    (out / 'dnse_snapshot_reconciliation.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
