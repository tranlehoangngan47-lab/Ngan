"""One-pass evaluation on July-November data, never used for model/threshold choice."""
import json,joblib
from pathlib import Path
import pandas as pd,numpy as np
from long_horizon import features,FEATURES,HORIZONS,BASE
from sklearn.metrics import accuracy_score,balanced_accuracy_score,roc_auc_score
def main():
 raw=pd.read_csv('data/dnse_live/prices.csv');parts=[]
 for _,g in raw.groupby('symbol',sort=False):parts.append(features(g))
 f=pd.concat(parts,ignore_index=True).replace([np.inf,-np.inf],np.nan);dates=sorted(f.date.unique());lookup=f[['symbol','date','close','quality_ok']].rename(columns={'date':'target_date','close':'target_close','quality_ok':'target_quality_ok'})
 for label,h in HORIZONS.items():
  mapping=dict(zip(dates[:-h],dates[h:]));g=f[f.date>'2026-06-30'].copy();g['target_date']=g.date.map(mapping);g=g.merge(lookup,on=['symbol','target_date'],how='left',validate='many_to_one');g['target']=np.where(g.target_close>g.close,1,np.where(g.target_close<g.close,0,np.nan));g=g[g.eligible&g.target_quality_ok.eq(True)&g.target.notna()&g[FEATURES].notna().all(axis=1)];out=BASE/label
  if not len(g):
   (out/'prospective_status.json').write_text(json.dumps({'status':'not_mature','horizon_sessions':h,'latest_date':dates[-1]}));continue
  bundle=joblib.load(out/'model.joblib');p=bundle['model'].predict_proba(g[FEATURES])[:,1];t=bundle.get('threshold',.5);row={'split':'prospective_after_June_2026','rows':len(g),'first_feature':g.date.min(),'last_feature':g.date.max(),'last_target':g.target_date.max(),'threshold':t,'accuracy':accuracy_score(g.target,p>=t),'balanced_accuracy':balanced_accuracy_score(g.target,p>=t),'roc_auc':roc_auc_score(g.target,p),'target_85_met':accuracy_score(g.target,p>=t)>=.85}
  pd.DataFrame([row]).to_csv(out/'prospective_metrics.csv',index=False);print(label,row,flush=True)
if __name__=='__main__':main()
