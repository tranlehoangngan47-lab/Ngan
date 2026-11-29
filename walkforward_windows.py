"""Rolling-window model selection, research only; deployment artifacts untouched."""
import os,sys,json,time
os.environ.setdefault('OMP_NUM_THREADS','8');os.environ.setdefault('OPENBLAS_NUM_THREADS','8')
sys.path.insert(0,str(__import__('pathlib').Path('.model_deps').resolve()))
import numpy as np,pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score,balanced_accuracy_score,roc_auc_score
from xgboost import XGBClassifier
from expanded_features import FEATURES
from pathlib import Path
OUT=Path('outputs/walkforward_windows');OUT.mkdir(parents=True,exist_ok=True)
H={'6m':126,'12m':252}
WINDOWS={'all':None,'5y':5,'3y':3}
def fit_model(kind):
 if kind=='hgb':return HistGradientBoostingClassifier(max_iter=120,max_leaf_nodes=15,min_samples_leaf=150,l2_regularization=20,learning_rate=.05,early_stopping=False,random_state=42)
 return XGBClassifier(n_estimators=180,max_depth=3,learning_rate=.04,reg_lambda=30,min_child_weight=100,subsample=.85,colsample_bytree=.85,n_jobs=8,random_state=42,eval_metric='logloss')
def score(y,p):return {'accuracy':float(accuracy_score(y,p>=.5)),'balanced_accuracy':float(balanced_accuracy_score(y,p>=.5)),'auc':float(roc_auc_score(y,p)) if len(np.unique(y))==2 else None}
def main():
 f=pd.read_pickle('outputs/expanded/features.pkl').sort_values(['date','symbol']); dates=sorted(f.date.unique());
 target_maps={h:dict(zip(dates[:-n],dates[n:])) for h,n in H.items()};
 latest=f.date.max();records=[]
 for horizon,n in H.items():
  g=f.copy();g['target_date']=g.date.map(target_maps[horizon]); lookup=f[['symbol','date','close','quality_ok']].rename(columns={'date':'target_date','close':'target_close','quality_ok':'target_quality'});g=g.merge(lookup,on=['symbol','target_date'],how='left',validate='many_to_one');g=g[g.eligible&g.target_quality.eq(True)&g.target_close.gt(0)&g.target_close.ne(g.close)&g[FEATURES].notna().all(axis=1)].copy();g['y']=g.target_close.gt(g.close).astype(int)
  final=g[(g.date>='2025-01-01')&(g.target_date<='2026-06-30')]
  for window,years in WINDOWS.items():
   for model_name in ('hgb','xgb'):
    fold_scores=[]
    # Each fold's validation outcomes must mature before the next fold's feature date.
    for year in (2022,2023,2024):
     boundary=f'{year}-01-01';next_boundary=f'{year+1}-01-01';train=g[g.target_date<boundary]
     if years:train=train[train.date>=f'{year-years}-01-01']
     valid=g[(g.date>=boundary)&(g.date<next_boundary)&(g.target_date<next_boundary)]
     if len(train)<500 or len(valid)<100 or train.y.nunique()<2 or valid.y.nunique()<2:continue
     train=train.sample(min(50000,len(train)),random_state=42).sort_values(['date','symbol']);m=fit_model(model_name);m.fit(train[FEATURES],train.y);p=m.predict_proba(valid[FEATURES])[:,1];fold_scores.append({'year':year,**score(valid.y,p),'train_rows':len(train),'valid_rows':len(valid)})
    if not fold_scores:continue
    mean_bal=np.mean([x['balanced_accuracy'] for x in fold_scores]);
    train=g[g.target_date<'2025-01-01'];
    if years:train=train[train.date>=(pd.Timestamp('2025-01-01')-pd.DateOffset(years=years)).strftime('%Y-%m-%d')]
    train=train.sample(min(50000,len(train)),random_state=42).sort_values(['date','symbol']);m=fit_model(model_name);m.fit(train[FEATURES],train.y);p=m.predict_proba(final[FEATURES])[:,1];r=score(final.y,p);records.append({'horizon':horizon,'window':window,'model':model_name,'mean_validation_balanced_accuracy':mean_bal,'train_rows':len(train),'test_rows':len(final),**r,'folds':json.dumps(fold_scores)});pd.DataFrame(records).to_csv(OUT/'metrics.csv',index=False);print(horizon,window,model_name,r,flush=True)
 pd.DataFrame(records).to_csv(OUT/'metrics.csv',index=False);(OUT/'summary.json').write_text(json.dumps({'horizons':H,'windows':WINDOWS,'test_period':'2025-01-01 to 2026-06-30','selection':'mean validation balanced accuracy across 2022-2024; final test never used for selection','deployment_changed':False,'records':records},indent=2));print('saved',OUT)
if __name__=='__main__':main()
