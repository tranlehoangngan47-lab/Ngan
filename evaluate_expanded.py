"""Temporal evaluation of expanded research models; deployment copies are excluded."""
from pathlib import Path
import joblib,pandas as pd,numpy as np
from sklearn.metrics import accuracy_score,balanced_accuracy_score,roc_auc_score
from long_horizon import HORIZONS
ROOT=Path('outputs/expanded')
def main():
 f=pd.read_pickle(ROOT/'features.pkl');dates=sorted(f.date.unique());lookup=f[['symbol','date','close','quality_ok']].rename(columns={'date':'target_date','close':'target_close','quality_ok':'target_quality_ok'});rows=[]
 for key,h in HORIZONS.items():
  mapping=dict(zip(dates[:-h],dates[h:]));g=f[f.date>'2026-06-30'].copy();g['target_date']=g.date.map(mapping);g=g.merge(lookup,on=['symbol','target_date'],how='left',validate='many_to_one');g['y']=np.where(g.target_close>g.close,1,np.where(g.target_close<g.close,0,np.nan));g=g[g.eligible&g.target_quality_ok.eq(True)&g.y.notna()]
  if not len(g):continue
  for variant,path in [('expanded',ROOT/key/'model.joblib'),('previous',Path('outputs/long_horizon')/key/'model.joblib')]:
   b=joblib.load(path);s=g[g[b['features']].notna().all(axis=1)];p=b['model'].predict_proba(s[b['features']])[:,1];t=b.get('threshold',.5);r={'horizon':key,'variant':variant,'rows':len(s),'first_feature':s.date.min(),'last_feature':s.date.max(),'last_target':s.target_date.max(),'accuracy':accuracy_score(s.y,p>=t),'balanced_accuracy':balanced_accuracy_score(s.y,p>=t),'roc_auc':roc_auc_score(s.y,p),'accuracy_85_met':accuracy_score(s.y,p>=t)>=.85};rows.append(r)
   if variant=='expanded':pd.DataFrame([r]).to_csv(ROOT/key/'prospective_metrics.csv',index=False)
 pd.DataFrame(rows).to_csv(ROOT/'comparison_same_samples.csv',index=False);print(pd.DataFrame(rows).to_string(index=False),flush=True)
if __name__=='__main__':main()
