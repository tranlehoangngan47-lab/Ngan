from pathlib import Path
import pandas as pd,numpy as np
from train_market import features,FEATURES
from streamlit.testing.v1 import AppTest
g=pd.DataFrame({'date':pd.date_range('2020-01-01',periods=100).strftime('%Y-%m-%d'),'close':np.arange(100)+100.,'high':np.arange(100)+101.,'low':np.arange(100)+99.,'volume':1000.,'quality_ok':True})
pd.testing.assert_series_equal(features(g.iloc[:80])[FEATURES].iloc[-1],features(g)[FEATURES].iloc[79])
g.loc[50,'quality_ok']=False
assert not features(g).iloc[80].eligible
prices=pd.read_csv('data/dnse_market/prices_daily_all.csv');assert not prices.duplicated(['symbol','date']).any();assert prices.date.max()=='2026-06-30'
pred=pd.read_csv('outputs/test_predictions.csv');assert pred.date.min()>='2025-01-01';assert pred.next_date.max()<='2026-06-30';assert (pred.next_date>pred.date).all();assert pred.probability_up.between(0,1).all()
a=AppTest.from_file('dashboard_complete.py',default_timeout=120).run();assert not a.exception,[str(e.value) for e in a.exception]
a.selectbox[0].set_value('ACB').run();assert not a.exception
a.multiselect[0].set_value(['HOSE']).run();assert not a.exception
a.text_input[0].set_value('NO_MATCH_999').run();assert not a.exception
a.radio[0].set_value('Cập nhật sau nghiên cứu').run();assert not a.exception,[str(e.value) for e in a.exception]
print('PASS: causality, invalid-window exclusion, unique dates, time split, probabilities, dashboard filters, empty search, live mode')
