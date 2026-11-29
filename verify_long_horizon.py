import json
from pathlib import Path
import pandas as pd
from streamlit.testing.v1 import AppTest
for label,h in [('6m',126),('12m',252)]:
 root=Path('outputs/long_horizon')/label;s=json.loads((root/'training_summary.json').read_text());assert s['horizon_sessions']==h;assert s['train_last_target']<s['validation_first_feature'];assert s['validation_last_target']<s['test_first_feature']
 p=pd.read_csv(root/'test_predictions.csv');assert p.target_date.max()<='2026-06-30';assert (p.target_date>p.date).all();assert not p.duplicated(['symbol','date']).any();assert p.probability_up.between(0,1).all()
 live=pd.read_csv(f'data/dnse_live/predictions_{label}.csv');assert live.horizon_sessions.eq(h).all();assert live.probability_up.between(0,1).all()
a=AppTest.from_file('dashboard_complete.py',default_timeout=120).run();assert not a.exception,[str(e.value) for e in a.exception]
next(x for x in a.selectbox if x.label=='Kỳ hạn dự báo').set_value('1 năm · 252 phiên').run();assert not a.exception
a.radio[0].set_value('Cập nhật sau nghiên cứu').run();assert not a.exception
assert any('252' in str(e.value) for e in a.info)
print('PASS: both horizons, mature-label boundaries, future target dates, probability bounds, horizon selector and live mode')
