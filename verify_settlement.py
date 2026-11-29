import json,joblib
from pathlib import Path
import pandas as pd
from streamlit.testing.v1 import AppTest

root=Path('outputs/expanded/t2')
p=pd.read_csv(root/'test_predictions.csv')
dates=sorted(pd.read_csv('data/dnse_alltime/prices_daily_all.csv',usecols=['date']).date.unique())
entry=dict(zip(dates[:-1],dates[1:]));exit=dict(zip(dates[:-3],dates[3:]))
assert p.entry_date.eq(p.date.map(entry)).all()
assert p.target_date.eq(p.date.map(exit)).all()
assert p.y.eq(p.target_close.gt(p.entry_open).astype(int)).all()
assert not p.duplicated(['symbol','date']).any()
b=joblib.load(root/'model.joblib');assert b['training_label_cutoff']<'2025-01-01'
latest=pd.read_csv(root/'deployment_predictions.csv');assert latest.horizon_sessions.eq(3).all();assert latest.probability_up.between(0,1).all()
a=AppTest.from_file('dashboard_complete.py',default_timeout=180).run()
assert not a.exception,str(a.exception)
a.selectbox(key='forecast_horizon').set_value('T+2 · Hàng về có thể bán').run()
assert not a.exception,str(a.exception)
assert a.selectbox(key='forecast_horizon').value=='T+2 · Hàng về có thể bán'
print('PASS T+2 entry/exit market dates, labels, temporal split and dashboard')
