import json,joblib
from pathlib import Path
import pandas as pd,numpy as np
from expanded_features import FEATURES
from long_horizon import HORIZONS
from streamlit.testing.v1 import AppTest
root=Path('outputs/expanded');manifest=json.loads((root/'deployment_manifest.json').read_text());assert len(manifest)==4
source=pd.read_csv('data/dnse_alltime/prices_daily_all.csv',usecols=['symbol','date']);assert not source.duplicated(['symbol','date']).any();assert source.date.min()<'2020-01-01'
features=pd.read_pickle(root/'features.pkl');clean=features.groupby('symbol',sort=False).quality_ok.transform(lambda s:s.rolling(60).min().eq(1));assert not (features.eligible&~clean).any()
for n in [60,126,252]:assert not (features.eligible&~features.groupby('symbol',sort=False).close.shift(n).gt(0)).any()
del features,clean
for key,h in HORIZONS.items():
 out=root/key;s=json.loads((out/'training_summary.json').read_text());assert s['feature_count']==31;assert s['final_refit_last_target']<'2025-01-01';assert s['validation_last_target']<s['test_first_feature']
 m=joblib.load(out/'deployment_model.joblib');assert m['features']==FEATURES;assert m['deployment_fit_rows']>=s['final_refit_rows']
 p=pd.read_csv(out/'deployment_predictions.csv');assert p.horizon_sessions.eq(h).all();assert p.probability_up.between(0,1).all();assert not p.duplicated('symbol').any()
Path('outputs/expanded/COMPLETE.json').write_text(json.dumps({'status':'verified_artifacts','feature_count':31,'horizons':HORIZONS}),encoding='utf-8')
a=AppTest.from_file('dashboard_complete.py',default_timeout=180).run();assert not a.exception,[str(x.value) for x in a.exception]
for label in ['1 tuần · 5 phiên','1 tháng · 21 phiên','6 tháng · 126 phiên','1 năm · 252 phiên']:
 next(x for x in a.selectbox if x.label=='Kỳ hạn dự báo').set_value(label).run();assert not a.exception,[str(x.value) for x in a.exception]
assert not a.radio
print('PASS: all-time data, 31 features, purged research labels, full matured deployment labels, four horizons and expanded dashboard')
