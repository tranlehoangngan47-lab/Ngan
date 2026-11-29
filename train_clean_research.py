import json
from pathlib import Path
import numpy as np,pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score,balanced_accuracy_score,roc_auc_score
from expanded_features import FEATURES
OUT=Path('outputs/clean_research');OUT.mkdir(exist_ok=True)
def main():
 f=pd.read_pickle('data/dnse_alltime/normalized/features_clean.pkl').sort_values(['date','symbol']);dates=sorted(f.date.unique());lookup=f[['symbol','date','close','quality_ok']].rename(columns={'date':'target_date','close':'target_close','quality_ok':'target_quality'})
 rows=[]
 for label,h in {'1w':5,'1m':21,'6m':126,'12m':252}.items():
  g=f.copy();g['target_date']=g.date.map(dict(zip(dates[:-h],dates[h:])));g=g.merge(lookup,on=['symbol','target_date'],how='left',validate='many_to_one');g=g[g.eligible&g.target_quality.eq(True)&g.target_close.gt(0)&g.target_close.ne(g.close)&g[FEATURES].notna().all(axis=1)].copy();g['y']=g.target_close.gt(g.close).astype(int);train=g[g.target_date<'2025-01-01'];test=g[(g.date>='2025-01-01')&(g.target_date<='2026-06-30')]
  if len(test)<100:continue
  train=train.sample(min(200000,len(train)),random_state=42).sort_values(['date','symbol']);m=HistGradientBoostingClassifier(max_iter=150,max_leaf_nodes=15,min_samples_leaf=150,l2_regularization=20,learning_rate=.05,early_stopping=False,random_state=42);m.fit(train[FEATURES],train.y);p=m.predict_proba(test[FEATURES])[:,1];rows.append({'horizon':label,'train_rows':len(train),'test_rows':len(test),'accuracy':accuracy_score(test.y,p>=.5),'balanced_accuracy':balanced_accuracy_score(test.y,p>=.5),'auc':roc_auc_score(test.y,p) if test.y.nunique()==2 else None,'train_up_rate':train.y.mean(),'test_up_rate':test.y.mean()});print(rows[-1],flush=True)
 pd.DataFrame(rows).to_csv(OUT/'metrics.csv',index=False);(OUT/'summary.json').write_text(json.dumps({'policy':'Strict normalized data; production unchanged','metrics':rows},indent=2))
if __name__=='__main__':main()
