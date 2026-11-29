"""Causal technical, liquidity and contemporaneous market-context features."""
import json
from pathlib import Path
import numpy as np,pandas as pd
from train_market import features as basic_features,FEATURES as BASIC
ROOT=Path('data/dnse_alltime')
EXTRA=['ret60','ret126','ret252','drawdown252','atr14_ratio','bb_width20','volume_change5','turnover_ratio20','illiquidity20','vol60','ret_skew60','market_ret1','market_ret20','market_ret60','market_ret126','market_ret252','market_vol20','breadth_up','cross_section_ret','relative_strength20']
FEATURES=BASIC+EXTRA
def features(g):
 g=basic_features(g);c=g.close
 for n in [60,126,252]:g[f'ret{n}']=c.pct_change(n,fill_method=None)
 g['drawdown252']=c/c.rolling(252,min_periods=126).max()-1
 prev=c.shift();tr=pd.concat([g.high-g.low,(g.high-prev).abs(),(g.low-prev).abs()],axis=1).max(axis=1);g['atr14_ratio']=tr.ewm(alpha=1/14,adjust=False,min_periods=14).mean()/c
 g['bb_width20']=4*c.rolling(20).std()/c.rolling(20).mean();g['volume_change5']=g.volume/g.volume.shift(5).replace(0,np.nan)-1
 value=c*g.volume;g['turnover_ratio20']=value/value.rolling(20).mean();g['illiquidity20']=(g.ret1.abs()/value.replace(0,np.nan)).rolling(20).mean();g['vol60']=g.ret1.rolling(60).std();g['ret_skew60']=g.ret1.rolling(60).skew()
 return g
def market_context():
 p=ROOT/'raw/VNINDEX.json';b=json.loads(p.read_text())['body'];g=pd.DataFrame({'timestamp':b['t'],'close':b['c']});g['date']=pd.to_datetime(g.timestamp,unit='s',utc=True).dt.tz_convert('Asia/Ho_Chi_Minh').dt.strftime('%Y-%m-%d');g=g.sort_values('timestamp');g=g[~g.duplicated('date',keep=False)].copy()
 for n in [1,20,60,126,252]:g[f'market_ret{n}']=g.close.pct_change(n,fill_method=None)
 g['market_vol20']=g.market_ret1.rolling(20).std();return g[['date']+[c for c in g if c.startswith('market_')]]
def build(path=ROOT/'prices_daily_all.csv'):
 raw=pd.read_csv(path);frames=[]
 for _,g in raw.groupby('symbol',sort=False):frames.append(features(g))
 f=pd.concat(frames,ignore_index=True);good=f[f.quality_ok&f.ret1.notna()].copy();good['up']=(good.ret1>0).astype(float);context=good.groupby('date').agg(breadth_up=('up','mean'),cross_section_ret=('ret1','median')).reset_index();f=f.merge(context,on='date',how='left',validate='many_to_one').merge(market_context(),on='date',how='left',validate='many_to_one');f['relative_strength20']=f.ret20-f.market_ret20
 # Require a full long-momentum history and no future-imputed values.
 # Long momentum uses closing-price endpoints; high/low flags from 200 bars
 # ago are not inputs to that return. Validate those endpoints explicitly.
 long_endpoints=pd.Series(True,index=f.index)
 for n in [60,126,252]:long_endpoints &= f.groupby('symbol',sort=False).close.shift(n).gt(0)
 f['eligible']=f.eligible&long_endpoints&f[FEATURES].notna().all(axis=1)
 f=f.replace([np.inf,-np.inf],np.nan)
 for c in FEATURES:f[c]=f[c].astype('float32')
 return f
