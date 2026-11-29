import json,joblib
from pathlib import Path
import pandas as pd,numpy as np
from streamlit.testing.v1 import AppTest
from long_horizon import HORIZONS,BASE
dates=sorted(pd.read_csv('data/dnse_market/prices_daily_all.csv',usecols=['date']).date.unique());positions={d:i for i,d in enumerate(dates)}
for key,h in HORIZONS.items():
 root=BASE/key;s=json.loads((root/'training_summary.json').read_text());p=pd.read_csv(root/'test_predictions.csv');m=pd.read_csv(root/'metrics.csv');r=m[m.model.eq(s['selected_model'])&m.split.eq('test')].iloc[0]
 assert s['train_last_target']<s['validation_first_feature'];assert s['validation_last_target']<s['test_first_feature'];assert s['goal_achieved']==bool(r.accuracy>=.85)
 sample=p.sample(min(100,len(p)),random_state=42);assert all(positions[b]-positions[a]==h for a,b in zip(sample.date,sample.target_date));assert p.probability_up.between(0,1).all()
 live=pd.read_csv(f'data/dnse_live/predictions_{key}.csv');assert live.horizon_sessions.eq(h).all();threshold=s['threshold'];assert live.direction.eq(np.where(live.probability_up>=threshold,'Tang','Giam')).all()
a=AppTest.from_file('dashboard_complete.py',default_timeout=120).run();assert not a.exception,[str(e.value) for e in a.exception]
for option in ['1 tuần · 5 phiên','1 tháng · 21 phiên','6 tháng · 126 phiên','1 năm · 252 phiên']:
 next(x for x in a.selectbox if x.label=='Kỳ hạn dự báo').set_value(option).run();assert not a.exception,[str(e.value) for e in a.exception]
a.radio[0].set_value('Cập nhật sau nghiên cứu').run();assert not a.exception
print('PASS: all four horizon labels, mature split boundaries, honest 85% flags, thresholds, dashboard and live mode')
