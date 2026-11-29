"""Time-separated next-session research classification with shared models."""
from pathlib import Path
import os
os.environ.setdefault('OMP_NUM_THREADS','4')
os.environ.setdefault('OPENBLAS_NUM_THREADS','4')
import json,joblib,sys
sys.path.insert(0,str(Path('.model_deps').resolve()))
import numpy as np
import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier,RandomForestClassifier
from xgboost import XGBClassifier
from sklearn.metrics import balanced_accuracy_score,f1_score,accuracy_score,roc_auc_score,log_loss
ROOT=Path('data/dnse_market');OUT=Path('outputs');OUT.mkdir(exist_ok=True)
FEATURES=['ret1','ret5','ret20','sma10_gap','sma20_gap','sma50_gap','rsi14','macd_gap','vol20','volume_ratio','range_ratio']
def features(g):
 g=g.sort_values('date').copy();c=g.close
 for n in [1,5,20]:g[f'ret{n}']=c.pct_change(n,fill_method=None)
 for n in [10,20,50]:g[f'sma{n}_gap']=c/c.rolling(n).mean()-1
 d=c.diff();up=d.clip(lower=0).ewm(alpha=1/14,adjust=False,min_periods=14).mean();down=(-d.clip(upper=0)).ewm(alpha=1/14,adjust=False,min_periods=14).mean()
 g['rsi14']=100-100/(1+up/down.replace(0,np.nan));g.loc[(down==0)&(up>0),'rsi14']=100
 g['macd_gap']=(c.ewm(span=12,adjust=False).mean()-c.ewm(span=26,adjust=False).mean())/c
 g['vol20']=g.ret1.rolling(20).std();g['volume_ratio']=g.volume/g.volume.rolling(20).mean();g['range_ratio']=(g.high-g.low)/c
 g['next_date']=g.date.shift(-1);g['future_return']=c.shift(-1)/c-1
 g['target']=np.where(g.future_return>0,1,np.where(g.future_return<0,0,np.nan))
 g['next_quality_ok']=g.quality_ok.shift(-1).eq(True)
 g['eligible']=(np.arange(len(g))>=60)&(g.volume.rolling(20).median()>0)&g.quality_ok.rolling(60).min().eq(1)
 return g
def main():
 f=pd.read_csv(ROOT/'prices_daily_all.csv');parts=[features(g) for _,g in f.groupby('symbol',sort=False)];f=pd.concat(parts,ignore_index=True).replace([np.inf,-np.inf],np.nan)
 # Split by both feature date and target date; never label across a boundary.
 dates=sorted(f.date.unique());next_session=dict(zip(dates[:-1],dates[1:]))
 f['next_market_date']=f.date.map(next_session)
 base=f[f.eligible&f.next_quality_ok&f.target.notna()&f[FEATURES].notna().all(axis=1)&f.next_date.eq(f.next_market_date)].copy()
 base.to_pickle(OUT/'research_features.pkl')
 train=base[(base.date<'2024-01-01')&(base.next_date<'2024-01-01')]
 valid=base[(base.date>='2024-01-01')&(base.next_date<'2025-01-01')]
 test=base[(base.date>='2025-01-01')&(base.next_date<='2026-06-30')]
 if min(len(train),len(valid),len(test))==0:raise RuntimeError('Missing time split')
 models={'logistic':make_pipeline(StandardScaler(),LogisticRegression(max_iter=300,C=.1)), 'hist_gradient_boosting':HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=15,l2_regularization=10,random_state=42),'random_forest':RandomForestClassifier(n_estimators=100,max_depth=10,min_samples_leaf=100,max_samples=.5,n_jobs=4,random_state=42),'xgboost':XGBClassifier(n_estimators=150,max_depth=4,learning_rate=.05,subsample=.8,colsample_bytree=.8,reg_lambda=10,n_jobs=4,random_state=42)}
 metrics=[];chosen=None;best=-1
 for name,m in models.items():
  m.fit(train[FEATURES],train.target)
  for split,g in [('validation',valid),('test',test)]:
   p=m.predict_proba(g[FEATURES])[:,1];pred=p>=.5
   row={'model':name,'split':split,'rows':len(g),'accuracy':accuracy_score(g.target,pred),'balanced_accuracy':balanced_accuracy_score(g.target,pred),'f1':f1_score(g.target,pred),'roc_auc':roc_auc_score(g.target,p),'log_loss':log_loss(g.target,p)};metrics.append(row)
   if split=='validation' and row['balanced_accuracy']>best:best=row['balanced_accuracy'];chosen=name
  print(name,'finished',flush=True)
 # Explicit ablation: same time splits, price/volume features without technical indicators.
 basic=['ret1','ret5','ret20','volume_ratio','range_ratio']
 ablation=HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=15,l2_regularization=10,random_state=42)
 ablation.fit(train[basic],train.target)
 for split,g in [('validation',valid),('test',test)]:
  p=ablation.predict_proba(g[basic])[:,1];metrics.append({'model':'price_volume_only','split':split,'rows':len(g),'accuracy':accuracy_score(g.target,p>=.5),'balanced_accuracy':balanced_accuracy_score(g.target,p>=.5),'f1':f1_score(g.target,p>=.5),'roc_auc':roc_auc_score(g.target,p),'log_loss':log_loss(g.target,p)})
 m=models[chosen];joblib.dump({'model':m,'features':FEATURES,'training_end':'2023-12-31','selected_by':'validation balanced accuracy','name':chosen},OUT/'model.joblib')
 joblib.dump(models,OUT/'candidate_models.joblib')
 pred=test[['symbol','date','next_date','target','future_return']].copy();pred['probability_up']=m.predict_proba(test[FEATURES])[:,1];pred.to_csv(OUT/'test_predictions.csv',index=False)
 per=[]
 for symbol,g in pred.groupby('symbol'):
  per.append({'symbol':symbol,'rows':len(g),'accuracy':accuracy_score(g.target,g.probability_up>=.5),'balanced_accuracy':balanced_accuracy_score(g.target,g.probability_up>=.5) if g.target.nunique()==2 else None})
 pd.DataFrame(per).to_csv(OUT/'metrics_by_symbol.csv',index=False)
 latest=f.sort_values('date').groupby('symbol').tail(1);latest=latest[latest.date.eq(f.date.max())&latest.eligible&latest[FEATURES].notna().all(axis=1)].copy();latest['probability_up']=m.predict_proba(latest[FEATURES])[:,1];latest['direction']=np.where(latest.probability_up>=.5,'Tang','Giam');latest[['symbol','date','close','volume','probability_up','direction']].to_csv(OUT/'latest_predictions.csv',index=False)
 majority=int(train.target.mean()>=.5)
 metrics.append({'model':'majority_baseline','split':'test','rows':len(test),'accuracy':accuracy_score(test.target,np.full(len(test),majority)),'balanced_accuracy':balanced_accuracy_score(test.target,np.full(len(test),majority))})
 pd.DataFrame(metrics).to_csv(OUT/'metrics.csv',index=False)
 (OUT/'training_summary.json').write_text(json.dumps({'selected_model':chosen,'train_rows':len(train),'validation_rows':len(valid),'test_rows':len(test),'predicted_symbols':len(latest),'label':'Next observed trading bar; unchanged closes excluded','limitations':['Price adjustment unverified','Current universe survivorship bias','No trading strategy or profitability claim','Final June 30 forecast is historical demo outside evaluation horizon']},indent=2),encoding='utf-8')
 from sklearn.inspection import permutation_importance
 sample=valid.sample(n=min(10000,len(valid)),random_state=42)
 imp=permutation_importance(m,sample[FEATURES],sample.target,scoring='balanced_accuracy',n_repeats=3,random_state=42,n_jobs=1)
 pd.DataFrame({'feature':FEATURES,'importance':imp.importances_mean,'std':imp.importances_std}).sort_values('importance',ascending=False).to_csv(OUT/'feature_importance.csv',index=False)
 print('Selected',chosen,flush=True)
if __name__=='__main__':main()
