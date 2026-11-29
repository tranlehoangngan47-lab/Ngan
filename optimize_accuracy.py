"""Bounded temporal experiments. Never overwrite deployed models or tune on test."""
import os
os.environ.setdefault('OMP_NUM_THREADS','4')
import argparse,json,time
from pathlib import Path
import numpy as np,pandas as pd,joblib
import long_horizon as lh
from expanded_features import FEATURES
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score,balanced_accuracy_score,roc_auc_score

OUT=Path('outputs/accuracy_experiments');OUT.mkdir(exist_ok=True)

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--horizon',default='1w',choices=lh.HORIZONS);args=parser.parse_args();h=lh.HORIZONS[args.horizon]
 out=OUT/args.horizon;out.mkdir(exist_ok=True)
 f=pd.read_pickle('outputs/expanded/features.pkl');dates=sorted(f.date.unique());mapping=dict(zip(dates[:-h],dates[h:]));lookup=f[['symbol','date','close','quality_ok']].rename(columns={'date':'target_date','close':'target_close','quality_ok':'target_quality'})
 f['target_date']=f.date.map(mapping);g=f.merge(lookup,on=['symbol','target_date'],how='left',validate='many_to_one');del f
 g=g[g.eligible&g.target_quality.eq(True)&g[FEATURES].notna().all(axis=1)&g.close.ne(g.target_close)&g.target_close.notna()].copy();g['y']=g.target_close.gt(g.close).astype(int)
 configs=[(window,depth) for window in (3,6,20) for depth in (3,6)]
 rows=[];predictions={}
 # Fixed two temporal folds before 2025. All training labels mature before fold starts.
 years=(2022,2023) if h==252 else (2023,2024)
 for window,depth in configs:
  name=f'hgb_window{window}_depth{depth}';fold_scores=[]
  for year in years:
   start=f'{year}-01-01';end=f'{year+1}-01-01';earliest=f'{year-window}-01-01'
   tr=g[(g.target_date<start)&(g.date>=earliest)]
   va=g[(g.date>=start)&(g.date<end)&(g.target_date<'2025-01-01')] if h==252 else g[(g.date>=start)&(g.target_date<end)]
   if va.empty:raise ValueError(f'No matured validation observations for {year}, horizon {h}')
   assert tr.target_date.max()<va.date.min()
   sample=tr.sample(min(180000,len(tr)),random_state=42)
   model=HistGradientBoostingClassifier(max_iter=120,max_depth=depth,max_leaf_nodes=15 if depth==3 else 31,min_samples_leaf=200,l2_regularization=30,learning_rate=.05,early_stopping=False,random_state=42)
   model.fit(sample[FEATURES],sample.y);p=model.predict_proba(va[FEATURES])[:,1]
   # Threshold .5 fixed; validation not reused to report independent test accuracy.
   row={'config':name,'fold':year,'train_rows':len(sample),'validation_rows':len(va),'accuracy':accuracy_score(va.y,p>=.5),'balanced_accuracy':balanced_accuracy_score(va.y,p>=.5),'auc':roc_auc_score(va.y,p)};rows.append(row);fold_scores.append(row['accuracy'])
   predictions[(name,year)]=pd.DataFrame({'date':va.date,'y':va.y,'p':p})
   pd.DataFrame(rows).to_csv(out/'validation.csv',index=False);print(args.horizon,name,year,round(row['accuracy'],4),flush=True)
 results=pd.DataFrame(rows);scores=results.groupby('config').accuracy.mean();chosen=scores.idxmax();window,depth=next((w,d) for w,d in configs if f'hgb_window{w}_depth{d}'==chosen)
 # Optional abstention gate learned only on validation and evaluated separately.
 vp=pd.concat([predictions[(chosen,y)] for y in years])
 gates=[]
 for c in (.5,.55,.6,.65,.7,.75,.8,.85,.9):
  s=vp[np.maximum(vp.p,1-vp.p)>=c]
  daily=s.assign(correct=s.y.eq(s.p.ge(.5))).groupby('date').correct.mean()
  gates.append({'confidence':c,'rows':len(s),'coverage':len(s)/len(vp),'dates':s.date.nunique(),'accuracy':float((s.y==s.p.ge(.5)).mean()) if len(s) else None,'mean_daily_accuracy':float(daily.mean()) if len(s) else None})
 pd.DataFrame(gates).to_csv(out/'validation_coverage.csv',index=False)
 candidates=[r for r in gates if r['rows']>=2000 and r['dates']>=100 and r['coverage']>=.05 and r['accuracy']>=.85 and r['mean_daily_accuracy']>=.85]
 gate=min(candidates,key=lambda r:r['confidence'])['confidence'] if candidates else None
 tr=g[(g.target_date<'2025-01-01')&(g.date>=f'{2025-window}-01-01')];te=g[(g.date>='2025-01-01')&(g.target_date<='2026-06-30')]
 model=HistGradientBoostingClassifier(max_iter=120,max_depth=depth,max_leaf_nodes=15 if depth==3 else 31,min_samples_leaf=200,l2_regularization=30,learning_rate=.05,early_stopping=False,random_state=42)
 model.fit(tr[FEATURES],tr.y);p=model.predict_proba(te[FEATURES])[:,1]
 report={'horizon':args.horizon,'selected_config':chosen,'selection':f'mean accuracy over {years} temporal folds; .5 decision threshold','test_status':'previously examined historical data, exploratory only','test_rows':len(te),'accuracy':accuracy_score(te.y,p>=.5),'balanced_accuracy':balanced_accuracy_score(te.y,p>=.5),'auc':roc_auc_score(te.y,p),'majority_baseline':max(te.y.mean(),1-te.y.mean()),'validation_supported_85_gate':gate,'full_coverage_85_met':bool(accuracy_score(te.y,p>=.5)>=.85),'deployment_changed':False}
 if gate is not None:
  mask=np.maximum(p,1-p)>=gate;report['selective_test']={'rows':int(mask.sum()),'coverage':float(mask.mean()),'accuracy':accuracy_score(te.y[mask],p[mask]>=.5) if mask.any() else None}
 pred=te[['symbol','date','target_date','y']].copy();pred['probability_up']=p;pred.to_csv(out/'test_predictions.csv',index=False)
 joblib.dump({'model':model,'features':FEATURES,'threshold':.5,'training_label_cutoff':tr.target_date.max()},out/'candidate.joblib')
 (out/'result.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report),flush=True)

if __name__=='__main__':main()
