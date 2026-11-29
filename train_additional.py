"""Evaluate genuinely available index history, keeping missing prehistory missing."""
import os
os.environ.setdefault('OMP_NUM_THREADS','4')
import json,joblib
from pathlib import Path
import numpy as np,pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score,balanced_accuracy_score,roc_auc_score
from additional_features import enrich,BASE_FEATURES,INDEX_FEATURES
from long_horizon import HORIZONS

def main():
 out=Path('outputs/additional_data');out.mkdir(exist_ok=True)
 original=pd.read_pickle('outputs/expanded/features.pkl');dates=sorted(original.date.unique())
 lookup=original[['symbol','date','close','quality_ok']].rename(columns={'date':'target_date','close':'target_close','quality_ok':'target_quality'})
 f=original.loc[original.eligible&original[BASE_FEATURES].notna().all(axis=1),['symbol','date','close','volume']+BASE_FEATURES].copy();del original
 f,coverage=enrich(f);features=BASE_FEATURES+INDEX_FEATURES;rows=[]
 for key,h in HORIZONS.items():
  folder=out/key;folder.mkdir(exist_ok=True);mapping=dict(zip(dates[:-h],dates[h:]));g=f.copy();g['target_date']=g.date.map(mapping)
  g=g.merge(lookup,on=['symbol','target_date'],how='left',validate='many_to_one');g=g[g.target_quality.eq(True)&g.target_close.notna()&g.close.ne(g.target_close)].copy();g['y']=g.target_close.gt(g.close).astype(int)
  tr=g[g.target_date<'2025-01-01'];te=g[(g.date>='2025-01-01')&(g.target_date<='2026-06-30')]
  assert tr.target_date.max()<te.date.min()
  model=HistGradientBoostingClassifier(max_iter=100,max_depth=3,max_leaf_nodes=15,min_samples_leaf=200,l2_regularization=30,learning_rate=.05,early_stopping=False,random_state=42)
  model.fit(tr[features],tr.y);p=model.predict_proba(te[features])[:,1]
  baseline=pd.read_csv(Path('outputs/expanded')/key/'test_predictions.csv');summary=json.loads((Path('outputs/expanded')/key/'training_summary.json').read_text())
  pred=te[['symbol','date','target_date','y']].copy();pred['probability_up']=p
  paired=pred.merge(baseline[['symbol','date','probability_up','target_long']],on=['symbol','date'],suffixes=('_new','_old'),validate='one_to_one')
  assert len(paired)==len(te);assert paired.y.eq(paired.target_long).all()
  report={'horizon':key,'features':len(features),'training_rows':len(tr),'test_rows':len(te),'accuracy':accuracy_score(te.y,p>=.5),'balanced_accuracy':balanced_accuracy_score(te.y,p>=.5),'auc':roc_auc_score(te.y,p),'previous_accuracy_same_rows':accuracy_score(paired.y,paired.probability_up_old.ge(summary['threshold'])),'goal_85_met':bool(accuracy_score(te.y,p>=.5)>=.85),'evaluation':'Exploratory previously examined 2025-June2026 historical period; no independent future claim','missing_indices':'Native missing-value handling; no invented history','deployment_changed':False}
  rows.append(report);pd.DataFrame(rows).to_csv(out/'comparison.csv',index=False)
  pred.to_csv(folder/'test_predictions.csv',index=False);joblib.dump({'model':model,'features':features,'threshold':.5,'training_label_cutoff':tr.target_date.max()},folder/'candidate.joblib')
  (folder/'result.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
 print('Finished all four additional-data models',flush=True)

if __name__=='__main__':main()
