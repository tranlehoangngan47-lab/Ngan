import json,sys
from pathlib import Path
import numpy as np,pandas as pd
sys.path.insert(0,str(Path('.model_deps').resolve()))
from train_market import features,FEATURES
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score,balanced_accuracy_score,roc_auc_score
OUT=Path('outputs/adjusted30_research');OUT.mkdir(exist_ok=True)

def main():
    raw=pd.read_csv('data/yahoo_adjusted_30/prices_adjusted_30.csv');parts=[]
    for _,g in raw.groupby('symbol',sort=False):
        g=g[['symbol','date','open','high','low','close','volume']].copy();g['quality_ok']=(g[['open','high','low','close']]>0).all(axis=1)&g.volume.gt(0);parts.append(features(g))
    f=pd.concat(parts,ignore_index=True).sort_values(['symbol','date']);dates=sorted(f.date.unique());lookup=f[['symbol','date','close','quality_ok']].rename(columns={'date':'target_date','close':'target_close','quality_ok':'target_quality'});rows=[]
    for label,h in {'1w':5,'1m':21}.items():
        g=f.copy();g['target_date']=g.date.map(dict(zip(dates[:-h],dates[h:])));g=g.merge(lookup,on=['symbol','target_date'],how='left',validate='many_to_one');g=g[g.eligible&g.target_quality.eq(True)&g.target_close.gt(0)&g.target_close.ne(g.close)&g[FEATURES].notna().all(axis=1)].copy();g['y']=g.target_close.gt(g.close).astype(int);tr=g[g.target_date<'2025-01-01'];te=g[(g.date>='2025-01-01')&(g.target_date<='2026-06-30')]
        m=HistGradientBoostingClassifier(max_iter=150,max_leaf_nodes=15,min_samples_leaf=40,l2_regularization=20,learning_rate=.05,early_stopping=False,random_state=42);m.fit(tr[FEATURES],tr.y);p=m.predict_proba(te[FEATURES])[:,1];rows.append({'horizon':label,'train_rows':len(tr),'test_rows':len(te),'accuracy':accuracy_score(te.y,p>=.5),'balanced_accuracy':balanced_accuracy_score(te.y,p>=.5),'auc':roc_auc_score(te.y,p),'train_up_rate':float(tr.y.mean()),'test_up_rate':float(te.y.mean()),'majority_baseline_accuracy':float(max(te.y.mean(),1-te.y.mean()))})
    pd.DataFrame(rows).to_csv(OUT/'metrics.csv',index=False);(OUT/'summary.json').write_text(json.dumps({'source':'Yahoo Finance Adj Close 30 symbols','rows':len(f),'metrics':rows,'deployment_changed':False},indent=2));print(json.dumps(rows))
if __name__=='__main__':main()
