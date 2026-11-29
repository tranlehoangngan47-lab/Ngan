"""Fit deployment copies with all available matured labels; keep evaluation models intact."""
import json,joblib
from pathlib import Path
import pandas as pd,numpy as np
from sklearn.base import clone
import long_horizon as lh
from expanded_features import FEATURES
ROOT=Path('outputs/expanded')
def main():
 f=pd.read_pickle(ROOT/'features.pkl');dates=sorted(f.date.unique());lookup=f[['symbol','date','close','quality_ok']].rename(columns={'date':'target_date','close':'target_close','quality_ok':'target_quality_ok'});lh.FEATURES=FEATURES
 manifest=[]
 for key,h in lh.HORIZONS.items():
  out=ROOT/key;bundle=joblib.load(out/'model.joblib');mapping=dict(zip(dates[:-h],dates[h:]));g=f.copy();g['target_date']=g.date.map(mapping);g=g.merge(lookup,on=['symbol','target_date'],how='left',validate='many_to_one');g['y']=np.where(g.target_close>g.close,1,np.where(g.target_close<g.close,0,np.nan));g=g[g.eligible&g.target_quality_ok.eq(True)&g.y.notna()&g[FEATURES].notna().all(axis=1)]
  m=clone(bundle['model']);m.fit(g[FEATURES],g.y);new={**bundle,'model':m,'deployment':True,'training_label_cutoff':g.target_date.max(),'deployment_fit_rows':len(g)};joblib.dump(new,out/'deployment_model.joblib');count=lh.score_latest(f,m,out/'deployment_predictions.csv',h,bundle.get('threshold',.5));manifest.append({'horizon':key,'rows':len(g),'latest_matured_label':g.target_date.max(),'prediction_date':f.date.max(),'predicted_symbols':count,'evaluation':'No accuracy measured on deployment training rows; future validation required'});print('Deployed',key,len(g),flush=True)
 (ROOT/'deployment_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
if __name__=='__main__':main()
