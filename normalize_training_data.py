"""Create a non-destructive strict research dataset from DNSE daily OHLCV."""
import json
from pathlib import Path
import numpy as np,pandas as pd
ROOT=Path('data/dnse_alltime');OUT=ROOT/'normalized';OUT.mkdir(exist_ok=True)
def main():
 f=pd.read_csv(ROOT/'prices_daily_all.csv');f['date']=pd.to_datetime(f.date);f=f.sort_values(['symbol','date']).drop_duplicates(['symbol','date'],keep='last');g=f.groupby('symbol',sort=False)
 prev=g.close.shift();prev_date=g.date.shift();f['calendar_gap_days']=(f.date-prev_date).dt.days
 f['close_return']=f.close/prev-1;f['overnight_gap']=f.open/prev-1
 base=f.quality_ok&f.open.gt(0)&f.high.gt(0)&f.low.gt(0)&f.close.gt(0)&f.volume.gt(0)&f.high.ge(f[['open','close','low']].max(axis=1))&f.low.le(f[['open','close','high']].min(axis=1))
 jump=f.close_return.abs().ge(.25)|f.overnight_gap.abs().ge(.25)
 # No corporate-action factor is available, so keep flagged rows for audit but
 # exclude them from model eligibility. A 60-session cooldown prevents a split
 # from contaminating rolling indicators after the event.
 # Invalid/non-trading rows are excluded individually. Only a confirmed
 # suspicious price jump extends a review window, so zero-volume history does
 # not erase the following two months of otherwise valid observations.
 cooldown=jump.groupby(f.symbol).transform(lambda s:s.astype(int).rolling(61,min_periods=1).max().astype(bool))
 f['quality_ok_strict']=base&~cooldown
 f['normalization_reason']=np.select([~base,jump,cooldown],['invalid_ohlcv_or_zero_volume','large_move_or_gap_unverified','cooldown_after_flag'],default='accepted')
 keep=['symbol','date','open','high','low','close','volume','quality_ok','quality_ok_strict','normalization_reason','calendar_gap_days','close_return','overnight_gap'];f[keep].to_csv(OUT/'prices_daily_clean.csv',index=False,date_format='%Y-%m-%d')
 summary={'input_rows':len(f),'output_rows':len(f),'symbols':int(f.symbol.nunique()),'strict_accepted_rows':int(f.quality_ok_strict.sum()),'excluded_rows':int((~f.quality_ok_strict).sum()),'invalid_or_zero_volume_rows':int((~base).sum()),'jump_or_gap_rows':int(jump.sum()),'cooldown_excluded_rows':int((cooldown&base).sum()),'policy':'No price adjustment inferred; unverified corporate-action jumps and 60-session windows excluded from research eligibility; raw source unchanged'}
 (OUT/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))
if __name__=='__main__':main()
