"""Purged long-horizon research: 126/252 market sessions, no daily-model reuse."""
import os
os.environ.setdefault('OMP_NUM_THREADS','4');os.environ.setdefault('OPENBLAS_NUM_THREADS','4')
import sys,json,joblib
from pathlib import Path
sys.path.insert(0,str(Path('.model_deps').resolve()))
import numpy as np,pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier,RandomForestClassifier
from sklearn.metrics import accuracy_score,balanced_accuracy_score,f1_score,roc_auc_score,log_loss,confusion_matrix
from xgboost import XGBClassifier
from train_market import features,FEATURES
HORIZONS={'1w':5,'1m':21,'6m':126,'12m':252}
BASE=Path('outputs/long_horizon');BASE.mkdir(parents=True,exist_ok=True)
def score_latest(frame,model,out,horizon,threshold=.5):
 latest=frame.sort_values('date').groupby('symbol').tail(1);latest=latest[latest.date.eq(frame.date.max())&latest.eligible&latest[FEATURES].notna().all(axis=1)].copy()
 latest['probability_up']=model.predict_proba(latest[FEATURES])[:,1];latest['direction']=np.where(latest.probability_up>=threshold,'Tang','Giam');latest['horizon_sessions']=horizon
 latest['estimated_target_date']=(pd.to_datetime(latest.date)+pd.offsets.BDay(horizon)).dt.strftime('%Y-%m-%d')
 latest[['symbol','date','close','volume','probability_up','direction','horizon_sessions','estimated_target_date']].to_csv(out,index=False)
 return len(latest)
def prepare():
 raw=pd.read_csv('data/dnse_market/prices_daily_all.csv');frames=[]
 for _,g in raw.groupby('symbol',sort=False):frames.append(features(g))
 f=pd.concat(frames,ignore_index=True).replace([np.inf,-np.inf],np.nan);f.to_pickle(BASE/'features.pkl');return f
def main():
 cache=BASE/'features.pkl';source=Path('data/dnse_alltime/prices_daily_all.csv') if BASE.name=='expanded' else Path('data/dnse_market/prices_daily_all.csv')
 f=pd.read_pickle(cache) if cache.exists() and (not source.exists() or cache.stat().st_mtime>=source.stat().st_mtime) else prepare();dates=sorted(f.date.unique());lookup=f[['symbol','date','close','quality_ok']].rename(columns={'date':'target_date','close':'target_close','quality_ok':'target_quality_ok'})
 for label,h in HORIZONS.items():
  out=BASE/label;out.mkdir(exist_ok=True);mapping=dict(zip(dates[:-h],dates[h:]));g=f.copy();g['target_date']=g.date.map(mapping);g=g.merge(lookup,on=['symbol','target_date'],how='left',validate='many_to_one');g['horizon_return']=g.target_close/g.close-1;g['target_long']=np.where(g.horizon_return>0,1,np.where(g.horizon_return<0,0,np.nan));g=g[g.eligible&g.target_quality_ok.eq(True)&g.target_long.notna()&g[FEATURES].notna().all(axis=1)].copy()
  # Models fit with labels known before 2023; all 2023 validation outcomes mature before 2025.
  tr=g[g.target_date<'2023-01-01'];va=g[(g.date>='2023-01-01')&(g.date<'2024-01-01')&(g.target_date<'2025-01-01')];te=g[(g.date>='2025-01-01')&(g.target_date<='2026-06-30')]
  if min(len(tr),len(va),len(te))<100:raise RuntimeError('Insufficient mature labels')
  assert tr.target_date.max()<va.date.min();assert va.target_date.max()<te.date.min()
  search_train=tr.sample(min(250000,len(tr)),random_state=42) if BASE.name=='expanded' else tr
  threshold_valid=va.sample(min(100000,len(va)),random_state=42) if BASE.name=='expanded' else va
  models={'logistic':make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=300)),'hist_gradient_boosting':HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=15,l2_regularization=10,random_state=42),'random_forest':RandomForestClassifier(n_estimators=100,max_depth=10,min_samples_leaf=100,max_samples=.5,n_jobs=4,random_state=42),'xgboost':XGBClassifier(n_estimators=150,max_depth=4,learning_rate=.05,reg_lambda=10,subsample=.8,colsample_bytree=.8,n_jobs=4,random_state=42)}
  models['hgb_regularized']=HistGradientBoostingClassifier(max_iter=180,max_leaf_nodes=15,max_depth=5,min_samples_leaf=200,l2_regularization=30,learning_rate=.05,random_state=42)
  models['xgb_regularized']=XGBClassifier(n_estimators=250,max_depth=3,learning_rate=.03,reg_lambda=30,min_child_weight=100,subsample=.8,colsample_bytree=.8,n_jobs=4,random_state=42)
  if (out/'metrics.csv').exists() and not (out/'previous_metrics.csv').exists():
   import shutil
   shutil.copy2(out/'metrics.csv',out/'previous_metrics.csv')
  metrics=[];best=-1;chosen=None;thresholds={}
  for name,m in models.items():
   m.fit(search_train[FEATURES],search_train.target_long)
   vp=m.predict_proba(threshold_valid[FEATURES])[:,1];thresholds[name]=max(np.linspace(.3,.7,21),key=lambda t:balanced_accuracy_score(threshold_valid.target_long,vp>=t));threshold=thresholds[name]
   for split,s in [('validation',va),('test',te)]:
    p=m.predict_proba(s[FEATURES])[:,1];r={'model':name,'split':split,'rows':len(s),'threshold':threshold,'accuracy':accuracy_score(s.target_long,p>=threshold),'balanced_accuracy':balanced_accuracy_score(s.target_long,p>=threshold),'f1':f1_score(s.target_long,p>=threshold),'roc_auc':roc_auc_score(s.target_long,p),'log_loss':log_loss(s.target_long,p)};metrics.append(r)
    if split=='validation' and r['balanced_accuracy']>best:best=r['balanced_accuracy'];chosen=name
   print(label,name,'done',flush=True)
  majority=int(tr.target_long.mean()>=.5);metrics.append({'model':'majority_baseline','split':'test','rows':len(te),'accuracy':accuracy_score(te.target_long,np.full(len(te),majority)),'balanced_accuracy':balanced_accuracy_score(te.target_long,np.full(len(te),majority))});pd.DataFrame(metrics).to_csv(out/'metrics.csv',index=False)
  # After model/threshold selection, refit with all labels matured before test starts.
  # The 2025+ test labels still never enter fitting or threshold selection.
  m=models[chosen];threshold=thresholds[chosen];refit=g[g.target_date<'2025-01-01'];m.fit(refit[FEATURES],refit.target_long);reported_name=chosen+'_refit_2024'
  fp=m.predict_proba(te[FEATURES])[:,1];metrics.append({'model':reported_name,'split':'test','rows':len(te),'threshold':threshold,'accuracy':accuracy_score(te.target_long,fp>=threshold),'balanced_accuracy':balanced_accuracy_score(te.target_long,fp>=threshold),'f1':f1_score(te.target_long,fp>=threshold),'roc_auc':roc_auc_score(te.target_long,fp),'log_loss':log_loss(te.target_long,fp)})
  pd.DataFrame(metrics).to_csv(out/'metrics.csv',index=False)
  bundle={'model':m,'features':FEATURES,'name':reported_name,'horizon_sessions':h,'threshold':threshold,'training_label_cutoff':'2024-12-31'};joblib.dump(bundle,out/'model.joblib')
  p=m.predict_proba(te[FEATURES])[:,1];pred=te[['symbol','date','target_date','horizon_return','target_long']].copy();pred['probability_up']=p;pred.to_csv(out/'test_predictions.csv',index=False)
  pd.DataFrame(confusion_matrix(te.target_long,p>=threshold),index=['Actual down','Actual up'],columns=['Predicted down','Predicted up']).to_csv(out/'confusion_matrix.csv')
  per=[]
  for symbol,s in pred.groupby('symbol'):per.append({'symbol':symbol,'rows':len(s),'accuracy':accuracy_score(s.target_long,s.probability_up>=threshold),'balanced_accuracy':balanced_accuracy_score(s.target_long,s.probability_up>=threshold) if s.target_long.nunique()==2 else None})
  pd.DataFrame(per).to_csv(out/'metrics_by_symbol.csv',index=False)
  count=score_latest(f[f.date<='2026-06-30'],m,out/'latest_predictions.csv',h,threshold)
  import shap
  sample=te.sample(min(300,len(te)),random_state=42)
  if chosen=='logistic':explainer=shap.LinearExplainer(m[-1],m[0].transform(tr[FEATURES].sample(min(2000,len(tr)),random_state=42)));x=m[0].transform(sample[FEATURES]);v=explainer(x).values
  else:explainer=shap.TreeExplainer(m);v=explainer(sample[FEATURES]).values
  if v.ndim==3:v=v[:,:,1]
  pd.DataFrame({'feature':FEATURES,'mean_absolute_shap':np.abs(v).mean(axis=0)}).sort_values('mean_absolute_shap',ascending=False).to_csv(out/'shap_global.csv',index=False)
  local=[]
  for (_,r),values in zip(sample.iterrows(),v):
   for feature,value,contrib in zip(FEATURES,r[FEATURES],values):local.append({'symbol':r.symbol,'date':r.date,'feature':feature,'value':value,'contribution':contrib})
  # Keep a single explained observation per symbol, not duplicate bars on chart.
  loc=pd.DataFrame(local);last=loc.groupby('symbol').date.transform('max');loc[loc.date.eq(last)].to_csv(out/'shap_local.csv',index=False)
  details={'selected_model':chosen,'horizon_sessions':h,'horizon_label':label,'train_rows':len(tr),'validation_rows':len(va),'test_rows':len(te),'predicted_symbols':count,'train_last_target':tr.target_date.max(),'validation_first_feature':va.date.min(),'validation_last_target':va.target_date.max(),'test_first_feature':te.date.min(),'test_last_feature':te.date.max(),'test_last_target':te.target_date.max(),'label':'Direction of closing-price change after H market sessions; flat excluded','limitations':['Overlapping long-horizon targets; rows are not independent','Price adjustment unverified; not a total-return forecast','Current-universe survivorship bias','Estimated future dates exclude weekends but not unknown holidays','No long-horizon profit claim; short-horizon simulations do not apply']}
  selected_test=next(r for r in metrics if r['model']==reported_name and r['split']=='test');details.update({'selected_model':reported_name,'selection_model':chosen,'search_training_rows':len(search_train),'threshold_validation_rows':len(threshold_valid),'feature_count':len(FEATURES),'final_refit_rows':len(refit),'final_refit_last_target':refit.target_date.max(),'threshold':float(threshold),'accuracy_goal':.85,'goal_achieved':bool(selected_test['accuracy']>=.85),'selection':'model and threshold chosen only by validation balanced accuracy, then refit on all eligible labels matured before 2025','test_status':'Previously examined historical period; exploratory comparison, prospective evaluation required'})
  (out/'training_summary.json').write_text(json.dumps(details,indent=2),encoding='utf-8');print(label,'selected',chosen,flush=True)
if __name__=='__main__':main()
